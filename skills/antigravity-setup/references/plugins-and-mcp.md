# Official Antigravity Catalog Plugins & MCP Server Reference

Always check `<plugins>` in the system prompt first. If a plugin is already connected, mark it as **Already Connected** and do not emit a `<plugin-card>` for it.

---

## 1. Official Antigravity Catalog Plugins (Prefer First)

Whenever a repository uses a platform covered by an official Antigravity plugin, recommend the official plugin over a manual MCP configuration. Render the card on its own line so the user can connect it directly from chat:

```html
<plugin-card catalog-id="<catalog-id>"></plugin-card>
```

- **Activation note to include**:
  - **Pre-installed OAuth CLI plugins** (`github`, `gdrive`, `gdocs`, `gsheets`, `gslides`, `gcalendar`, `gmail`) sync credentials on the next message inside the **same conversation** once connected.
  - **MCP server & skill catalog plugins** (all other catalog IDs below) load at conversation start—tell the user to **start a new conversation** after connecting them.

### Detection Signal -> Official `catalog-id`

| Category | Codebase Signal | `catalog-id` | What It Adds |
| :--- | :--- | :--- | :--- |
| **Live Library Docs** | Fast-moving frameworks/SDKs (`next`, `react`, `prisma`, `drizzle-orm`, `ai`, `langchain`, `fastapi`) | `context7` | Version-specific documentation & code examples from source repos |
| **Google / Web Docs** | `@google-cloud/*`, `@google/genai`, Firebase, Flutter, Android, Modern Web | `google-developer-knowledge` / `modern-web-guidance-plugin` | Official Google & modern web documentation retrieval |
| **Source Control & PRs** | `.git` with `github.com` remote, `.github/workflows/` | `github` | Authenticated `gh` CLI + PR review, issue triage, Actions debugging |
| **Code Review & Quality** | PR-heavy repo, `sonar-project.properties`, security/governance needs | `coderabbit` / `qodo` / `sonarqube` | Automated diff review, repo history analysis, and code quality gates |
| **Frontend & Deployment** | `next` / `vercel.json` / `@vercel/*` | `vercel-plugin` | Next.js, AI SDK, and Vercel deployment skills + MCP |
| **Edge & Workers** | `wrangler.toml` / `wrangler.jsonc` / `@cloudflare/*` | `cloudflare` | Cloudflare Workers, KV/R2/D1, and platform skills |
| **Static / Jamstack / PaaS** | `netlify.toml` or `railway.json` / `railway.toml` | `netlify` / `railway` | Platform deployment, functions, logs, and environment management |
| **BaaS & Databases** | `@supabase/supabase-js` / `supabase/` directory | `supabase` | Official Supabase MCP + schema, RLS, and edge function skills |
| **BaaS & Mobile** | `firebase.json` / `firebase` / `firebase-admin` | `firebase` | Firebase backend, Firestore, Auth, Hosting, and Genkit workflows |
| **Document & Graph DBs** | `mongodb` / `mongoose` / `pymongo` or `neo4j-driver` / `neo4j` | `mongodb-atlas` / `neo4j` | Managed MongoDB Atlas MCP or Neo4j Cypher/graph modeling skills |
| **Data & Warehousing** | `databricks-*` or BigQuery / GCP data pipelines | `databricks` / `dak` | Databricks Lakeflow/Spark skills or Google Data Agent Kit |
| **Authentication** | `@clerk/*` or `@auth0/*` / `auth0-python` | `clerk` / `auth0` | Framework auth setup, RBAC, organizations, webhooks, debugging |
| **Payments & Billing** | `stripe` / `@stripe/*` | `stripe` | Official Stripe MCP + customer, product, and webhook workflows |
| **Error & APM Monitoring** | `@sentry/*` / `sentry-sdk` | `sentry` | Production error investigation, stack traces, and release correlation |
| **Observability & On-Call** | `dd-trace` / `datadog`, Grafana, Dynatrace, Better Stack, incident.io | `datadog` / `grafana-cloud-mcp` / `dynatrace` / `betterstack` / `incident-io` | Live logs, metrics, traces, dashboards, and incident triage |
| **LLM Tracing & Evals** | `arize` / `phoenix` / OpenTelemetry LLM spans | `arize-skills` | Trace queries, datasets, evaluations, and prompt experiments |
| **Issue Tracking & Docs** | Linear links/`.linear`, `*.atlassian.net` (Jira/Confluence), Notion, ClickUp, Monday, Trello | `linear` / `atlassian-twg-cli` / `notion` / `clickup` / `monday` / `trello` | Live issue, spec, and project context inside Antigravity |
| **Design & Browser QA** | Figma links/tokens, complex Chrome debugging, or cloud browser automation | `figma` / `chrome-devtools-plugin` / `browse` | Design-to-code Connect, Chrome DevTools/Puppeteer, or Browserbase |
| **Mobile & Game Dev** | `pubspec.yaml` (Dart/Flutter), Android `build.gradle`, Unity `ProjectSettings/` | `flutter` / `android-cli-plugin` / `unity` | Official Flutter/Dart MCP+skills, Android CLI, or Unity skills |
| **AI, Maps & APIs** | `@google/genai`, `antigravity` SDK, Google Maps APIs, `*.postman_collection.json` | `gemini-api` / `google-antigravity-sdk` / `google_maps_platform` / `postman` | Official Gemini API, Antigravity Python SDK, Maps, or Postman API lifecycle |
| **Security & SCA** | Dependency vulnerability scanning, cloud risk, threat intel | `endor-labs-agent-kit` / `orca-security` / `virustotal` | SCA/SAST remediation, cloud attack-path queries, or IOC checks |

---

## 2. Custom MCP Servers (`mcp_config.json`)

Recommend a custom `mcp_config.json` entry when the codebase uses an external tool/database **without** an official catalog plugin (for example: **Convex**, raw local **PostgreSQL/SQLite**, local **Playwright MCP** on desktop/IDE, **GitLab**, or internal company MCP endpoints).

### Where `mcp_config.json` Lives
- **Global (personal machine)**: `~/.gemini/config/mcp_config.json`
- **Workspace / Team-Shared**: Package inside a workspace plugin at `.agents/plugins/<project-mcp>/mcp_config.json` alongside a minimal `.agents/plugins/<project-mcp>/plugin.json` (`{"name": "<project-mcp>"}`) and commit to git! *(Unlike Claude Code, Antigravity does NOT read a root `.mcp.json` file directly.)*

### Supported Transports
1. **Stdio (local CLI/npx/uvx process)** — requires `"command"`, optional `"args"` and `"env"`.
2. **Streamable HTTP (remote MCP endpoint)** — requires `"url"` pointing to a **Streamable HTTP** endpoint (typically `/mcp`).
   - **Important**: Legacy HTTP+SSE (`/sse`, MCP spec 2024-11-05) is **not** supported natively; wrap legacy SSE endpoints with a stdio bridge (`npx -y mcp-remote https://example.com/sse`).

### Common `mcp_config.json` Templates

```json
{
  "mcpServers": {
    "convex": {
      "command": "npx",
      "args": ["-y", "convex@latest", "mcp", "start"]
    },
    "postgres": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-postgres", "postgresql://localhost:5432/mydb"]
    },
    "playwright": {
      "command": "npx",
      "args": ["-y", "@playwright/mcp@latest"]
    },
    "internal-remote-mcp": {
      "url": "https://mcp.internal.example.com/mcp"
    }
  }
}
```

> **Remote vs. Local Browser Note**: Antigravity already includes a built-in **`browser`** subagent (`invoke_subagent` with `TypeName: "browser"`). Recommend the built-in `browser` subagent first for live UI verification, and only recommend `@playwright/mcp` when the user specifically needs Playwright locator/codegen MCP tools on a local desktop/IDE machine.
