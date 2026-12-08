---
name: antigravity-setup
description: Analyze a codebase and recommend tailored Antigravity customizations and automations (official catalog plugins via <plugin-card>, workspace rules in AGENTS.md/GEMINI.md, skills in .agents/skills/, protojson lifecycle hooks in .agents/hooks.json, mcp_config.json MCP servers, subagents, and slash commands). Use when the user asks to set up or optimize Antigravity for a project, recommend automations/hooks/MCPs/plugins/skills for a repo, or audit their Antigravity workspace configuration. Don't use for installing project dependencies or running environment builds in a cloud VM (use env-setup) or for general Antigravity documentation queries without scanning a codebase (use agy-customizations or antigravity-guide).
---
# Antigravity Setup & Automation Recommender (`antigravity-setup`)

*Native Antigravity adaptation inspired by Anthropic's Apache-2.0 `claude-code-setup` plugin, rebuilt around Antigravity's customization system, official plugin catalog, `protojson` hooks, and subagent architecture.*

Analyze a repository's stack, tooling, and existing Antigravity setup to recommend the highest-leverage automations across all 6 Antigravity extensibility layers.

**This skill is read-only by default.** It inspects the codebase and current environment, then outputs a tailored, copy-pasteable setup plan. Do **not** create or modify project files during the scan unless the user explicitly asks you to apply the recommendations.

---

## Bundled Reference Catalogs (Progressive Disclosure)

Load only the reference files needed for your recommendations via `get_skill_resources(name="antigravity-setup", filenames=[...])` (or via `view_file` on `./references/<file>` when running from a local filesystem skill folder):

- `references/plugins-and-mcp.md` — Maps detected SDKs/services to Antigravity's **120+ official Catalog Plugins** (`<plugin-card>`) and custom `mcp_config.json` servers (Stdio & Streamable HTTP).
- `references/hooks-patterns.md` — Drop-in `.agents/hooks.json` templates using Antigravity's strict camelCase `protojson` stdin/stdout contract (`SessionStart` <50ms skill/context auto-router, `PreToolUse` guards, `PostToolUse` formatters, `Stop` typecheck gate, plus `rtk` CLI compression).
- `references/skills-and-rules.md` — Ready-to-paste **~300-token Lean `AGENTS.md` / `GEMINI.md` Template** (terse output, surgical edits, threshold-gated subagents/Graphify, automatic skill routing), custom `.agents/skills/` blueprints, and vetted token-saving/community skills (`graphify`, `impeccable`, `superpowers`).
- `references/subagents-and-workflows.md` — Built-in subagents (`research`, `browser`, `self`, `teamwork`), custom `define_subagent` templates, slash commands (`/plan`, `/goal`, `/browser`, `/grill-me`, `/teamwork`), and team plugin packaging.

---

## Output Principles

1. **Recommend the top 1–2 items per relevant category**: Keep recommendations high-signal and specific to detected files/dependencies. Skip categories that don't add clear value to the repo.
2. **Deep-dive mode**: If the user asks about a single category (e.g., *"what hooks should I add?"* or *"how do I save tokens on this repo?"*), focus exclusively on that category and provide **3–5 tailored options** with complete configs.
3. **Protect the user's token budget**: Never recommend forcing 5+ skills to auto-load on every prompt. Put universal habits (terse output, surgical diffs, exact build/test commands, automatic domain-skill routing, and >6-file subagent thresholds) into a compact **~300-token `AGENTS.md`** rule, and only recommend **`graphify`** (AST-only mode) on codebases with **50+ source files** (or existing `graphify-out/graph.json`).
4. **Never re-recommend what is already active**: Always inspect `list_skills`, connected `<plugins>`, and existing `.agents/` / `AGENTS.md` / `GEMINI.md` files first. Acknowledge active setups briefly and recommend only net-new improvements or fixes for broken/legacy configs (such as unmigrated `.claude/` or `.agent/workflows/` files).
5. **Emit valid Antigravity syntax only**: Never output Claude Code paths (`.claude/settings.json`, `.mcp.json`, `CLAUDE.md`, `.claude/agents/`) or non-protojson hook scripts.

---

## Step-by-Step Workflow

### Phase 1: Environment & Codebase Scan (Read-Only)

1. **Check active Antigravity customizations**:
   - Call `list_skills` to see which built-in and custom skills are already installed (and note if dormant domain packs like 20+ unused trading/cloning skills are crowding the 20k-token skill budget).
   - Check the `<plugins>` block in your system context to see which official plugins are already connected.
2. **Scan the repository root, source file count, and manifests** (single fast read-only command via `run_command`):

```bash
# Stack manifests, linters, tests, CI, existing agent configs, graphify state, and approximate source file count
ls -la package.json pnpm-workspace.yaml pyproject.toml requirements.txt Cargo.toml go.mod pom.xml build.gradle pubspec.yaml \
  tsconfig.json .prettierrc* prettier.config.* .eslintrc* eslint.config.* biome.json ruff.toml mypy.ini pyrightconfig.json \
  playwright.config.* vitest.config.* jest.config.* pytest.ini \
  wrangler.toml vercel.json netlify.toml railway.json firebase.json supabase/ convex/ prisma/ drizzle.config.* docker-compose* Dockerfile \
  GEMINI.md AGENTS.md CLAUDE.md .cursorrules .agents/ .agent/ .claude/ graphify-out/ .github/workflows/ 2>/dev/null
git ls-files 2>/dev/null | wc -l
```

3. **Inspect key dependency signals** using `view_file` on detected manifests (`package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod`) and any existing `AGENTS.md`, `GEMINI.md`, `.agents/`, or legacy `CLAUDE.md` / `.claude/` files.

**Signal-to-Recommendation Matrix:**

| Detected Signal | What It Informs |
| :--- | :--- |
| `CLAUDE.md`, `.claude/`, `.cursorrules`, `.agent/workflows/` | Migration opportunities to `AGENTS.md`, `.agents/skills/`, `.agents/hooks.json` (and `migrate-workflows`) |
| Missing `AGENTS.md` / `GEMINI.md` | **Lean ~300-token `AGENTS.md`** (exact build/test commands, terse output, surgical diffs, automatic skill router) |
| Large repo (**50+ tracked files**) or `graphify-out/` | **`graphify` (AST-only mode, 0 LLM tokens)** + `SessionStart` auto-detection hook |
| Third-party SDKs (`@supabase/*`, `stripe`, `@sentry/*`, `@clerk/*`, `firebase`, `wrangler.toml`, `vercel.json`, popular frameworks) | Official Antigravity Catalog Plugins (`<plugin-card>`) or `mcp_config.json` (`references/plugins-and-mcp.md`) |
| Formatters/linters (`prettier`, `eslint`, `biome`, `ruff`, `black`, `gofmt`, `rustfmt`) | `PostToolUse` auto-format hook on `replace_file_content\|multi_replace_file_content\|write_to_file` (`references/hooks-patterns.md`) |
| `.env*`, `secrets*`, lockfiles (`pnpm-lock.yaml`, `package-lock.json`, `Cargo.lock`, `uv.lock`) | `PreToolUse` protection hook returning `{"decision": "deny"}` (`references/hooks-patterns.md`) |
| Test suites (`vitest`, `jest`, `pytest`, `cargo test`, `go test`) | `Stop` verification hook (with `continuationActive` guard) + `gen-test` skill or `test-writer` subagent |
| Repeatable domain workflows (migrations, OpenAPI routes, UI components, releases, PR checklists) | `.agents/skills/<name>/SKILL.md` workspace skills (`references/skills-and-rules.md`) |
| Auth/payments, large monorepo (>500 files), heavy SQL/ORM, or complex UI flows | `research` / `browser` subagents, `define_subagent` reviewers, and `/plan`, `/goal`, `/browser`, `/teamwork` (`references/subagents-and-workflows.md`) |

---

### Phase 2: Load Relevant References & Select Top Recommendations

Call `get_skill_resources` for the categories matching the repo's signals and pick the **top 1–2 highest-impact recommendations per category**:

1. **Workspace Rules (`AGENTS.md` / `GEMINI.md`)** — Recommend the **Lean ~300-Token `AGENTS.md` Template** (`references/skills-and-rules.md`) tailored with the repo's exact package manager, test, and typecheck commands.
2. **Plugins & MCP Servers** — Prefer an **Official Antigravity Catalog Plugin** whenever one exists; fall back to `mcp_config.json` (Stdio or Streamable HTTP) for custom or uncataloged services.
3. **Skills & Token Optimization (`.agents/skills/` or Global)** — Project-specific runbooks (`create-migration`, `pr-check`, `new-component`, `api-doc`), `graphify` (AST-only, **only on 50+ file repos**), and toggling off unused global skill packs when they crowd the 20k-token budget.
4. **Lifecycle Hooks (`.agents/hooks.json`)** — Deterministic `SessionStart` context/skill router, `PreToolUse` guards, `PostToolUse` formatters, or `Stop` verification gates using strict camelCase `protojson` (plus `rtk` on local CLI).
5. **Subagents & Slash Workflows** — Built-in (`research`, `browser`, `self`, `teamwork`), custom `define_subagent` specs, and matching slash commands (`/plan`, `/grill-me`, `/goal`, `/browser`, `/teamwork`).
6. **Team Packaging (Optional)** — Bundling workspace rules, skills, hooks, and MCP configs into `.agents/plugins/<team-kit>/plugin.json` when multiple team members share the repo.

---

### Phase 3: Present the Antigravity Setup Report

Structure the report cleanly:

```markdown
## Antigravity Setup Recommendations

### Codebase & Environment Profile
- **Stack**: [language, framework, package manager, test runner]
- **Already Active in Antigravity**: [connected plugins + relevant installed skills + existing AGENTS.md/.agents files]
- **Migration Notes** *(if `.claude/`, `CLAUDE.md`, or `.agent/workflows/` found)*: [1-2 line summary of what can be ported cleanly]

---

### 1. Workspace Rules (`AGENTS.md`)
#### [Recommendation Title]
- **Why**: [specific repo signal]
- **Where**: `AGENTS.md` (repo root)

---

### 2. Plugins & MCP Servers
#### [Official Catalog Plugin or MCP Server Name]
- **Why**: [specific dependency/config detected]
- **Connect / Configure**: [either a `<plugin-card catalog-id="..."></plugin-card>` on its own line OR a `mcp_config.json` snippet]

---

### 3. Skills (`.agents/skills/`)
#### [Skill Name]
- **Why**: [repeatable workflow detected]
- **Where**: `.agents/skills/<name>/SKILL.md`

---

### 4. Lifecycle Hooks (`.agents/hooks.json`)
#### [Hook Name]
- **Why**: [detected formatter, `.env`, lockfile, or test suite]
- **Where**: `.agents/hooks.json` (include working `protojson` snippet)

---

### 5. Subagents & Workflows
#### [Subagent / Slash Command]
- **Why**: [codebase complexity, UI surface, or security/perf need]
- **How to Run**: [exact `define_subagent` / `invoke_subagent` pattern or `/plan`, `/browser`, `/goal`, `/teamwork` tip]

---

**Want deeper options?** Ask for 3–5 more ideas in any category (e.g., *"show me more `.agents/hooks.json` patterns"*).
**Want me to set any of these up?** Tell me which numbers/items to scaffold and I will create and verify them.
```

> **Important `<plugin-card>` rule**: Only emit `<plugin-card catalog-id="<id>"></plugin-card>` for plugins that exist in Antigravity's official catalog (verified in `references/plugins-and-mcp.md`) and are **not** already listed in `<plugins>`. Place each `<plugin-card>` tag on its own line. Do **not** run any CLI of an unconnected plugin.