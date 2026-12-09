# Connector guide

Connectors are where API Forge meets a real source system. A connector scans
real structure into the normalized schema model and performs real row
operations against that source. API Forge does not accept simulated connectors
that pretend to support a database or platform.

## Contract

Implement `api_forge.connectors.base.Connector` in
`src/api_forge/connectors/<name>.py`:

| Method | Responsibility |
| --- | --- |
| `scan()` | Return a current `DatabaseSchema` with tables, columns, types, nullability, defaults, primary keys, and foreign keys where the source exposes them. |
| `list_rows(table, limit, offset)` | Return real rows from an allowlisted table with bounded pagination. |
| `get_row(table, key)` | Return one row by single-column primary key, or `None`. |
| `create_row(table, values)` | Validate, insert, and return the created row. |
| `update_row(table, key, values, partial)` | Replace (`PUT`) or patch (`PATCH`) one row; return `None` if absent. |
| `delete_row(table, key)` | Delete one row and report whether a row was removed. |

Set a stable lowercase `name`, for example `name = "postgresql"`.

## Lifecycle

1. **Register** a factory in `ConnectorRegistry` (see
   `src/api_forge/connectors/registry.py`). The factory receives one target
   string today, such as a SQLite path. If a connector needs richer
   configuration, propose the smallest backward-compatible extension first.
2. **Construct** without surprising side effects. Do not create schemas, mutate
   data, or print secrets in `__init__`.
3. **Scan** the live source. `scan()` must be safe to call repeatedly: the HTTP
   server rescans after its schema-cache TTL (1 second by default; `0` means
   every API/OpenAPI request) so new tables and columns appear without a
   restart.
4. **Operate** only through the latest scanned allowlist. Refresh or fail
   clearly if structure changed underneath an operation.
5. **Close** any long-lived resources your connector owns. Prefer short-lived
   connections per operation, as the SQLite connector does, unless pooling is
   required and documented.

## Minimal example

This skeleton shows the shape only; a real contribution must replace every
`NotImplementedError` with tested operations against the real source.

```python
from typing import Any

from ..models import DatabaseSchema
from .base import Connector


class ExampleConnector(Connector):
    name = "example"

    def __init__(self, target: str):
        self.target = target
        self._schema: DatabaseSchema | None = None

    def scan(self) -> DatabaseSchema:
        # Query the source catalog, normalize it, cache it as the allowlist,
        # and return it. Never invent tables or columns.
        raise NotImplementedError

    def list_rows(self, table: str, *, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        raise NotImplementedError

    def get_row(self, table: str, key: Any) -> dict[str, Any] | None:
        raise NotImplementedError

    def create_row(self, table: str, values: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    def update_row(self, table: str, key: Any, values: dict[str, Any], *, partial: bool) -> dict[str, Any] | None:
        raise NotImplementedError

    def delete_row(self, table: str, key: Any) -> bool:
        raise NotImplementedError
```

Register it explicitly:

```python
registry.register("example", ExampleConnector)
```

## Quality, security, and test checklist

- [ ] Scans real structure; no hardcoded starter schema and no mock behavior.
- [ ] Table/column identifiers come only from the scanned allowlist and are
      quoted using the source dialect's rules.
- [ ] Every user value is a bound parameter; no string-built values in SQL.
- [ ] Unknown tables/columns, wrong types, missing required fields, invalid
      pagination, and primary-key changes fail with API Forge errors.
- [ ] Credentials come from environment/configuration outside the repository;
      never log connection strings or secrets.
- [ ] Optional drivers are declared as optional extras; the core stays
      dependency-free unless maintainers approve otherwise.
- [ ] Tests cover scan, OpenAPI generation, CRUD, validation failures, and
      schema refresh after a table/column is added.
- [ ] Tests use a real local fixture or a documented disposable service; any
      skipped integration test explains how to run it.
- [ ] README/CHANGELOG describe only support that is implemented and tested.
- [ ] `PYTHONPATH=src python3 -m unittest discover -s tests -v` passes.
