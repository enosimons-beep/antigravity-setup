# Global Agent Operating Rules (`~/.gemini/config/GEMINI.md`)

## Workspace Precedence
- Defer to repository `AGENTS.md` / `GEMINI.md` for project-specific build, test, lint, and architecture rules.

## Execution & Token Discipline
- **Concise output**: Keep chat responses direct and low-fluff. Never skip reading callers, checking types, or verifying changes.
- **Surgical edits**: Surface hidden assumptions on ambiguous specs instead of guessing; touch only lines required by the task; preserve existing style and comments; verify with real command output before claiming done.
- **Threshold-gated search**:
  - If `graphify-out/graph.json` exists, query `graphify` (`def`, `callers`, `importers`, `outline`, `query --budget 1500`) before multi-file greps.
  - For 1–5 file lookups, use `rg` and `view_file` directly. Only spawn the `research` subagent when exploration spans **6+ files** or noisy logs so raw dumps stay out of the main context.

## Automatic Skill Auto-Router (Load On-Demand Only When Matched)
- Repo setup, hooks, MCP, or Antigravity audit -> `lookup_skill("antigravity-setup")`
- Existing `graphify-out/graph.json` or 50+ file call-chain analysis -> `lookup_skill("graphify")`
- Frontend UI, styling, or design systems -> `lookup_skill("impeccable")`
- Signup, auth, onboarding, paywalls, billing, or cancel flows -> `lookup_skill("product-cro")`
- Complex multi-file features, architecture refactors, or root-cause bugs -> `lookup_skill("superpowers")`
- Cross-session decisions or bugfixes -> recall/log via `claude-mem` (if installed)
