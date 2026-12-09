"""Real HTTP server built only on the Python standard library."""

from __future__ import annotations

import json
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from .connectors.base import Connector
from .credits import CreditLedger
from .errors import ApiForgeError, BadRequest, MethodNotAllowed, NotFound
from .openapi import generate_openapi


class ApiForgeServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(
        self,
        address: tuple[str, int],
        connector: Connector,
        *,
        schema_refresh_interval: float = 1.0,
        credit_ledger: CreditLedger | None = None,
    ):
        if schema_refresh_interval < 0:
            raise ValueError("schema_refresh_interval must not be negative")
        self.connector = connector
        self.credit_ledger = credit_ledger
        self.schema_refresh_interval = schema_refresh_interval
        self._schema_lock = threading.Lock()
        self.schema = connector.scan()
        self.openapi = generate_openapi(self.schema, include_credits=credit_ledger is not None)
        self._schema_scanned_at = time.monotonic()
        super().__init__(address, _Handler)

    def refresh_schema_if_stale(self) -> None:
        """Rescan the source when the cached schema is older than the TTL.

        A zero interval rescans on every API/OpenAPI request. The scan updates
        the connector allowlist and regenerates OpenAPI without restarting.
        """
        now = time.monotonic()
        if now - self._schema_scanned_at < self.schema_refresh_interval:
            return
        with self._schema_lock:
            now = time.monotonic()
            if now - self._schema_scanned_at < self.schema_refresh_interval:
                return
            schema = self.connector.scan()
            self.schema = schema
            self.openapi = generate_openapi(schema, include_credits=self.credit_ledger is not None)
            self._schema_scanned_at = now


def make_server(
    connector: Connector,
    host: str = "127.0.0.1",
    port: int = 8000,
    *,
    schema_refresh_interval: float = 1.0,
    credit_ledger: CreditLedger | None = None,
) -> ApiForgeServer:
    return ApiForgeServer(
        (host, port),
        connector,
        schema_refresh_interval=schema_refresh_interval,
        credit_ledger=credit_ledger,
    )


class _Handler(BaseHTTPRequestHandler):
    server: ApiForgeServer
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:
        return

    def do_GET(self) -> None:
        self._handle()

    def do_POST(self) -> None:
        self._handle()

    def do_PUT(self) -> None:
        self._handle()

    def do_PATCH(self) -> None:
        self._handle()

    def do_DELETE(self) -> None:
        self._handle()

    def _handle(self) -> None:
        try:
            status, payload = self._dispatch()
            self._send_json(status, payload)
        except ApiForgeError as exc:
            self._send_json(exc.status, {"error": {"code": exc.code, "message": str(exc)}})
        except Exception:  # pragma: no cover - defensive boundary
            self._send_json(
                500,
                {"error": {"code": "internal_error", "message": "internal server error"}},
            )

    def _dispatch(self) -> tuple[int, Any]:
        parsed = urlparse(self.path)
        parts = [unquote(part) for part in parsed.path.split("/") if part]
        connector = self.server.connector

        if parts == ["health"] and self.command == "GET":
            return 200, {"status": "ok", "connector": connector.name}
        if parts and parts[0] == "credits":
            return self._dispatch_credits(parts, parsed.query)
        self.server.refresh_schema_if_stale()
        if parts == ["openapi.json"] and self.command == "GET":
            return 200, self.server.openapi
        if len(parts) not in (2, 3) or parts[0] != "api":
            raise NotFound("route not found")

        table = parts[1]
        if len(parts) == 2:
            if self.command == "GET":
                query = parse_qs(parsed.query)
                limit = _query_int(query, "limit", 100)
                offset = _query_int(query, "offset", 0)
                return 200, connector.list_rows(table, limit=limit, offset=offset)
            if self.command == "POST":
                return 201, connector.create_row(table, self._body())
            raise MethodNotAllowed(f"{self.command} is not allowed on /api/{table}")

        key = parts[2]
        if self.command == "GET":
            row = connector.get_row(table, key)
            if row is None:
                raise NotFound("row not found")
            return 200, row
        if self.command in ("PUT", "PATCH"):
            row = connector.update_row(
                table, key, self._body(), partial=self.command == "PATCH"
            )
            if row is None:
                raise NotFound("row not found")
            return 200, row
        if self.command == "DELETE":
            if not connector.delete_row(table, key):
                raise NotFound("row not found")
            return 204, None
        raise MethodNotAllowed(f"{self.command} is not allowed on this route")

    def _dispatch_credits(self, parts: list[str], query_string: str) -> tuple[int, Any]:
        ledger = self.server.credit_ledger
        if ledger is None:
            raise NotFound("credits are not enabled; configure a credit ledger")
        query = parse_qs(query_string)
        if parts == ["credits"] and self.command == "GET":
            threshold = _query_int(query, "threshold", 0)
            return 200, {
                "unit": "internal_api_forge_credits",
                "balances": ledger.balances(),
                "alerts": ledger.alerts(threshold=threshold),
                "note": "Balances come only from evidenced earn entries; see docs/CREDITS.md.",
            }
        if parts == ["credits", "history"] and self.command == "GET":
            account = query.get("account", [None])[0]
            limit = _query_int(query, "limit", 100)
            return 200, [entry.to_dict() for entry in ledger.history(account=account, limit=limit)]
        if parts == ["credits", "entries"] and self.command == "POST":
            body = self._body()
            unknown = sorted(set(body) - {"account", "kind", "amount", "reason", "task", "origin", "evidence_id", "evidence_url", "rule", "idempotency_key"})
            if unknown:
                raise BadRequest(f"unknown credit field(s): {', '.join(unknown)}")
            entry = ledger.append(
                account=body.get("account"),
                kind=body.get("kind"),
                amount=body.get("amount"),
                reason=body.get("reason"),
                task=body.get("task"),
                origin=body.get("origin"),
                evidence_id=body.get("evidence_id"),
                evidence_url=body.get("evidence_url"),
                rule=body.get("rule"),
                idempotency_key=body.get("idempotency_key"),
            )
            return 201, entry.to_dict()
        if parts == ["credits", "route"] and self.command == "POST":
            body = self._body()
            if set(body) != {"candidates"}:
                raise BadRequest("request body must contain only candidates")
            return 200, ledger.route(body["candidates"])
        raise MethodNotAllowed(f"{self.command} is not allowed on this route")

    def _body(self) -> dict[str, Any]:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError as exc:
            raise BadRequest("invalid Content-Length") from exc
        if length > 1_048_576:
            raise BadRequest("request body must not exceed 1 MiB")
        if length <= 0:
            raise BadRequest("request body must be a JSON object")
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise BadRequest("request body must be valid JSON") from exc
        if not isinstance(payload, dict):
            raise BadRequest("request body must be a JSON object")
        return payload

    def _send_json(self, status: int, payload: Any) -> None:
        if status == HTTPStatus.NO_CONTENT:
            self.send_response(status)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _query_int(query: dict[str, list[str]], name: str, default: int) -> int:
    values = query.get(name)
    if not values:
        return default
    try:
        return int(values[0])
    except ValueError as exc:
        raise BadRequest(f"{name} must be an integer") from exc
