# Claude Code integration (priority)

API Forge is a real, working tool — not a demo — built primarily for Claude Code workflows. The priority contribution
track is a reviewed Claude Code integration that lets Claude Code-oriented clients use
the real APIs API Forge generates from connected source structure.

## Available today

- A real SQLite connector scans tables, columns, types, primary keys, and
  foreign keys.
- API Forge generates an OpenAPI 3.1 document and serves real JSON CRUD routes.
- Live schema refresh updates the API and OpenAPI document without restarting.
- The evidenced credit ledger can record balances, alerts, and routing advice
  for minimizing consumption.

See [PROOF.md](PROOF.md) for a reproducible starter walkthrough (sample data only) with commands and verified outputs.

These are generic, tested integration surfaces. They are **not** an official
Claude Code/Anthropic connector, and API Forge does not claim Anthropic endorsement.

## Priority work for contributors

1. Build Claude Code integration recipes/adapters only on official, permitted
   Anthropic surfaces, with reproducible smoke/integration tests.
2. Document authentication, secret handling, TLS or an equivalent protected
   transport, rate limits, and failure behavior before claiming support.
3. Keep generated OpenAPI and route allowlists explicit so Claude Code clients call
   only reviewed operations.
4. Add Claude Code-focused cost models and routing that prefer local or alternative
   connectors when they can complete a task with verified savings.

Generic cloud/container deployment is secondary supporting infrastructure;
see [CLOUD.md](CLOUD.md).

## Claude Code credits: truthful boundary

No real Claude Code credits exist in API Forge yet. Credits may be recorded only
from real, verifiable events through official, permitted Anthropic/provider
mechanisms where they exist, verified savings with receipts, or official
balances returned by permitted APIs. Every `earn` entry requires evidence,
origin, rule, and an idempotency key. There is no simulation, farming,
synthetic credit presented as real, quota bypass, or terms bypass. See
[CREDITS.md](CREDITS.md).
