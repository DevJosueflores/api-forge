# Practical proof: API Forge really works

API Forge is a real, working tool, not a demo or mockup. This is a reproducible local proof. It uses the real SQLite
connector, a real database file, generated OpenAPI 3.1, and real HTTP CRUD.
Claude Code is the priority integration/support target; this proof shows the
tested OpenAPI/HTTP surface available today. It does **not** claim an official
Claude Code/Anthropic connector or real Claude Code credits yet.

## 1. Create starter data and scan the real database

The starter database contains only sample data for trying the tool; API Forge
itself is the real product and can scan and serve your own database instead.

From the repository root, without installing:

```bash
PYTHONPATH=src python3 -m api_forge init --db starter.db
PYTHONPATH=src python3 -m api_forge scan --db starter.db
PYTHONPATH=src python3 -m api_forge openapi --db starter.db --out openapi.json
```

Verified output includes:

```text
Starter database created: starter.db
OpenAPI document written: openapi.json
```

The scan identifies connector `sqlite` and tables `authors` and `books`,
including columns, primary keys, and the `books.author_id` foreign key.
The generated document reports `openapi: 3.1.0` with paths:

```text
/api/authors
/api/authors/{id}
/api/books
/api/books/{id}
/health
```

## 2. Serve and call the generated API

Terminal 1:

```bash
PYTHONPATH=src python3 -m api_forge serve --db starter.db --host 127.0.0.1 --port 8000
```

Expected startup line:

```text
API Forge serving on http://127.0.0.1:8000 (Ctrl+C to stop)
```

Terminal 2:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/api/authors
curl -X POST http://127.0.0.1:8000/api/authors \
  -H 'Content-Type: application/json' \
  -d '{"name":"Katherine Johnson","country":"United States"}'
curl -X PATCH http://127.0.0.1:8000/api/authors/3 \
  -H 'Content-Type: application/json' \
  -d '{"country":"USA"}'
curl http://127.0.0.1:8000/openapi.json
curl -i -X DELETE http://127.0.0.1:8000/api/authors/3
```

Verified responses:

```json
{"status": "ok", "connector": "sqlite"}
[{"id": 1, "name": "Ada Lovelace", "country": "United Kingdom"}, {"id": 2, "name": "Grace Hopper", "country": "United States"}]
{"id": 3, "name": "Katherine Johnson", "country": "United States"}
{"id": 3, "name": "Katherine Johnson", "country": "USA"}
```

Create returns HTTP `201`, patch returns HTTP `200`, and delete returns HTTP
`204` with no body. These operations write to the SQLite database; restarting
the server does not reset them unless you recreate the starter database.

## 3. Live schema refresh proof

While the server is running, add a table to the same database:

```bash
python3 -c "import sqlite3; sqlite3.connect('starter.db').execute('CREATE TABLE notes (id INTEGER PRIMARY KEY, body TEXT NOT NULL)').connection.commit()"
curl http://127.0.0.1:8000/api/notes
```

After the default one-second schema-refresh interval, the verified response is:

```json
[]
```

The new table is also added to `/openapi.json` without restarting API Forge.

## 4. Tests and CI

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

The current suite contains 14 tests covering schema scanning, OpenAPI,
real HTTP CRUD, live schema refresh, CLI behavior, and the evidenced credit
ledger. GitHub Actions runs the suite on Python 3.10, 3.11, 3.12, and 3.13
for pushes and pull requests.

## Honest limits and roadmap

Implemented today: SQLite, OpenAPI 3.1, real CRUD, live schema refresh, CLI,
generic Docker/Compose deployment, and an evidenced credit ledger.

Not implemented yet: PostgreSQL, MySQL, authentication/authorization, an
official Claude Code/Anthropic connector, or real Claude Code credits.
Claude Code integration and official, permitted credit adapters are the
priority contributor tracks; see [CLAUDE_CODE.md](CLAUDE_CODE.md) and
[CREDITS.md](CREDITS.md). Do not expose the MVP directly to the public
internet without reviewed authentication, TLS, rate limiting, and deployment
controls.
