# Contributor issue scope

> These scopes are mirrored as live GitHub issues for contributors. Comment
> on the issue before starting large work so efforts do not collide.

## 1. PostgreSQL connector

Implement a real PostgreSQL connector following `docs/CONNECTORS.md`: scan
`information_schema`/catalogs for tables, columns, types, defaults, primary
keys, and foreign keys; serve parameterized CRUD; declare the driver as an
optional extra; add disposable-database integration tests and schema-refresh
coverage.

## 2. MySQL connector

Implement a real MySQL/MariaDB connector with the same normalized model,
allowlisted identifiers, parameterized values, optional driver dependency, and
integration tests against a disposable database.

## 3. Authentication and authorization

Design opt-in authentication (starting with a reviewed token/API-key option)
and per-table read/write policies. Default local behavior must stay explicit,
secrets must never be logged, and tests must cover allowed and denied access.

## 4. Filtering, sorting, and richer pagination

Add allowlisted filters/sorting and stable pagination semantics without letting
clients inject identifiers or operators. Document the query language in
OpenAPI and test invalid fields/operators.

## 5. Claude Code integration recipes and adapters (priority)

Build the priority Claude Code integration track from `docs/CLAUDE_CODE.md`: reviewed
recipes/adapters that let Claude Code-oriented clients consume API Forge through
official, permitted Anthropic surfaces and the generated OpenAPI/HTTP API.
Include authentication in front of the server, secret handling, and a
reproducible smoke/integration test. Generic cloud/container deployment
recipes are secondary supporting infrastructure. Do not claim an official
Claude Code/Anthropic connector, named provider support, or production readiness
without implemented, tested evidence.

## 6. TypeScript client

Generate or hand-write a small TypeScript client from the OpenAPI document,
with typed table resources, error handling, and an example against a server started from the starter
database. Keep generated code reproducible and documented.

## 7. Documentation and translations

Improve connector tutorials, deployment/security guidance, and translations.
Keep claims aligned with implemented behavior and update examples when routes
or CLI flags change.

## 8. Relationship expansion

Explore safe, opt-in expansion of foreign-key relationships with depth/result
limits, allowlisted relations, OpenAPI documentation, and tests for cycles and
missing referenced rows.

## 9. Real credits for Claude Code from official connector events (priority)

Build adapters so connectors can earn or preserve usable credit for Claude Code
only through real, official mechanisms (official Anthropic/provider
reward/referral/marketplace programs where they exist, verified savings, or
official balances via permitted APIs). No official Claude Code connector or real
Claude Code credits exist in API Forge yet. Every credited event must carry
evidence/receipt, origin, rule, and idempotency key; balances sum across
connectors, low balances alert, and routing minimizes consumption. Also:
transactional storage for multi-process writers, richer cost models, and
alert webhooks. No farming, synthetic credit presented as real Claude Code credit,
or bypassing
quotas/terms. Include tests for evidence validation, duplicate events,
tamper detection, insufficient balance, and routing. See `docs/CREDITS.md`.
