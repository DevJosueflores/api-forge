# Security

API Forge is an alpha MVP. Do not expose the built-in server directly to the public
internet without authentication, authorization, TLS, rate limiting, and a reviewed
deployment in front of it.

The SQLite connector only uses table and column identifiers from the scanned schema
allowlist and parameterizes values. That prevents ordinary SQL injection through API
inputs, but it does not make an unauthenticated CRUD API safe to publish.

Please report vulnerabilities privately to the project maintainer instead of opening
a public issue with exploit details.
