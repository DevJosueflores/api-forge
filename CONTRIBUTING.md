# Contributing to API Forge

Thanks for helping build API Forge. Contributions are welcome through forks and
pull requests. Anyone may open a pull request; merging happens only after
maintainer review and approval.

## Development

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Keep the core dependency-free unless a change clearly justifies an optional
extra. Do not claim support for a database, Claude Code, cloud, or platform until real code
and tests exist.

## Contribution tracks

### New connectors

Start with [docs/CONNECTORS.md](docs/CONNECTORS.md). A connector must scan real
structure, validate identifiers against the scanned allowlist, parameterize
every value, and include tests. PostgreSQL and MySQL are prepared starting
points in [docs/CONTRIBUTOR_ISSUES.md](docs/CONTRIBUTOR_ISSUES.md).

### Claude Code integration (priority)

Claude Code integration is the priority track. Start from
[docs/CLAUDE_CODE.md](docs/CLAUDE_CODE.md): Claude Code adapters, tool/client packages, and
integration recipes should build on official, permitted Anthropic surfaces and
the real OpenAPI/HTTP surface, include a
reproducible smoke/integration test, and document authentication, TLS, secrets,
health checks, and limits honestly. Do not expose the unauthenticated MVP
directly to the public internet, and do not claim an official
Claude Code/Anthropic or other provider integration until it is implemented and
tested. Generic cloud deployment is secondary infrastructure; see
[docs/CLOUD.md](docs/CLOUD.md).

### Credits and routing

Improve the append-only credit ledger, Claude Code-focused cost models, alerts,
and routing advice in [docs/CREDITS.md](docs/CREDITS.md). Credits may only be recorded
from real verifiable events through official, permitted provider mechanisms
(reward, referral, marketplace, verified savings, official balance), each
with evidence, rule, and idempotency. No farming, synthetic credit, or
bypassing quotas or terms.

### OpenAPI and API behavior

Improve generated schemas, filtering/sorting, pagination, relationship
expansion, and error semantics. Every route or field exposed to clients must be
allowlisted and covered by tests.

### Security

Authentication, authorization, rate-limit guidance, dependency hygiene, and
injection/validation hardening are especially welcome. Report vulnerabilities
according to [SECURITY.md](SECURITY.md), not in a public issue.

### Documentation and translations

Tutorials, examples, diagrams, and translations should match implemented
behavior. Starter scopes live in
[docs/CONTRIBUTOR_ISSUES.md](docs/CONTRIBUTOR_ISSUES.md) and in GitHub Issues.

## Pull requests

- Keep each pull request focused and explain the user-visible behavior.
- Add or update tests for behavior changes, including schema-refresh behavior
  when connector/server structure handling changes.
- Update README/CHANGELOG when commands, routes, support, or limitations change.
- Run the full test suite before requesting review.
- A maintainer may request changes; merge requires maintainer approval.
