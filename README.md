# antigravity-setup

Native **Google Antigravity** plugin bundle packaging:

- **`skills/antigravity-setup/`** — Codebase & environment analyzer that recommends tailored Antigravity customizations across all 6 layers (rules, official catalog plugins & MCP, skills, `protojson` hooks, subagents/workflows, and team plugins).
- **`skills/graphify/`** — AST-first local codebase knowledge graph workflow (`0` LLM tokens) for structural lookups (`def`, `callers`, `importers`, `outline`, `chain`, `query --budget 1500`) on 50+ file repositories.
- **`global-config/GEMINI.md`** — Compact ~300-token global operating rules and on-demand skill auto-router for `~/.gemini/config/GEMINI.md`.
- **`.agents/hooks.json` + `.agents/scripts/*.py`** — Starter lifecycle hooks conforming strictly to Antigravity's camelCase `protojson` stdin/stdout contract.
- **`install.sh` & `install.ps1`** — Cross-platform installers for `~/.gemini/config/` (Linux, macOS, and Windows).

---

## Quick Install

### Linux / macOS

```bash
git clone https://github.com/enosimons-beep/antigravity-setup.git
cd antigravity-setup
./install.sh
```

Options:
- `./install.sh --with-hooks` — also install starter `hooks.json` + `scripts/` globally into `~/.gemini/config/`
- `./install.sh --force` — back up and replace an existing `~/.gemini/config/GEMINI.md` (or `hooks.json` with `--with-hooks`)
- `./install.sh --target /custom/path` — install to a custom config directory

### Windows (PowerShell)

```powershell
git clone https://github.com/enosimons-beep/antigravity-setup.git
cd antigravity-setup
.\install.ps1
```

Options:
- `.\install.ps1 -WithHooks` — also install starter `hooks.json` + `scripts/` globally (automatically adapts `python3` to `python` or `py -3` if needed)
- `.\install.ps1 -Force` — back up and replace an existing `%USERPROFILE%\.gemini\config\GEMINI.md` (or `hooks.json` with `-WithHooks`)
- `.\install.ps1 -Target C:\custom\path` — install to a custom config directory

---

## What Gets Installed

```text
~/.gemini/config/
├── GEMINI.md                              # ~300-token global auto-router (existing files preserved unless --force/-Force)
├── plugins/
│   └── antigravity-setup/
│       ├── plugin.json                    # Native Antigravity plugin manifest
│       └── skills/
│           ├── antigravity-setup/         # Setup & automation recommender + 4 reference catalogs
│           └── graphify/                  # AST-first Graphify skill + zero-CLI fallback reference
├── hooks.json                             # (Only when --with-hooks / -WithHooks is passed)
└── scripts/                               # (Only when --with-hooks / -WithHooks is passed)
    ├── session-router.py
    ├── guard-files.py
    ├── guard-commands.py
    ├── post-edit-format.py
    └── verify-on-stop.py
```

---

## Starter `.agents/hooks.json` Protojson Hooks

Copy `.agents/` into any repository root to enable workspace-scoped lifecycle hooks:

| Hook Name | Event | Default | What It Does |
| :--- | :--- | :--- | :--- |
| `session-context-router` | `SessionStart` | Enabled | `<50ms` check for `graphify-out/graph.json`, `CONTEXT.md`, and frontend stacks (`package.json`), injecting one concise Turn-1 routing hint. |
| `skill-3day-auto-sleep` | `SessionStart` | Enabled | Moves unpinned skills in `~/.gemini/config/skills/` unused for `>= 3` days into `~/.gemini/config/skills-dormant/` so Antigravity skips loading their descriptions into every prompt. |
| `token-and-skill-monitor` | `PostToolUse`, `Stop` | Enabled | Logs `lookup_skill` / `lookup_skills` timestamps and per-session token estimates into `~/.gemini/config/telemetry/` for before/after reduction tracking. |
| `protect-sensitive-and-lockfiles` | `PreToolUse` | Enabled | Blocks (`decision: "deny"`) direct edits to `.env*` (except `.env.example`/`.sample`/`.template`), `credentials.json`, `secrets.*`, and package lockfiles. |
| `confirm-risky-commands` | `PreToolUse` | Enabled | Forces explicit approval (`decision: "force_ask"`) for destructive/production commands (`prisma migrate deploy`, `supabase db push`, `terraform apply/destroy`, `kubectl delete`, `git push --force`). |
| `auto-format-on-edit` | `PostToolUse` | Enabled | Silently formats edited files with Prettier, Ruff, `gofmt`, or `rustfmt` (if installed) while keeping `stdout` strictly `{}`. |
| `verify-types-before-stop` | `Stop` | Disabled (`"enabled": false`) | Runs `tsc --noEmit` or `ruff check .` on dirty repos with `continuationActive` + `terminationReason == "NO_TOOL_CALL"` loop protection. Flip `"enabled": true` to activate. |

---

## Token Monitoring & 3-Day Skill Auto-Sleep CLI

```bash
# View before/after token reduction, active vs. dormant skill overhead, and recent skill usage
python3 ~/.gemini/config/scripts/token-monitor.py --report --days 7

# Inspect local skills and idle age (default stale threshold: 3 days)
python3 ~/.gemini/config/scripts/skill-janitor.py --status

# Preview or sleep skills unused for >= 3 days (moves to ~/.gemini/config/skills-dormant/)
python3 ~/.gemini/config/scripts/skill-janitor.py --sweep --dry-run
python3 ~/.gemini/config/scripts/skill-janitor.py --sweep

# Restore a sleeping skill anytime (or pin a skill so it never sleeps)
python3 ~/.gemini/config/scripts/skill-janitor.py --wake <skill-name>
python3 ~/.gemini/config/scripts/skill-janitor.py --pin <skill-name>
```

> **Note on account-synced skills (`~/.gemini/skills/`)**: Skills synced via **Customizations > Skills** are managed by your Antigravity account rather than `~/.gemini/config/skills/`. `skill-janitor.py --status` measures their exact per-turn prompt token cost and flags packs you can toggle off in **Customizations > Skills** (or via `update_skill(name=..., enabled=False)`).

---

## License

Apache-2.0. See [LICENSE](LICENSE).
