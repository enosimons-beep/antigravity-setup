# Workspace Rules (`AGENTS.md` / `GEMINI.md`) & Skills (`.agents/skills/`) Reference

## 1. Rules vs. Skills: Put Each Customization in the Right Layer

Unlike Claude Code (which often puts coding conventions inside `user-invocable: false` skills), Antigravity separates **always-on directory rules** from **on-demand procedural skills**:

| Use **`AGENTS.md` / `GEMINI.md`** (Workspace Rules) For | Use **`.agents/skills/<name>/SKILL.md`** (Skills) For |
| :--- | :--- |
| Exact build, lint, typecheck, and single-test commands | Multi-step repeatable workflows (migrations, releases, PR reviews, scaffolding) |
| Architectural boundaries & directory conventions (hierarchical: subfolder `AGENTS.md` files apply only to their subtree) | Bundled templates, checklists, `scripts/`, and bulky `references/` loaded progressively |
| Forbidden patterns, API constraints, and naming rules | Specialized domain expertise only needed on matching tasks |

### `AGENTS.md` Size & Budget Limits
- **Per-file cap**: `24,000` bytes (24 KB). Keep root `AGENTS.md` crisp (~30–100 lines) and place subsystem-specific rules in `packages/<pkg>/AGENTS.md` or `src/<domain>/AGENTS.md`.
- **Aggregate rules budget**: `20,000` tokens across all active rules (over-budget rules are demoted to file path pointers).
- **Migration**: If the repo already has `CLAUDE.md` or `.cursorrules` with good project commands and conventions, recommend consolidating its project-agnostic rules into `AGENTS.md`.

### Ready-to-Paste Lean `AGENTS.md` / Global `~/.gemini/config/GEMINI.md` Template (~300 Tokens)

Instead of forcing 5+ methodology/token skills to auto-load via `lookup_skill` on every turn (which wastes ~8,000 tokens upfront), recommend this compact always-on `AGENTS.md` block tailored with the project's real build/test commands:

```markdown
# Agent Operating Rules

## Commands (Project Root)
- Build / Typecheck: `<e.g. pnpm typecheck>`
- Test (single file): `<e.g. pnpm vitest run path/to/file.test.ts>`
- Lint / Format: `<e.g. pnpm lint>`

## Execution & Token Discipline
- **Concise output**: Keep chat responses direct and low-fluff (cuts output tokens 50–70% and streams ~2x faster). Never cut corners on reading callers or verifying changes.
- **Surgical edits**: State assumptions on ambiguous specs instead of guessing; touch only lines required by the task; preserve existing style and comments; verify with real command output before claiming done.
- **Threshold-gated search**:
  - If `graphify-out/graph.json` exists, query `graphify` (`def`, `callers`, `importers`, `outline`, `query --budget 1500`) before multi-file grep chains.
  - For 1–5 file lookups, use `rg` and `view_file` directly. Only spawn the `research` subagent (or `flash` worker when requested) when an exploration spans **6+ files** or noisy logs so raw search dumps stay out of the main thread.

## Automatic Skill Routing (Load On-Demand Only When Matched)
- Frontend UI / styling / components -> `lookup_skill("impeccable")`
- Signup, auth, onboarding, paywalls, billing, or cancel flows -> `lookup_skill("product-cro")`
- Complex multi-file features, architecture changes, or stubborn root-cause bugs -> `lookup_skill("superpowers")`
- Cross-session architectural decisions / bugfixes -> log or recall via `claude-mem` (if active)
```

---

## 2. Built-in, Token-Saving & Vetted Ecosystem Skills (Only If Missing from `list_skills`)

Always check `list_skills` first so you **never** recommend installing a skill the user already has! Also flag if 20+ dormant domain skills (e.g., unused trading or app-cloning packs) are active at once, suggesting toggling dormant packs off in **Customizations > Skills** to sharpen auto-selection.

### Built-in Skills to Highlight When Relevant
- **`env-setup`**: Recommend running when onboarding a repo into a cloud VM environment so dependencies, compilers, and test runners are verified and saved as a repeatable setup.
- **`migrate-workflows`**: Recommend immediately if `.agent/workflows/` or `~/.gemini/antigravity/global_workflows/` legacy workflow files are detected.
- **`web-app-development`** / **`generative_ui`**: Already built-in for web scaffolding and interactive visual HTML artifacts.

### High-Value Community & Token-Saving Skills (Require `find-skills` Security Audit Before Installing)
When recommending third-party skills that are **not** yet in `list_skills`, tell the user you can fetch, security-audit (via `find-skills`), convert, and install them:

| Codebase Signal | Candidate Skill / Tool & Canonical Source | Value & Honest Break-Even Rule |
| :--- | :--- | :--- |
| Large repo (**50+ source files**) | `graphify` (`Graphify-Labs/graphify`, slim AST-first edition) | Local Tree-sitter AST graph (`0` LLM tokens) for `def`/`callers`/`chain` in tens of tokens. **Skip on <50-file repos.** |
| Local laptop/PC CLI with verbose `git`/test logs | `rtk` (`rtk-ai/rtk`, Rust CLI binary + hook) | Shrinks verbose `git diff`, `pytest`, `cargo test`, and `npm test` stdout by 60–90% before it enters context. |
| Complex feature work / TDD discipline | `superpowers` (`obra/superpowers`) + `karpathy-guidelines` | Spec-first planning, RED-GREEN-REFACTOR TDD, surgical diffs |
| Frontend UI / design systems / landing pages | `impeccable` (`pbakaus/impeccable`) + `variate` | Anti-slop UI design craft floor, critique/polish commands, A/B variations |
| React / Next.js performance & composition | `react-best-practices` / `composition-patterns` (`vercel-labs/agent-skills`) | Eliminates waterfalls, bundle bloat, and prop-drilling anti-patterns |
| SaaS signup, onboarding, pricing, billing | `product-cro` (`coreyhaines31/marketingskills` adaptation) | Minimum Path to Value onboarding, contextual paywalls, cancel/save flows |
| Cross-session project memory | `claude-mem` (`thedotmack/claude-mem` adaptation) | Persistent SQLite + FTS5 decision/bugfix recall in `~/.gemini/claude-mem/` (~10x progressive disclosure savings) |
| Office docs / PDF ingestion & generation | `markitdown` + `anthropics/skills` (`pdf`, `docx`, `xlsx`, `pptx`) | Document extraction to Markdown and structured Office/PDF generation |
| Building custom MCP servers | `mcp-builder` (`anthropics/skills`) | Best-practice MCP tool schema and transport design |

---

## 3. Custom Project Skills Blueprints (`.agents/skills/<name>/SKILL.md`)

Recommend creating repo-specific skills in **`.agents/skills/<name>/SKILL.md`** (committed to git so the whole team gets them automatically; or declared in `.agents/skills.json` if stored in a custom monorepo folder like `tools/agents/skills`).

### Antigravity `SKILL.md` Authoring Standards
- **Frontmatter**: Only standard `name` (<=64 chars, lowercase hyphenated) and `description` (<=1,024 chars, third-person, stating **what** it does, **when** to use it, and a brief **`Don't use for...`** negative trigger). Do **not** include Claude-only keys (`disable-model-invocation`, `user-invocable`, `allowed-tools`, `context: fork`, `` !`cmd` ``, `$ARGUMENTS`).
- **Body**: Keep under **500 lines** and **24,000 bytes**. Move schemas/checklists into `references/` and validation logic into executable `scripts/`.

### High-Leverage Project Skill Candidates

| Detected Signal | Skill to Recommend | What to Bundle in `.agents/skills/<name>/` |
| :--- | :--- | :--- |
| Prisma / Drizzle / Alembic / SQL migrations | `create-migration` | `SKILL.md` + `scripts/validate-migration.sh` (dry-run schema check, reversible rollback rules, zero-downtime checklist) |
| Express / FastAPI / Next.js / Go API routes | `api-endpoint` or `api-doc` | `SKILL.md` + `references/openapi-template.yaml` (standard error envelope, auth middleware, Zod/Pydantic validation, OpenAPI update) |
| Component library (`src/components/`, Storybook) | `new-component` | `SKILL.md` + `resources/component.tsx.tmpl` (design tokens, a11y attributes, unit test + story co-location) |
| Low test coverage or strict test conventions | `gen-test` | `SKILL.md` + `examples/sample.test.ts` (fixtures/mocking conventions, exact single-file test runner command) |
| GitHub PR workflow / team checklist | `pr-check` | `SKILL.md` + `references/checklist.md` (runs `git diff` / `gh pr diff`, verifies migrations, security, tests, and breaking changes) |
| Tagged releases / `CHANGELOG.md` | `release-notes` | `SKILL.md` (reads `git log <last-tag>..HEAD`, groups `feat`/`fix`/`breaking`, drafts changelog & GitHub release notes) |

### Example Antigravity `SKILL.md` Snippet

```markdown
---
name: create-migration
description: >-
  Generate and validate a reversible database migration following this
  repository's schema conventions. Use when adding or modifying database tables,
  columns, indexes, or constraints. Don't use for read-only database queries or
  seed data scripts.
---
# Create Database Migration

1. Inspect current schema definitions and recent migrations in `prisma/migrations/` (or `migrations/`).
2. Draft the migration ensuring backwards-compatible column changes (avoid destructive drops without explicit user confirmation).
3. Run `./scripts/validate-migration.sh` via `run_command` to verify syntax and schema consistency.
4. Summarize schema diffs and any required backfill steps.
```
