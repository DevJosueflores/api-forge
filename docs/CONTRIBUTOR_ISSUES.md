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

## 5. Cloud deployment recipes and adapters (priority)

Add reviewed deployment examples/adapters for one cloud/container/AI platform
at a time, building on `docs/CLOUD.md`, Docker/Compose, environment variables,
`/health`, and OpenAPI consumption. Include TLS, authentication in front of the
server, secret handling, and a reproducible smoke/integration test. Do not
claim named provider support or production readiness without that evidence.

## 6. TypeScript client

Generate or hand-write a small TypeScript client from the OpenAPI document,
with typed table resources, error handling, and an example against the demo
server. Keep generated code reproducible and documented.

## 7. Documentation and translations

Improve connector tutorials, deployment/security guidance, and translations.
Keep claims aligned with implemented behavior and update examples when routes
or CLI flags change.

## 8. Relationship expansion

Explore safe, opt-in expansion of foreign-key relationships with depth/result
limits, allowlisted relations, OpenAPI documentation, and tests for cycles and
missing referenced rows.

## 9. Real credits from official connector events

Build adapters so connectors earn usable credit only through real, official
mechanisms (provider reward/referral/marketplace programs, verified savings,
or official balances via permitted APIs). Every credited event must carry
evidence/receipt, origin, rule, and idempotency key; balances sum across
connectors, low balances alert, and routing minimizes consumption. Also:
transactional storage for multi-process writers, richer cost models, and
alert webhooks. No farming, synthetic credit presented as real, or bypassing
quotas/terms. Include tests for evidence validation, duplicate events,
tamper detection, insufficient balance, and routing. See `docs/CREDITS.md`.
