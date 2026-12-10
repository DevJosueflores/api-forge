# API Forge

**Connectors meet. Structure is scanned. A real API is forged.**

![API Forge architecture loop: connectors scan schema into the core, generating OpenAPI and a real API primarily for Claude Code and other platforms](docs/architecture-loop-claude-code.svg)

*Connectors → scan → OpenAPI → real API → **CLAUDE CODE** (priority integration).*

API Forge is a real, working Python tool — not a demo — built primarily for
Claude Code workflows to generate a real HTTP API from the real structure of a connected source. It is not a mock or synthetic API generator:
the first connector scans an actual SQLite database, normalizes its tables,
columns, types, primary keys, and foreign keys, generates an OpenAPI 3.1
document from that scan, and serves real CRUD operations against the database.

The core uses only the Python standard library.

## How it works

1. **Connect** — a connector reaches a real source system. Today that is a
   real SQLite database file; PostgreSQL and MySQL are roadmap connectors.
2. **Scan** — the connector reads the real structure: tables, columns, types,
   primary keys, and foreign keys. Nothing is invented or hard-coded per table.
3. **Normalize** — API Forge turns that scan into one internal schema model
   with an allowlist of tables and columns that may be exposed.
4. **Generate** — from the normalized schema it generates an OpenAPI 3.1
   document (`openapi.json` / `/openapi.json`) describing every route.
5. **Serve** — a real HTTP server exposes CRUD routes such as
   `GET /api/authors` and `POST /api/authors`, reading and writing the actual
   database. Create returns `201`, patch `200`, delete `204`.
6. **Refresh live** — if the schema changes while the server runs (for
   example a new table), the API and OpenAPI document pick it up after the
   refresh interval, without restarting.
7. **Support Claude Code** — Claude Code is the priority consumer/integration
   target for the generated OpenAPI + JSON API. No official Claude
   Code/Anthropic connector is claimed yet; see
   [docs/CLAUDE_CODE.md](docs/CLAUDE_CODE.md).

In short: **real source → connector scan → normalized schema → OpenAPI 3.1 →
real CRUD API → Claude Code and other platforms.**

## Status

Alpha MVP (`0.1.0`). Implemented today:

- Extensible connector interface and registry.
- Real SQLite connector with schema scanning.
- OpenAPI 3.1 generation.
- Real stdlib HTTP server with list, get, create, replace, patch, and delete.
- `/health` and `/openapi.json` endpoints.
- CLI commands for starter data, scanning, OpenAPI generation, and serving.
- Live schema refresh: new tables/columns appear in the API and OpenAPI
  document without restarting (1-second cache by default; configurable).
- Generic Docker/Compose deployment path with environment variables and a
  `/health` healthcheck; see [docs/CLOUD.md](docs/CLOUD.md). Generic cloud deployment is supporting
  infrastructure, not the primary integration target.
- Credit ledger (append-only, hash-chained) that only records `earn` entries
  from real, verifiable events (official reward/referral/marketplace,
  verified savings, or official provider balance) with evidence, rule, and
  idempotency key, plus balances, low-budget alerts, and routing advice;
  see [docs/CREDITS.md](docs/CREDITS.md). No synthetic credit, no farming,
  no bypassing provider limits.
- Contributor structure for Claude Code integration, connectors, security,
  OpenAPI, docs, and translations.
- Automated tests, including real HTTP CRUD and schema refresh against a
  temporary SQLite database.

Not implemented yet: PostgreSQL, MySQL, cloud database, authentication, or an
official Claude Code/Anthropic connector. Claude Code integration is the priority
roadmap track; API Forge does not claim an official Claude Code connector or real
Claude Code credits today. See [docs/CLAUDE_CODE.md](docs/CLAUDE_CODE.md).

## Run it yourself

Anyone can clone the repository and run the real thing. You need Python
3.10+ and Git; the core has zero third-party dependencies, so no install
step is required for this walkthrough.

[دليل البدء السريع بالعربية](docs/QUICKSTART.ar.md) · Arabic quickstart.

```bash
git clone https://github.com/DevJosueflores/api-forge.git
cd api-forge

# 1. Create a starter SQLite database (sample authors + books data only;
#    API Forge itself is the real tool, and you can point it at your own database)
PYTHONPATH=src python3 -m api_forge init --db starter.db
# Expected: Starter database created: starter.db

# 2. Scan its real structure (tables, columns, PKs, FKs)
PYTHONPATH=src python3 -m api_forge scan --db starter.db
# Expected: connector "sqlite" with tables "authors" and "books"

# 3. Generate the OpenAPI 3.1 document from the scan
PYTHONPATH=src python3 -m api_forge openapi --db starter.db --out openapi.json
# Expected: OpenAPI document written: openapi.json
#           (openapi: 3.1.0, paths /api/authors, /api/books, /health, ...)

# 4. Run the test suite (14 tests: scan, OpenAPI, real HTTP CRUD,
#    live schema refresh, CLI, credit ledger)
PYTHONPATH=src python3 -m unittest discover -s tests -v
# Expected: Ran 14 tests ... OK
```

Then serve the generated API (terminal 1):

```bash
PYTHONPATH=src python3 -m api_forge serve --db starter.db --host 127.0.0.1 --port 8000
# Expected: API Forge serving on http://127.0.0.1:8000 (Ctrl+C to stop)
```

And call it from terminal 2:

```bash
curl http://127.0.0.1:8000/health
# Expected: {"status": "ok", "connector": "sqlite"}

curl http://127.0.0.1:8000/api/authors
# Expected: [{"id": 1, "name": "Ada Lovelace", ...},
#            {"id": 2, "name": "Grace Hopper", ...}]

curl http://127.0.0.1:8000/openapi.json
# Expected: the generated OpenAPI 3.1 document
```

Create, patch, and delete write to the real database and return `201`,
`200`, and `204`. Adding a table while the server runs exposes it after the
schema-refresh interval without a restart. The full reproducible walkthrough
with expected outputs, OpenAPI paths, test/CI details, and honest limits is
in [docs/PROOF.md](docs/PROOF.md).

## Architecture

```text
source system
    |
    v
connector  --scan-->  normalized schema  --generate-->  OpenAPI 3.1
    |                         |
    |                         +---- allowlisted tables/columns
    v
real row operations  <----  HTTP CRUD server
```

A connector implements `api_forge.connectors.base.Connector`:

- `scan()` returns the normalized `DatabaseSchema`.
- Row methods perform real operations in the source.
- Identifiers must come from the scanned allowlist.
- Values must be parameterized.

New connectors register a factory in `ConnectorRegistry`, so Claude Code and
other platform integrations can meet the same core without changing the HTTP layer.
See [docs/CONNECTORS.md](docs/CONNECTORS.md) for the connector contract and
[CONTRIBUTING.md](CONTRIBUTING.md) for contribution tracks. Forks and pull
requests are welcome; merging requires maintainer review and approval.

## Repository map

| Path | What it is |
| --- | --- |
| `src/api_forge/cli.py` | CLI entry point: `init`, `scan`, `openapi`, `serve` |
| `src/api_forge/connectors/` | Connector contract (`base.py`), registry (`registry.py`), and the real SQLite connector (`sqlite.py`) |
| `src/api_forge/models.py` | Normalized schema model every connector scans into |
| `src/api_forge/openapi.py` | OpenAPI 3.1 generation from the scanned schema |
| `src/api_forge/server.py` | Real HTTP CRUD server, `/health`, `/openapi.json`, live schema refresh |
| `src/api_forge/credits.py` | Append-only, hash-chained credit ledger (real events only) |
| `src/api_forge/starter.py` | Creates a starter SQLite database with sample data (`authors` + `books`) |
| `tests/` | 14 tests: scanning, OpenAPI, real HTTP CRUD, schema refresh, CLI, credits |
| `examples/starter_database.py` | Create the starter database from Python instead of the CLI |
| `docs/PROOF.md` | Reproducible proof walkthrough with expected outputs |
| `docs/CLAUDE_CODE.md` | Priority Claude Code integration track and its honest limits |
| `docs/CONNECTORS.md` | Connector contract and lifecycle guide |
| `docs/CREDITS.md` | Credit-ledger rules: real, verifiable events only |
| `docs/CONTRIBUTOR_ISSUES.md` | Prepared contribution scopes behind the GitHub Issues |
| `docs/CLOUD.md` | Secondary generic deployment notes (Docker/Compose) |
| `docs/architecture-loop-claude-code.svg` | The black-and-white architecture loop at the top of this README |
| `.github/workflows/ci.yml` | CI: test suite on Python 3.10–3.13 for pushes and PRs |
| `.github/ISSUE_TEMPLATE/` | Bug, feature, and new-connector issue templates |
| `Dockerfile`, `compose.yaml` | Generic container path with `/health` healthcheck |
| `CONTRIBUTING.md` | Contribution tracks and pull-request rules |

**Where contributors start:** run [Run it yourself](#run-it-yourself), read
[docs/PROOF.md](docs/PROOF.md), then pick a track in
[CONTRIBUTING.md](CONTRIBUTING.md) or a GitHub Issue.

**Adding a connector:** implement the contract in
`src/api_forge/connectors/<name>.py` (start from
[docs/CONNECTORS.md](docs/CONNECTORS.md)), register its factory in
`src/api_forge/connectors/registry.py`, export it from
`src/api_forge/connectors/__init__.py`, and add tests in `tests/`.

**Adding a Claude Code integration:** start from
[docs/CLAUDE_CODE.md](docs/CLAUDE_CODE.md); build on the generated
OpenAPI/HTTP surface and official, permitted Anthropic surfaces, with a
reproducible test before support is claimed.

## Quickstart

From this directory:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .

api-forge init --db starter.db
api-forge scan --db starter.db
api-forge openapi --db starter.db --out openapi.json
api-forge serve --db starter.db --host 127.0.0.1 --port 8000
```

Then, in another terminal:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/openapi.json
curl http://127.0.0.1:8000/api/authors
curl http://127.0.0.1:8000/api/books/1

curl -X POST http://127.0.0.1:8000/api/authors \
  -H 'Content-Type: application/json' \
  -d '{"name":"Katherine Johnson","country":"United States"}'

curl -X PATCH http://127.0.0.1:8000/api/authors/3 \
  -H 'Content-Type: application/json' \
  -d '{"country":"USA"}'

curl -X DELETE http://127.0.0.1:8000/api/authors/3
```

For the generic container path:

```bash
docker compose up --build
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/openapi.json
```

Credits can be enabled with
`API_FORGE_CREDITS_LEDGER=credits.jsonl` or `--credits-ledger credits.jsonl`,
exposing `/credits`, `/credits/history`, `/credits/entries`, and
`/credits/route`. Earn entries require real-event evidence; without an
official provider adapter connected, no external credit is claimed.

Claude Code-oriented clients and other AI platforms can consume the generated
OpenAPI 3.1 document and JSON CRUD routes. No official Claude Code/Anthropic
adapter is claimed yet; see [docs/CLAUDE_CODE.md](docs/CLAUDE_CODE.md). Generic cloud
deployment remains secondary infrastructure; see [docs/CLOUD.md](docs/CLOUD.md).

Without installing, run from the repository root with:

```bash
PYTHONPATH=src python3 -m api_forge init --db starter.db
PYTHONPATH=src python3 -m api_forge serve --db starter.db
```

## API behavior

For each scanned table, API Forge exposes:

| Method | Route | Meaning |
| --- | --- | --- |
| `GET` | `/api/{table}?limit=100&offset=0` | List rows |
| `POST` | `/api/{table}` | Create a row |
| `GET` | `/api/{table}/{primary_key}` | Get one row |
| `PUT` | `/api/{table}/{primary_key}` | Replace one row |
| `PATCH` | `/api/{table}/{primary_key}` | Patch one row |
| `DELETE` | `/api/{table}/{primary_key}` | Delete one row |

Item routes require a single-column primary key. The server rescans the source
after `API_FORGE_SCHEMA_REFRESH_SECONDS` (default `1`; `0` rescans on every
API/OpenAPI request), so schema changes are reflected without restarting.
Errors use a consistent JSON shape:

```json
{"error": {"code": "bad_request", "message": "unknown column(s) for authors: nope"}}
```

## Security and limitations

- Table and column identifiers are accepted only from the scanned schema
  allowlist; values are always SQL parameters.
- Basic type, required-field, unknown-field, pagination, and primary-key
  validation is included.
- There is **no authentication or authorization** in the MVP.
- Do not expose the server directly to the public internet. Put reviewed
  authentication, TLS, rate limiting, and deployment controls in front of it.
- Composite-primary-key and keyless tables can be listed and created, but item
  routes are not generated for them in this MVP.
- BLOB values are represented as base64 strings in JSON.

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Roadmap

Claude Code integration is the priority track:

1. Reviewed Claude Code integration recipes/adapters built on official, permitted
   Anthropic surfaces, each with reproducible tests before support is claimed.
   Generic cloud deployment recipes are secondary supporting infrastructure.
2. PostgreSQL connector with information-schema scanning.
3. MySQL connector with the same normalized model.
4. Optional authentication and per-table authorization policies.
5. Relationship expansion and filtering/sorting with allowlisted fields.
6. Typed clients generated from OpenAPI, starting with TypeScript.
7. Official, permitted Claude Code/provider credit and budget adapters (reward, referral,
   marketplace, official balance) and transactional credit
   storage for multi-process deployments.

Contributor work is tracked in GitHub Issues; the prepared scope for each
track is summarized in [docs/CONTRIBUTOR_ISSUES.md](docs/CONTRIBUTOR_ISSUES.md).

## License

MIT. See [LICENSE](LICENSE).
