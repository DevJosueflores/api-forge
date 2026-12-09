# Generic cloud deployment (secondary infrastructure)

Claude Code integration is API Forge's priority contribution track; see
[CLAUDE_CODE.md](CLAUDE_CODE.md). This document covers only the secondary, generic
container/OpenAPI deployment path. The current MVP does **not** yet include a
tested adapter for a specific cloud provider or an official Claude Code/Anthropic
connector. Provider-specific work should land as reviewed connectors,
deployment recipes, or clients with reproducible tests.

## Run with Docker Compose (local starter setup)

```bash
docker compose up --build
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/openapi.json
curl http://127.0.0.1:8000/api/authors
```

API Forge is a real, working tool, not a demo. Compose creates a starter SQLite database with sample data in a named volume only if it does not
exist. For a real deployment, provision or mount the real database through the
platform and run `api-forge serve`; the starter data is only for trying the tool, not a production
data strategy.

## Build and run the image directly

```bash
docker build -t api-forge .
docker volume create api-forge-data
docker run --rm -v api-forge-data:/data api-forge \
  api-forge init --db /data/starter.db
docker run --rm -p 8000:8000 -v api-forge-data:/data api-forge
```

The image runs as a non-root user and defines a `/health` healthcheck.

## Environment variables

CLI flags override environment variables.

| Variable | Default | Purpose |
| --- | --- | --- |
| `API_FORGE_CONNECTOR` | `sqlite` | Registered connector name |
| `API_FORGE_DB` | none for CLI; `/data/starter.db` in Docker | Connector target/database path |
| `API_FORGE_HOST` | `127.0.0.1`; `0.0.0.0` in Docker | Bind host |
| `API_FORGE_PORT` | `8000` | Bind port |
| `PORT` | fallback if `API_FORGE_PORT` is unset | Common cloud-platform port |
| `API_FORGE_SCHEMA_REFRESH_SECONDS` | `1` | Schema cache TTL; `0` rescans every API/OpenAPI request |
| `API_FORGE_CREDITS_LEDGER` | unset (credits disabled) | Append-only credit ledger path |

Example without Docker:

```bash
API_FORGE_DB=/data/app.db API_FORGE_HOST=0.0.0.0 PORT=9000 \
  api-forge serve
```

## How Claude Code clients and other platforms consume the deployed API

1. Deploy API Forge behind the platform's reviewed TLS/authentication controls.
2. Point the platform or client generator at `GET /openapi.json`.
3. Generate/import a client from that OpenAPI 3.1 document, or call the JSON
   CRUD routes directly.
4. Use `GET /health` for platform health checks.
5. When the source schema changes, API Forge rescans after the configured TTL
   and regenerates `/openapi.json` without restarting; clients should refresh
   their imported OpenAPI document to discover new tables/columns.

This generic OpenAPI contract is the integration surface available today. An
official Claude Code/Anthropic adapter is only supported after it is implemented
and tested through official, permitted surfaces;
prepared work is listed in [CONTRIBUTOR_ISSUES.md](CONTRIBUTOR_ISSUES.md).

## Production warning

The MVP has no built-in authentication or authorization. Do not expose it
directly to the public internet. Put reviewed authentication, TLS, rate
limiting, network policy, backups, and secret management in front of it, and
use a database/connector appropriate for the deployment.

Credits are documented in [CREDITS.md](CREDITS.md): balances only grow from
real, evidenced events through official mechanisms; without an official
adapter connected, no external credit is claimed.
