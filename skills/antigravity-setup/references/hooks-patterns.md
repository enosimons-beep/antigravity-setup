# Antigravity Lifecycle Hooks Reference (`.agents/hooks.json`)

Antigravity lifecycle hooks live in **`.agents/hooks.json`** (workspace-shared), **`~/.gemini/config/hooks.json`** (global), or **`plugins/<name>/hooks.json`** (at the plugin root—never nested in `hooks/hooks.json` for native plugins).

---

## Critical Antigravity `protojson` Rules (Avoid Common Mistakes)

1. **Top-level keys are hook names** (e.g., `"protect-secrets": { ... }`), **not** a `"hooks"` wrapper object.
2. **Event structure**:
   - **Grouped (require `"matcher"` + `"hooks"` array)**: `PreToolUse`, `PostToolUse`
   - **Flat (array of handler objects directly)**: `SessionStart`, `PreInvocation`, `PostInvocation`, `Stop`
3. **Antigravity tool names for `"matcher"`** (regex):
   - File writes/edits: `"replace_file_content|multi_replace_file_content|write_to_file"`
   - Shell commands: `"run_command"`
4. **Strict camelCase `protojson` stdin/stdout**:
   - Input JSON on `stdin` uses camelCase keys: `toolCall.name`, `toolCall.args.TargetFile`, `toolCall.args.CommandLine`, `cwd`, `conversationId`, `hookEventName`, `continuationActive`, `terminationReason`.
   - Output JSON on `stdout` is parsed strictly with `protojson`! Unknown keys or plain-text stdout (such as raw formatter logs) break JSON parsing and cause workspace hooks to **fail open**.
   - **Always redirect tool/linter output to `stderr` (`>&2`) or `/dev/null`** inside hook scripts, exit `0`, and emit clean JSON on `stdout` (`{}` for `PostToolUse`, `{"decision": "deny", "reason": "..."}` for `PreToolUse`).

---

## Detection -> Hook Recipes

### 1. Protect `.env`, Secrets, and Lockfiles (`PreToolUse`)
- **Recommend when**: `.env*`, `credentials.json`, `secrets*`, or package lockfiles (`pnpm-lock.yaml`, `package-lock.json`, `yarn.lock`, `Cargo.lock`, `poetry.lock`, `uv.lock`) exist in the repo.
- **Setup**: `.agents/hooks.json` + `.agents/scripts/guard-files.py` (`chmod +x`).

**`.agents/hooks.json`:**
```json
{
  "protect-sensitive-and-lockfiles": {
    "PreToolUse": [
      {
        "matcher": "replace_file_content|multi_replace_file_content|write_to_file",
        "hooks": [
          {
            "type": "command",
            "command": "python3 ./scripts/guard-files.py",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

**`.agents/scripts/guard-files.py`** *(note: hook CWD is the directory containing `hooks.json`, i.e., `.agents/`)*:
```python
#!/usr/bin/env python3
import json, os, sys

payload = json.load(sys.stdin)
args = (payload.get("toolCall") or {}).get("args") or {}
target = args.get("TargetFile") or ""
base = os.path.basename(target)

LOCKFILES = {
    "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
    "Cargo.lock", "poetry.lock", "Pipfile.lock", "uv.lock",
}
if (base.startswith(".env") and base != ".env.example") or base in {"credentials.json", "secrets.yaml"}:
    print(json.dumps({
        "decision": "deny",
        "reason": f"Direct edits to secret/env file '{base}' are blocked by .agents/hooks.json."
    }))
elif base in LOCKFILES:
    print(json.dumps({
        "decision": "deny",
        "reason": f"Direct edits to lockfile '{base}' are blocked; update dependencies via the package manager."
    }))
else:
    print(json.dumps({"decision": "allow"}))
```

---

### 2. Auto-Format / Auto-Fix on File Edit (`PostToolUse`)
- **Recommend when**:
  - **JS/TS**: `.prettierrc*` / `prettier.config.*` / `biome.json` / `eslint.config.*`
  - **Python**: `ruff.toml` or `[tool.ruff]` / `[tool.black]` in `pyproject.toml`
  - **Go**: `go.mod` (`gofmt -w`)
  - **Rust**: `Cargo.toml` (`rustfmt`)
- **Why**: Keeps every AI-edited file formatted before tests or diffs run, while keeping `stdout` strictly `{}` for `protojson`.

**`.agents/hooks.json`:**
```json
{
  "auto-format-on-edit": {
    "PostToolUse": [
      {
        "matcher": "replace_file_content|multi_replace_file_content|write_to_file",
        "hooks": [
          {
            "type": "command",
            "command": "python3 ./scripts/post-edit-format.py",
            "timeout": 15
          }
        ]
      }
    ]
  }
}
```

**`.agents/scripts/post-edit-format.py`:**
```python
#!/usr/bin/env python3
import json, os, subprocess, sys

payload = json.load(sys.stdin)
if not payload.get("error"):
    cwd = payload.get("cwd") or os.getcwd()
    target = ((payload.get("toolCall") or {}).get("args") or {}).get("TargetFile") or ""
    if os.path.isfile(target):
        if target.endswith((".ts", ".tsx", ".js", ".jsx", ".json", ".css", ".md")):
            subprocess.run(["npx", "--no-install", "prettier", "--write", target],
                           cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif target.endswith(".py"):
            subprocess.run(["ruff", "format", target],
                           cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif target.endswith(".go"):
            subprocess.run(["gofmt", "-w", target],
                           cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        elif target.endswith(".rs"):
            subprocess.run(["rustfmt", target],
                           cwd=cwd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

print("{}")
```

---

### 3. Pre-Stop Typecheck / Fast Test Gate (`Stop`)
- **Recommend when**: Fast typechecker (`tsconfig.json` -> `tsc --noEmit`, `pyright`, `cargo check`) or fast unit test suite exists and the team wants guaranteed green checks before the agent finishes a turn that modified code.
- **Crucial Loop Guard**: Always inspect `continuationActive` and `terminationReason == "NO_TOOL_CALL"` so the hook triggers **at most once per turn** and never traps the agent in a loop!

**`.agents/hooks.json`:**
```json
{
  "verify-types-before-stop": {
    "Stop": [
      {
        "type": "command",
        "command": "python3 ./scripts/verify-on-stop.py",
        "timeout": 30
      }
    ]
  }
}
```

**`.agents/scripts/verify-on-stop.py`:**
```python
#!/usr/bin/env python3
import json, subprocess, sys

payload = json.load(sys.stdin)
# Only check normal turn completions, and never re-trigger if already in a Stop continuation
if payload.get("terminationReason") != "NO_TOOL_CALL" or payload.get("continuationActive"):
    print("{}")
    sys.exit(0)

cwd = payload.get("cwd") or "."
diff = subprocess.run(["git", "status", "--porcelain"], cwd=cwd, capture_output=True, text=True)
if not diff.stdout.strip():
    print("{}")
    sys.exit(0)

# Replace command below with project's fast check (e.g., ["npx", "tsc", "--noEmit"] or ["pytest", "-q"])
chk = subprocess.run(["npx", "--no-install", "tsc", "--noEmit"], cwd=cwd, capture_output=True, text=True)
if chk.returncode != 0:
    snippet = (chk.stdout + "\n" + chk.stderr).strip()[:800]
    print(json.dumps({
        "decision": "continue",
        "reason": f"Typecheck failed on modified files. Please fix before finishing:\n{snippet}"
    }))
else:
    print("{}")
```

---

### 4. Dangerous Shell Command Confirmation Gate (`PreToolUse`)
- **Recommend when**: Production infrastructure scripts, database migrations, or deploy CLIs exist in the repo (`terraform`, `kubectl`, `prisma migrate deploy`, `supabase db push`, `rm -rf`).
- **Behavior**: Returns `"decision": "force_ask"` so Antigravity always prompts the user before running high-impact commands, even in permissive auto-execution modes.

```python
# Inside a PreToolUse matcher="run_command" script:
cmd = (((payload.get("toolCall") or {}).get("args") or {}).get("CommandLine") or "")
RISKY = ("prisma migrate deploy", "supabase db push", "terraform apply", "kubectl delete", "git push --force")
if any(tok in cmd for tok in RISKY):
    print(json.dumps({"decision": "force_ask", "reason": f"High-impact command requires explicit approval: {cmd}"}))
else:
    print(json.dumps({"decision": "allow"}))
```

---

### 5. Deterministic `<50ms` Workspace Context & Skill Router (`SessionStart`)
- **Recommend when**: A repository uses `graphify-out/graph.json`, `CONTEXT.md` (`claude-mem`), or frontend UI stacks where you want Turn-1 awareness injected deterministically **once per conversation** (zero `PreInvocation` per-turn overhead!).

**`.agents/hooks.json`:**
```json
{
  "session-context-router": {
    "SessionStart": [
      {
        "type": "command",
        "command": "python3 ./scripts/session-router.py",
        "timeout": 5
      }
    ]
  }
}
```

**`.agents/scripts/session-router.py`:**
```python
#!/usr/bin/env python3
import json, os, sys

payload = json.load(sys.stdin)
roots = payload.get("workspacePaths") or [os.getcwd()]
root = roots[0] if roots else os.getcwd()

hints = []
if os.path.isfile(os.path.join(root, "graphify-out", "graph.json")):
    hints.append("graphify-out/graph.json detected: load `graphify` skill and use `def`/`callers`/`query` before multi-file greps.")
if os.path.isfile(os.path.join(root, "CONTEXT.md")):
    hints.append("CONTEXT.md detected: read CONTEXT.md for recent project decisions before planning non-trivial changes.")

pkg_path = os.path.join(root, "package.json")
if os.path.isfile(pkg_path):
    try:
        pkg = open(pkg_path, encoding="utf-8").read()
        if any(fw in pkg for fw in ('"react"', '"next"', '"vue"', '"svelte"', '"tailwindcss"')):
            hints.append("Frontend UI stack detected: load `impeccable` before UI/styling edits (and `product-cro` for auth/onboarding/paywall flows).")
    except OSError:
        pass

if hints:
    print(json.dumps({
        "injectSteps": [
            {"systemMessage": {"systemMessage": "[Workspace Auto-Router] " + " | ".join(hints)}}
        ]
    }))
else:
    print("{}")
```

---

### 6. Optional Local PC/Laptop CLI Token Compression (`rtk` via `PreToolUse` `overwrite`)
- **Recommend when**: User runs `agy` CLI / local Antigravity IDE on their PC/laptop on large repos with noisy `git status`, `git diff`, `pytest`, `cargo test`, or `npm test` outputs and has `rtk` (`https://github.com/rtk-ai/rtk`) installed locally.
- **How it works in Antigravity**: A `PreToolUse` hook on `matcher: "run_command"` checks `shutil.which("rtk")` and rewrites eligible noisy commands via `"overwrite": {"CommandLine": "rtk " + cmd}` so tool output shrinks 60–90% before hitting context.

