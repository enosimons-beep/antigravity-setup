#!/usr/bin/env python3
"""Antigravity 3-day skill auto-sleep janitor (SessionStart hook + CLI).

Moves unpinned skills in ~/.gemini/config/skills/ that have not been used for N days
(default: 3) into ~/.gemini/config/skills-dormant/ so Antigravity skips loading their
names/descriptions into the system prompt on every turn. 100% reversible via --wake.

Hook mode (strict camelCase protojson):
  python3 skill-janitor.py --hook-session-start

CLI modes:
  python3 skill-janitor.py --status
  python3 skill-janitor.py --sweep [--days 3] [--dry-run]
  python3 skill-janitor.py --wake <skill-name>
  python3 skill-janitor.py --wake-all
  python3 skill-janitor.py --pin <skill-name>
  python3 skill-janitor.py --unpin <skill-name>
"""

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import sys
from typing import Any

DEFAULT_PINNED = ["antigravity-setup", "graphify"]
DEFAULT_STALE_DAYS = 3


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso_str(ts: dt.datetime) -> str:
    return ts.isoformat().replace("+00:00", "Z")


def parse_iso(val: str) -> dt.datetime | None:
    if not val:
        return None
    try:
        return dt.datetime.fromisoformat(val.replace("Z", "+00:00"))
    except ValueError:
        return None


def default_config_dir() -> pathlib.Path:
    env = os.environ.get("ANTIGRAVITY_CONFIG_DIR")
    if env:
        return pathlib.Path(env).expanduser()
    return pathlib.Path.home() / ".gemini" / "config"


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


def list_skill_dirs(base: pathlib.Path) -> list[pathlib.Path]:
    if not base.is_dir():
        return []
    return [d for d in sorted(base.iterdir()) if d.is_dir() and (d / "SKILL.md").is_file()]


def load_janitor_config(tdir: pathlib.Path) -> dict[str, Any]:
    cfg_path = tdir / "janitor-config.json"
    cfg = load_json(
        cfg_path,
        {"staleDays": DEFAULT_STALE_DAYS, "pinned": list(DEFAULT_PINNED)},
    )
    if "staleDays" not in cfg:
        cfg["staleDays"] = DEFAULT_STALE_DAYS
    if "pinned" not in cfg or not isinstance(cfg["pinned"], list):
        cfg["pinned"] = list(DEFAULT_PINNED)
    return cfg


def skill_reference_time(skill_dir: pathlib.Path, usage: dict[str, Any], now: dt.datetime) -> tuple[dt.datetime, bool]:
    """Return (last_activity_utc, usage_updated). Grants new skills a grace period from firstSeen."""
    name = skill_dir.name
    rec = usage.get(name)
    updated = False
    if not isinstance(rec, dict):
        # First time janitor sees this skill: use filesystem mtime or now (whichever is newer? No:
        # record firstSeen=now so newly installed skills always get a full 3-day grace window).
        rec = {"firstSeen": iso_str(now), "lastUsed": None, "useCount": 0}
        usage[name] = rec
        updated = True

    last_used = parse_iso(rec.get("lastUsed") or "")
    first_seen = parse_iso(rec.get("firstSeen") or "") or now
    return (last_used or first_seen), updated


def sweep_skills(
    config_dir: pathlib.Path,
    days_override: int | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    tdir = config_dir / "telemetry"
    tdir.mkdir(parents=True, exist_ok=True)
    cfg = load_janitor_config(tdir)
    stale_days = days_override if days_override is not None else int(cfg.get("staleDays", DEFAULT_STALE_DAYS))
    pinned = set(cfg.get("pinned") or DEFAULT_PINNED)

    usage_path = tdir / "skill-usage.json"
    usage = load_json(usage_path, {})
    now = utc_now()
    cutoff = now - dt.timedelta(days=stale_days)

    active_dir = config_dir / "skills"
    dormant_dir = config_dir / "skills-dormant"
    slept: list[tuple[str, int, int]] = []
    usage_dirty = False

    for sdir in list_skill_dirs(active_dir):
        name = sdir.name
        ref_time, dirty = skill_reference_time(sdir, usage, now)
        if dirty:
            usage_dirty = True
        if name in pinned:
            continue
        if ref_time <= cutoff:
            tok = frontmatter_tokens(sdir)
            age_days = (now - ref_time).days
            if not dry_run:
                dormant_dir.mkdir(parents=True, exist_ok=True)
                dst = dormant_dir / name
                if dst.exists():
                    shutil.rmtree(dst)
                shutil.move(str(sdir), str(dst))
                usage.setdefault(name, {})["sleptAt"] = iso_str(now)
                usage_dirty = True
            slept.append((name, age_days, tok))

    if usage_dirty and not dry_run:
        save_json(usage_path, usage)

    dormant_list = list_skill_dirs(dormant_dir)
    dormant_tokens = sum(frontmatter_tokens(d) for d in dormant_list)

    return {
        "staleDays": stale_days,
        "slept": slept,
        "dormantCount": len(dormant_list),
        "dormantTokensSaved": dormant_tokens,
    }


def wake_skill(config_dir: pathlib.Path, name: str | None = None, wake_all: bool = False) -> list[str]:
    tdir = config_dir / "telemetry"
    usage_path = tdir / "skill-usage.json"
    usage = load_json(usage_path, {})
    now_iso = iso_str(utc_now())

    active_dir = config_dir / "skills"
    dormant_dir = config_dir / "skills-dormant"
    active_dir.mkdir(parents=True, exist_ok=True)

    targets = list_skill_dirs(dormant_dir) if wake_all else ([dormant_dir / name] if name else [])
    woken: list[str] = []
    for src in targets:
        if not src.is_dir():
            continue
        dst = active_dir / src.name
        if dst.exists():
            shutil.rmtree(dst)
        shutil.move(str(src), str(dst))
        rec = usage.get(src.name) or {"firstSeen": now_iso, "useCount": 0}
        rec["lastUsed"] = now_iso
        rec.pop("sleptAt", None)
        usage[src.name] = rec
        woken.append(src.name)

    if woken:
        save_json(usage_path, usage)
    return woken


def handle_session_start(config_dir: pathlib.Path) -> None:
    try:
        json.load(sys.stdin)
    except Exception:
        pass

    result = sweep_skills(config_dir, dry_run=False)
    parts: list[str] = []
    if result["slept"]:
        names = ", ".join(n for n, _, _ in result["slept"][:5])
        extra = f" (+{len(result['slept']) - 5} more)" if len(result["slept"]) > 5 else ""
        saved_now = sum(t for _, _, t in result["slept"])
        parts.append(
            f"Auto-slept {len(result['slept'])} skill(s) unused >={result['staleDays']}d "
            f"({names}{extra}; ~{saved_now:,} tok/turn saved)."
        )
    if result["dormantCount"] > 0:
        parts.append(
            f"{result['dormantCount']} dormant skill(s) skipped (~{result['dormantTokensSaved']:,} tok/turn saved; "
            "restore with `skill-janitor.py --wake <name>`)."
        )

    if parts:
        print(
            json.dumps(
                {
                    "injectSteps": [
                        {"systemMessage": {"systemMessage": "[Skill Janitor] " + " ".join(parts)}}
                    ]
                }
            )
        )
    else:
        print("{}")


def print_status(config_dir: pathlib.Path) -> None:
    tdir = config_dir / "telemetry"
    cfg = load_janitor_config(tdir)
    usage = load_json(tdir / "skill-usage.json", {})
    pinned = set(cfg.get("pinned") or DEFAULT_PINNED)
    stale_days = int(cfg.get("staleDays", DEFAULT_STALE_DAYS))
    now = utc_now()

    active = list_skill_dirs(config_dir / "skills")
    dormant = list_skill_dirs(config_dir / "skills-dormant")
    active_tok = sum(frontmatter_tokens(d) for d in active)
    dormant_tok = sum(frontmatter_tokens(d) for d in dormant)

    print(f"=== Skill Janitor Status (stale threshold: {stale_days} days) ===")
    print(f"Pinned (never sleep): {', '.join(sorted(pinned)) or '(none)'}")
    print(f"Active local skills : {len(active)} (~{active_tok:,} tok/turn)")
    for d in active:
        rec = usage.get(d.name) or {}
        ref = parse_iso(rec.get("lastUsed") or "") or parse_iso(rec.get("firstSeen") or "")
        age = f"{(now - ref).days}d" if ref else "new"
        tag = " [pinned]" if d.name in pinned else ""
        print(f"  ACTIVE  {d.name:<26} ~{frontmatter_tokens(d):>4} tok/turn  idle={age}{tag}")

    print(f"Dormant skills      : {len(dormant)} (~{dormant_tok:,} tok/turn saved)")
    for d in dormant:
        print(f"  ASLEEP  {d.name:<26} ~{frontmatter_tokens(d):>4} tok/turn")

    synced = list_skill_dirs(pathlib.Path.home() / ".gemini" / "skills")
    if synced:
        synced_tok = sum(frontmatter_tokens(d) for d in synced)
        print("")
        print(
            f"Note: {len(synced)} account-synced skills detected in ~/.gemini/skills "
            f"(~{synced_tok:,} tok/turn). Toggle unused packs off in Customizations > Skills "
            "or via `update_skill(name=..., enabled=False)`."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Auto-sleep Antigravity skills unused for N days.")
    parser.add_argument("--hook-session-start", action="store_true", help="Run as SessionStart protojson hook")
    parser.add_argument("--status", action="store_true", help="Show active/dormant skills and token overhead")
    parser.add_argument("--sweep", action="store_true", help="Move stale unpinned skills to skills-dormant/")
    parser.add_argument("--days", type=int, default=None, help="Stale threshold in days (default: 3)")
    parser.add_argument("--dry-run", action="store_true", help="Preview --sweep without moving folders")
    parser.add_argument("--wake", type=str, default="", help="Restore a single dormant skill by name")
    parser.add_argument("--wake-all", action="store_true", help="Restore all dormant skills")
    parser.add_argument("--pin", type=str, default="", help="Pin a skill so it never auto-sleeps")
    parser.add_argument("--unpin", type=str, default="", help="Unpin a skill")
    parser.add_argument("--config-dir", type=str, default="", help="Override ~/.gemini/config directory")
    args = parser.parse_args()

    cfg_dir = pathlib.Path(args.config_dir).expanduser() if args.config_dir else default_config_dir()
    tdir = cfg_dir / "telemetry"

    if args.hook_session_start:
        handle_session_start(cfg_dir)
        return

    if args.pin:
        cfg = load_janitor_config(tdir)
        pinned = sorted(set(cfg["pinned"]) | {args.pin})
        cfg["pinned"] = pinned
        save_json(tdir / "janitor-config.json", cfg)
        print(f"Pinned '{args.pin}'. Current pinned: {', '.join(pinned)}")
        return

    if args.unpin:
        cfg = load_janitor_config(tdir)
        pinned = sorted(set(cfg["pinned"]) - {args.unpin})
        cfg["pinned"] = pinned
        save_json(tdir / "janitor-config.json", cfg)
        print(f"Unpinned '{args.unpin}'. Current pinned: {', '.join(pinned)}")
        return

    if args.wake or args.wake_all:
        woken = wake_skill(cfg_dir, name=args.wake or None, wake_all=args.wake_all)
        if woken:
            print(f"Woke {len(woken)} skill(s): {', '.join(woken)}")
        else:
            print("No matching dormant skills found.")
        return

    if args.sweep:
        res = sweep_skills(cfg_dir, days_override=args.days, dry_run=args.dry_run)
        prefix = "[DRY RUN] Would sleep" if args.dry_run else "Slept"
        if res["slept"]:
            total_saved = sum(t for _, _, t in res["slept"])
            print(f"{prefix} {len(res['slept'])} skill(s) (~{total_saved:,} tok/turn saved):")
            for name, age, tok in res["slept"]:
                print(f"  - {name:<26} idle={age}d  ~{tok} tok/turn")
        else:
            print(f"No unpinned local skills unused for >={res['staleDays']} days.")
        return

    print_status(cfg_dir)


if __name__ == "__main__":
    main()
