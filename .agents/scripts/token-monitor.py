#!/usr/bin/env python3
"""Antigravity token usage & skill telemetry monitor (PostToolUse/Stop hook + CLI report).

Hook modes (strict camelCase protojson stdin -> `{}` stdout):
  python3 token-monitor.py --hook-post-tool
  python3 token-monitor.py --hook-stop

CLI report mode:
  python3 token-monitor.py --report [--days 7] [--config-dir ~/.gemini/config]
"""

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import sys
from typing import Any


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_iso(ts: str) -> dt.datetime | None:
    if not ts:
        return None
    try:
        return dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return None


def default_config_dir() -> pathlib.Path:
    env = os.environ.get("ANTIGRAVITY_CONFIG_DIR")
    if env:
        return pathlib.Path(env).expanduser()
    return pathlib.Path.home() / ".gemini" / "config"


def telemetry_dir(config_dir: pathlib.Path) -> pathlib.Path:
    d = config_dir / "telemetry"
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_json(path: pathlib.Path, default: Any) -> Any:
    if not path.is_file():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def save_json(path: pathlib.Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def append_jsonl(path: pathlib.Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, separators=(",", ":")) + "\n")


def extract_skill_names(tool_name: str, args: dict[str, Any]) -> list[str]:
    names: list[str] = []
    if tool_name == "lookup_skill":
        val = args.get("skill_name") or args.get("skillName")
        if isinstance(val, str) and val.strip():
            names.append(val.strip())
    elif tool_name == "lookup_skills":
        vals = args.get("skill_names") or args.get("skillNames") or []
        if isinstance(vals, list):
            for v in vals:
                if isinstance(v, str) and v.strip():
                    names.append(v.strip())
    elif tool_name == "get_skill_resources":
        val = args.get("name")
        if isinstance(val, str) and val.strip():
            names.append(val.strip())
    return names


def frontmatter_tokens(skill_dir: pathlib.Path) -> int:
    sm = skill_dir / "SKILL.md"
    if not sm.is_file():
        return 0
    try:
        txt = sm.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return 0
    m = re.match(r"^---\s*\n(.*?)\n---", txt, re.S)
    if not m:
        return 0
    return max(1, len(m.group(1)) // 4)


def scan_skill_dir_tokens(base_dir: pathlib.Path) -> tuple[int, int]:
    if not base_dir.is_dir():
        return 0, 0
    count = 0
    tokens = 0
    for child in sorted(base_dir.iterdir()):
        if child.is_dir() and (child / "SKILL.md").is_file():
            count += 1
            tokens += frontmatter_tokens(child)
    return count, tokens


def measure_transcript(transcript_path: str) -> dict[str, Any]:
    """Read transcript.jsonl if available to estimate session tokens and tool activity."""
    p = pathlib.Path(transcript_path) if transcript_path else None
    if not p or not p.is_file():
        return {"source": "hook-events", "estTokens": 0, "exactTokens": None, "entries": 0}

    total_chars = 0
    entries = 0
    exact_input = 0
    exact_output = 0
    saw_exact = False
    try:
        with p.open("r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                entries += 1
                total_chars += len(line)
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                usage = obj.get("usage") or obj.get("tokenUsage") or {}
                if isinstance(usage, dict):
                    inp = usage.get("inputTokens") or usage.get("promptTokens") or usage.get("input_tokens")
                    out = usage.get("outputTokens") or usage.get("completionTokens") or usage.get("output_tokens")
                    if isinstance(inp, int) or isinstance(out, int):
                        saw_exact = True
                        exact_input += int(inp or 0)
                        exact_output += int(out or 0)
    except OSError:
        return {"source": "hook-events", "estTokens": 0, "exactTokens": None, "entries": 0}

    return {
        "source": "transcript",
        "estTokens": total_chars // 4,
        "exactTokens": (exact_input + exact_output) if saw_exact else None,
        "exactInputTokens": exact_input if saw_exact else None,
        "exactOutputTokens": exact_output if saw_exact else None,
        "entries": entries,
    }


def handle_post_tool(config_dir: pathlib.Path) -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    tdir = telemetry_dir(config_dir)
    tc = payload.get("toolCall") or {}
    tool_name = str(tc.get("name") or "")
    args = tc.get("args") or {}
    now = utc_now()

    # 1. Update skill usage timestamps when a skill is loaded
    skills = extract_skill_names(tool_name, args)
    if skills:
        usage_path = tdir / "skill-usage.json"
        usage = load_json(usage_path, {})
        for name in skills:
            rec = usage.get(name) or {"firstSeen": now, "useCount": 0}
            rec["lastUsed"] = now
            rec["useCount"] = int(rec.get("useCount", 0)) + 1
            usage[name] = rec
        save_json(usage_path, usage)

    # 2. Append lightweight tool event
    arg_chars = len(json.dumps(args, separators=(",", ":"))) if isinstance(args, dict) else 0
    append_jsonl(
        tdir / "events.jsonl",
        {
            "ts": now,
            "conversationId": payload.get("conversationId") or "",
            "model": payload.get("modelName") or "",
            "tool": tool_name,
            "argChars": arg_chars,
            "skills": skills,
            "error": bool(payload.get("error")),
        },
    )
    print("{}")


def handle_stop(config_dir: pathlib.Path) -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    tdir = telemetry_dir(config_dir)
    conv_id = str(payload.get("conversationId") or "")
    now = utc_now()

    # Count tool calls & skills loaded in this conversation from events.jsonl
    tool_calls = 0
    event_chars = 0
    skills_loaded: set[str] = set()
    events_path = tdir / "events.jsonl"
    if conv_id and events_path.is_file():
        try:
            with events_path.open("r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    if conv_id not in line:
                        continue
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if ev.get("conversationId") == conv_id:
                        tool_calls += 1
                        event_chars += int(ev.get("argChars") or 0)
                        for s in ev.get("skills") or []:
                            skills_loaded.add(s)
        except OSError:
            pass

    transcript_stats = measure_transcript(str(payload.get("transcriptPath") or ""))
    est_tokens = transcript_stats["exactTokens"] or transcript_stats["estTokens"] or (event_chars // 4)

    active_cnt, active_tok = scan_skill_dir_tokens(config_dir / "skills")
    dormant_cnt, dormant_tok = scan_skill_dir_tokens(config_dir / "skills-dormant")

    append_jsonl(
        tdir / "sessions.jsonl",
        {
            "ts": now,
            "conversationId": conv_id,
            "model": payload.get("modelName") or "",
            "terminationReason": payload.get("terminationReason") or "",
            "toolCalls": tool_calls,
            "skillsLoaded": sorted(skills_loaded),
            "estTokens": est_tokens,
            "exactTokens": transcript_stats["exactTokens"],
            "source": transcript_stats["source"],
            "activeSkillCount": active_cnt,
            "activeSkillPromptTokens": active_tok,
            "dormantSkillCount": dormant_cnt,
            "dormantSkillTokensSavedPerTurn": dormant_tok,
        },
    )
    print("{}")


def print_report(config_dir: pathlib.Path, days: int) -> None:
    tdir = telemetry_dir(config_dir)
    sessions_path = tdir / "sessions.jsonl"
    usage_path = tdir / "skill-usage.json"

    active_cnt, active_tok = scan_skill_dir_tokens(config_dir / "skills")
    dormant_cnt, dormant_tok = scan_skill_dir_tokens(config_dir / "skills-dormant")
    synced_cnt, synced_tok = scan_skill_dir_tokens(pathlib.Path.home() / ".gemini" / "skills")

    print("=== Antigravity Token & Skill Usage Report ===")
    print(f"Config dir : {config_dir}")
    print(
        f"Local skills (~/.gemini/config/skills)        : {active_cnt:>3} active  (~{active_tok:,} tok/turn)"
    )
    print(
        f"Dormant skills (~/.gemini/config/skills-dormant): {dormant_cnt:>3} asleep  (~{dormant_tok:,} tok/turn SAVED)"
    )
    if synced_cnt:
        print(
            f"Account-synced skills (~/.gemini/skills)      : {synced_cnt:>3} active  (~{synced_tok:,} tok/turn)"
        )

    sessions: list[dict[str, Any]] = []
    if sessions_path.is_file():
        with sessions_path.open("r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    sessions.append(json.loads(line))
                except json.JSONDecodeError:
                    continue

    # Deduplicate by conversationId keeping latest Stop snapshot
    latest_by_conv: dict[str, dict[str, Any]] = {}
    for s in sessions:
        cid = s.get("conversationId") or s.get("ts")
        latest_by_conv[cid] = s
    deduped = sorted(latest_by_conv.values(), key=lambda x: x.get("ts") or "")

    now = dt.datetime.now(dt.timezone.utc)
    cutoff_recent = now - dt.timedelta(days=days)
    cutoff_baseline = now - dt.timedelta(days=days * 2)

    recent = [s for s in deduped if (parse_iso(s.get("ts", "")) or now) >= cutoff_recent]
    baseline = [
        s
        for s in deduped
        if cutoff_baseline <= (parse_iso(s.get("ts", "")) or now) < cutoff_recent
    ]

    print("")
    if not deduped:
        print("Sessions logged: 0 (enable `token-and-skill-monitor` in hooks.json to start collecting data).")
    else:
        def avg(items: list[dict[str, Any]], key: str) -> float:
            return sum(float(x.get(key) or 0) for x in items) / max(1, len(items))

        print(f"Sessions logged (all time): {len(deduped)}")
        print(
            f"Last {days}d ({len(recent)} sessions): avg ~{avg(recent, 'estTokens'):,.0f} tok/session, "
            f"{avg(recent, 'toolCalls'):.1f} tool calls/session"
        )
        if baseline:
            b_tok = avg(baseline, "estTokens")
            r_tok = avg(recent, "estTokens")
            delta_pct = ((r_tok - b_tok) / b_tok * 100.0) if b_tok > 0 else 0.0
            sign = "+" if delta_pct > 0 else ""
            print(
                f"Prior {days}d baseline ({len(baseline)} sessions): avg ~{b_tok:,.0f} tok/session "
                f"-> change: {sign}{delta_pct:.1f}%"
            )
        else:
            print(f"Prior {days}d baseline: not enough history yet (will appear after {days}+ days of sessions).")

    usage = load_json(usage_path, {})
    if usage:
        print("")
        print("Tracked skill lookups:")
        rows = sorted(usage.items(), key=lambda kv: kv[1].get("lastUsed") or "", reverse=True)
        for name, rec in rows[:15]:
            lu = parse_iso(rec.get("lastUsed") or "")
            age_str = f"{(now - lu).days}d ago" if lu else "never"
            print(f"  - {name:<26} uses={rec.get('useCount', 0):<4} last={age_str}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Antigravity token & skill telemetry monitor.")
    parser.add_argument("--hook-post-tool", action="store_true", help="Run as PostToolUse protojson hook")
    parser.add_argument("--hook-stop", action="store_true", help="Run as Stop protojson hook")
    parser.add_argument("--report", action="store_true", help="Print token usage & skill savings report")
    parser.add_argument("--days", type=int, default=7, help="Comparison window in days (default: 7)")
    parser.add_argument("--config-dir", type=str, default="", help="Override ~/.gemini/config directory")
    args = parser.parse_args()

    cfg = pathlib.Path(args.config_dir).expanduser() if args.config_dir else default_config_dir()

    if args.hook_post_tool:
        handle_post_tool(cfg)
    elif args.hook_stop:
        handle_stop(cfg)
    else:
        print_report(cfg, max(1, args.days))


if __name__ == "__main__":
    main()
