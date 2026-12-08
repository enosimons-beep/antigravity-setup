# Graphify Inline Fallback & MCP Server Setup

Use this reference when `graphify-out/graph.json` exists in a repository without the `graphify` CLI binary on `PATH`, or when wiring up `graphify-mcp` in `mcp_config.json`.

---

## 1. Zero-Dependency Python Traversal of `graphify-out/graph.json`

`graphify-out/graph.json` uses standard node-link JSON (`nodes` + `links`/`edges`) and can be queried with pure Python stdlib (no `networkx` required):

```bash
python3 -c '
import collections, json, sys
from pathlib import Path

p = Path("graphify-out/graph.json")
if not p.exists():
    sys.exit("No graphify-out/graph.json found.")

data = json.loads(p.read_text(encoding="utf-8"))
nodes = {n["id"]: n for n in data.get("nodes", [])}
edges = data.get("links") or data.get("edges") or []

terms = [t.lower() for t in sys.argv[1:] if len(t) >= 3]
scored = sorted(
    ((sum(1 for t in terms if t in (n.get("label", "") + " " + n.get("source_file", "")).lower()), nid)
     for nid, n in nodes.items()),
    reverse=True,
)
seeds = [nid for s, nid in scored[:4] if s > 0]
if not seeds:
    sys.exit(f"No matching nodes for terms: {terms}")

adj = collections.defaultdict(list)
for e in edges:
    u, v = e.get("source"), e.get("target")
    if u in nodes and v in nodes and u != v:
        adj[u].append((v, e))
        adj[v].append((u, e))

visited = set(seeds)
q = collections.deque((s, 0) for s in seeds)
while q:
    cur, d = q.popleft()
    if d >= 2:
        continue
    for nxt, _ in adj[cur]:
        if nxt not in visited and len(visited) < 40:
            visited.add(nxt)
            q.append((nxt, d + 1))

for nid in visited:
    n = nodes[nid]
    print(f"NODE {n.get(\"label\", nid)} [{n.get(\"source_file\", \"\")}:{n.get(\"source_location\", \"\")}]")
for e in edges:
    u, v = e.get("source"), e.get("target")
    if u in visited and v in visited and u != v:
        print(f"EDGE {nodes[u].get(\"label\", u)} --{e.get(\"relation\", \"\")} [{e.get(\"confidence\", \"\")}]--> {nodes[v].get(\"label\", v)}")
' auth token session
```

---

## 2. Optional `graphify-mcp` Server (`mcp_config.json`)

For large repositories on a local desktop/laptop (`Antigravity App`, `Antigravity IDE`, or `agy` CLI), install the MCP extra once:

```bash
uv tool install "graphifyy[mcp]"
```

Then register `graphify-mcp` in `~/.gemini/config/mcp_config.json` (or `.agents/plugins/<repo-kit>/mcp_config.json`):

```json
{
  "mcpServers": {
    "graphify": {
      "command": "graphify-mcp"
    }
  }
}
```
