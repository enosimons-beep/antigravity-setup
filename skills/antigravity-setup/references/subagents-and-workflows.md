# Subagents, Slash Commands & Team Packaging Reference

## 1. Built-in Antigravity Subagents (`invoke_subagent`)

Before recommending custom subagents, highlight Antigravity's **4 built-in subagents** when they match the repository's workflow:

| Built-in Subagent | Recommend When | How It Works in Antigravity |
| :--- | :--- | :--- |
| **`research`** | Large codebase (>300 files), monorepos, architecture audits, parallel PR reviews | Read-only sandboxed explorer. Runs broad file/code searches in an isolated context window so the main agent stays lean. |
| **`browser`** | Web apps, dashboards, Next.js/Vite/React UIs, interactive forms (`localhost:<PORT>`) | Built-in webview browser agent (`Model: "flash"` by default) that navigates, clicks, fills forms, and visually verifies local dev servers started with `IsDaemon: true`. |
| **`self`** | Parallel test writing, multi-module refactors, independent verification passes | Full-capability subagent inheriting the parent agent's tools and model in a separate conversation context (`Workspace: "inherit"`). |
| **`teamwork`** | Large multi-milestone builds or multi-component initiatives | Autonomous multi-agent sentinel & orchestrator (pair with the `/teamwork` slash command). |

---

## 2. Specialized Subagent Templates

Antigravity supports two ways to use specialized subagents:
1. **Dynamic Session Subagents (`define_subagent` -> `invoke_subagent`)**: Any project skill (like `.agents/skills/security-audit/SKILL.md`) can instruct Antigravity to call `define_subagent` with curated read-only or write capabilities and launch multiple reviewers concurrently via `invoke_subagent`.
2. **Declarative Custom Agents (`agents/<name>.md`)**: Packaged inside `.agents/agents/<name>.md` (or `.agents/plugins/<plugin>/agents/<name>.md`) for persistent team personas discovered via `/agents` in the CLI and App.

### High-Value Subagent Personas by Codebase Signal

| Codebase Signal | Subagent Name | Capabilities (`define_subagent`) | Focus Prompt |
| :--- | :--- | :--- | :--- |
| Auth, JWT/OAuth, Stripe/billing, PII, SQL/shell inputs | `security-reviewer` | Read-only (`enable_write_tools: false`) | Audit changed files for authz bypasses, IDOR, injection, secret leakage, SSRF, and missing webhook signature verification. Return severity-ranked findings with file/line links. |
| Heavy ORM/SQL, high-traffic APIs, complex React renders | `performance-analyzer` | Read-only (`enable_write_tools: false`) | Detect N+1 queries, missing DB indexes, unbounded payloads, main-thread blocking loops, and unnecessary client bundle imports. |
| Frontend components (`components/`, UI flows) | `ui-accessibility-reviewer` | Read-only (`enable_write_tools: false`) | Check semantic HTML, keyboard focus management, ARIA labels, contrast tokens, loading/empty/error states, and responsive breakpoints. |
| Low test ratio or regression-prone modules | `test-writer` | Write + Run (`enable_write_tools: true`) | Generate unit/integration tests matching existing test fixtures, execute the test command to verify green status, and report coverage gaps. |
| Undocumented REST/GraphQL routes | `api-documenter` | Write (`enable_write_tools: true`) | Extract route params, request/response schemas, status codes, and auth requirements into OpenAPI / Markdown docs without touching runtime code. |

### Example Skill Pattern Spawning Parallel Reviewers

When a repo has both auth/payments and database-heavy routes, recommend a `.agents/skills/deep-review/SKILL.md` that invokes `define_subagent` for `security-reviewer` and `performance-analyzer` (`enable_write_tools: false`) and runs both concurrently in a single `invoke_subagent` call (`Model: "inherit"`, `Workspace: "inherit"`).

---

## 3. Built-in Slash Commands & CLI Workflows to Recommend

Match the user's development style and repo complexity to Antigravity's built-in user slash commands:

| Project / Workflow Signal | Slash Command to Recommend | Why It Helps |
| :--- | :--- | :--- |
| Complex architecture, DB migrations, or multi-file refactors | **`/plan`** & **`/grill-me`** | `/grill-me` interviews the user to resolve ambiguous design trade-offs upfront; `/plan` builds a step-by-step executable plan before touching code. |
| Overnight test/migration sweeps, large coverage backfills, stubborn bug hunts | **`/goal`** | Keeps the agent working thoroughly until explicit completion criteria are verified. |
| Frontend web apps, E2E flow checks, visual UI debugging | **`/browser`** | Delegates interactive verification directly to the built-in browser subagent. |
| Multi-service features or greenfield full-stack builds | **`/teamwork`** | Coordinates a team of autonomous agents across parallel tracks. |
| Managing local setups in `agy` CLI | `/agy-customizations`, `/plugin`, `/hooks`, `/mcp`, `/agents` | Inspects and toggles discovered rules, skills, plugins, hooks, MCP servers, and custom agents in the Antigravity CLI. |

---

## 4. Packaging Setup for a Whole Team (`.agents/plugins/`)

When a repository belongs to a team (or monorepo) that wants **one toggleable bundle** combining rules, skills, hooks, and MCP servers:

```text
.agents/plugins/<team-kit>/
├── plugin.json         # {"name": "<team-kit>", "description": "Team workflows, hooks & MCP"}
├── hooks.json          # Must sit directly at plugin root!
├── mcp_config.json     # Shared team MCP servers (Stdio or Streamable HTTP)
├── rules/
│   └── AGENTS.md       # Consolidated plugin rules
└── skills/
    └── <skill-name>/
        └── SKILL.md
```

- Validate locally on desktop/CLI with: `agy plugin validate --strict .agents/plugins/<team-kit>`
- Register non-standard shared monorepo paths in `.agents/plugins.json` or `.agents/skills.json` using `"entries": [{"path": "tools/agents/plugins"}]`.
