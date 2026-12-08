---
name: graphify
description: Query or build a local deterministic AST codebase knowledge graph (graphify-out/graph.json) to answer structural architecture, caller/callee, dependency-chain, blast-radius, and test-coverage questions in tens of tokens instead of reading dozens of files. Trigger automatically when graphify-out/graph.json exists in the workspace, when exploring cross-module call chains on large codebases (50+ files), or when the user invokes /graphify. Don't use on small repos (<50 files without an existing graphify-out/graph.json) or for single-literal string searches (use rg and view_file directly).
---
# Graphify — AST-First Codebase Knowledge Graph (Antigravity Edition)

*Adapted and hardened from `Graphify-Labs/graphify` (Apache-2.0) for Antigravity's 24 KB skill budget and zero-token AST workflow.*

Graphify maps code definitions, callers, callees, import chains, and test coverage into `graphify-out/graph.json` using **local deterministic Tree-sitter AST parsing** (`0` LLM tokens, nothing leaves the machine).

---

## 1. Break-Even Guardrail (Do Not Burn Tokens)

- **Existing graph (`graphify-out/graph.json` exists)**: **Always query it first** before running multi-file search chains.
- **No graph yet + small repo (<50 source files) + user did NOT explicitly ask for `/graphify`**: **Skip Graphify.** Use `rg` and `view_file` directly—building and querying a graph on a small repo costs more overhead than 1–3 direct file reads.
- **No graph yet + large repo (50+ source files) or explicit `/graphify` request**: Build the **AST-only** graph (`0` LLM tokens). Never run LLM semantic extraction over docs/PDFs/images unless the user explicitly asks for semantic document extraction.

---

## 2. Fast Path: Query an Existing Graph (`graphify-out/graph.json`)

Prefer the terse `file:line` structural commands (each returns tens of tokens—read only the specific line ranges they point to via `view_file`):

```bash
# Precise structural lookups (tens of tokens each)
graphify def <SymbolOrClass.method>         # Exact definition location (file:line)
graphify outline <path/to/file>             # File symbols + line numbers (avoids reading 800-line files)
graphify callers <Symbol>                   # Direct call sites (auto cross-checked with rg; do not re-grep)
graphify callers <Symbol> --depth 3         # Multi-hop blast radius ("what breaks if X changes?")
graphify callees <Symbol>                   # Outgoing calls from Symbol
graphify chain <FromSymbol> <ToSymbol>      # Call path from A down to B with file:line hops
graphify importers <file_or_module>         # Every file importing a module
graphify tests <Symbol>                     # Test files exercising Symbol

# Broad architectural / cross-module questions (token-capped)
graphify query "<expanded keywords>" --budget 1500
graphify query "<expanded keywords>" --dfs --budget 1500
graphify path "<NodeA>" "<NodeB>"
graphify explain "<Node>"
```

- **Vocabulary tip for `graphify query`**: `query` matches node labels by substring + IDF (no stemming/synonyms). Use concrete code identifier roots (e.g., `"auth token middleware session"` rather than abstract prose).
- **If `graphify` CLI is missing but `graphify-out/graph.json` exists**: Load `references/traversal-fallback.md` via `get_skill_resources(name="graphify", filenames=["references/traversal-fallback.md"])` (or `view_file`) for the zero-CLI Python/NetworkX fallback and optional `graphify-mcp` setup.

---

## 3. Building or Updating the Local AST Graph (0 LLM Tokens)

1. **Check if `graphify` is installed**:
   ```bash
   command -v graphify >/dev/null 2>&1 && graphify --version
   ```
   - If not installed, install inside an isolated tool environment (ask first on a user's local machine; in a disposable cloud VM, install with `uv tool install graphifyy` or `python3 -m venv ~/.gemini/venvs/graphify && ~/.gemini/venvs/graphify/bin/pip install -q graphifyy`). **Never** run `pip install --break-system-packages` without explicit permission.

2. **Extract or incrementally update (AST-only, deterministic, 0 tokens)**:
   ```bash
   # Initial build (writes graphify-out/graph.json)
   graphify extract .

   # Incremental refresh after code edits (re-parses changed files only)
   graphify update .
   ```

3. **Git hygiene**:
   - Check `git check-ignore -q graphify-out/` before finishing; remind the user to add `graphify-out/` to `.gitignore` if untracked.
   - Only run `graphify hook install` (git `post-commit` auto-update) if the user explicitly asks to install a git hook.