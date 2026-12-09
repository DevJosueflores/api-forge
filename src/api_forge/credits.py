"""Internal credit ledger and routing budget.

API Forge records credits only from real, verifiable events: an official
provider reward/referral/marketplace mechanism, an official balance returned
by a permitted provider API, or proven savings from a completed task. Every
earn entry requires evidence, origin, rule, and an idempotency key. Without a
connected official provider adapter, API Forge does not claim external credit
was earned. It never farms credits, fabricates balances, or bypasses limits.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import threading
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .errors import BadRequest, Conflict

_ACCOUNT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$")
_KINDS = {"earn", "spend"}
_ORIGINS = {
    "official_reward",
    "referral",
    "marketplace",
    "verified_savings",
    "official_balance",
}
_GENESIS = "0" * 64


@dataclass(frozen=True)
class CreditEntry:
    sequence: int
    timestamp: str
    account: str
    kind: str
    amount: int
    reason: str
    task: str | None
    origin: str | None
    evidence_id: str | None
    evidence_url: str | None
    rule: str | None
    idempotency_key: str | None
    balance_after: int
    previous_hash: str
    entry_hash: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _entry_hash(payload: dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_account(account: Any) -> str:
    if not isinstance(account, str) or not _ACCOUNT.fullmatch(account):
        raise BadRequest("account must be a simple identifier (letters, digits, . _ : / -)")
    return account


def validate_amount(amount: Any) -> int:
    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
        raise BadRequest("amount must be a positive integer number of internal credits")
    return amount


class CreditLedger:
    """Append-only JSON Lines ledger with a SHA-256 hash chain.

    A single process may append concurrently through this object. Running
    multiple writer processes against one file is not supported; use one
    API Forge process or a future transactional store for that deployment.
    """

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self._lock = threading.Lock()
        self._entries: list[CreditEntry] = []
        self._balances: dict[str, int] = {}
        if self.path.exists():
            self._load()

    def _load(self) -> None:
        for line_number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
                entry = CreditEntry(**raw)
            except (json.JSONDecodeError, TypeError) as exc:
                raise ValueError(f"invalid credit ledger at line {line_number}") from exc
            self._check_entry(entry, line_number)
            self._entries.append(entry)
            self._balances[entry.account] = entry.balance_after

    def _check_entry(self, entry: CreditEntry, line_number: int | None = None) -> None:
        where = f" at line {line_number}" if line_number else ""
        expected_sequence = len(self._entries) + 1
        expected_previous = self._entries[-1].entry_hash if self._entries else _GENESIS
        if entry.sequence != expected_sequence or entry.previous_hash != expected_previous:
            raise ValueError(f"credit ledger chain is broken{where}")
        validate_account(entry.account)
        validate_amount(entry.amount)
        if entry.kind not in _KINDS:
            raise ValueError(f"invalid credit entry kind{where}")
        if entry.kind == "earn":
            if entry.origin not in _ORIGINS or not entry.evidence_id or not entry.rule or not entry.idempotency_key:
                raise ValueError(f"earn entry lacks verifiable evidence{where}")
            if any(e.idempotency_key == entry.idempotency_key for e in self._entries):
                raise ValueError(f"duplicate credit idempotency key{where}")
        balance = self._balances.get(entry.account, 0)
        expected_balance = balance + entry.amount if entry.kind == "earn" else balance - entry.amount
        if expected_balance < 0 or entry.balance_after != expected_balance:
            raise ValueError(f"credit ledger balance mismatch{where}")
        payload = entry.to_dict()
        recorded_hash = payload.pop("entry_hash")
        if _entry_hash(payload) != recorded_hash:
            raise ValueError(f"credit ledger hash mismatch{where}")

    def append(
        self,
        *,
        account: str,
        kind: str,
        amount: int,
        reason: str,
        task: str | None = None,
        origin: str | None = None,
        evidence_id: str | None = None,
        evidence_url: str | None = None,
        rule: str | None = None,
        idempotency_key: str | None = None,
    ) -> CreditEntry:
        account = validate_account(account)
        amount = validate_amount(amount)
        if kind not in _KINDS:
            raise BadRequest("kind must be 'earn' or 'spend'")
        if not isinstance(reason, str) or not reason.strip() or len(reason) > 500:
            raise BadRequest("reason must be a non-empty string up to 500 characters")
        if task is not None and (not isinstance(task, str) or len(task) > 200):
            raise BadRequest("task must be a string up to 200 characters")
        if kind == "earn":
            if origin not in _ORIGINS:
                raise BadRequest(
                    "earn origin must be one of: " + ", ".join(sorted(_ORIGINS))
                )
            for field, value in (
                ("evidence_id", evidence_id),
                ("rule", rule),
                ("idempotency_key", idempotency_key),
            ):
                if not isinstance(value, str) or not value.strip() or len(value) > 500:
                    raise BadRequest(f"earn requires a non-empty {field} (real verifiable event)")
            if evidence_url is not None and (
                not isinstance(evidence_url, str)
                or not evidence_url.startswith("https://")
                or len(evidence_url) > 1000
            ):
                raise BadRequest("evidence_url must be an https URL")
        elif any(v is not None for v in (origin, evidence_id, evidence_url, rule, idempotency_key)):
            raise BadRequest("evidence fields are only accepted on earn entries")
        with self._lock:
            if kind == "earn" and any(
                e.idempotency_key == idempotency_key for e in self._entries
            ):
                raise Conflict(f"duplicate idempotency_key: {idempotency_key}")
            balance = self._balances.get(account, 0)
            balance_after = balance + amount if kind == "earn" else balance - amount
            if balance_after < 0:
                raise Conflict(
                    f"insufficient internal credits for {account}: balance {balance}, cost {amount}"
                )
            payload: dict[str, Any] = {
                "sequence": len(self._entries) + 1,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "account": account,
                "kind": kind,
                "amount": amount,
                "reason": reason.strip(),
                "task": task,
                "origin": origin,
                "evidence_id": evidence_id.strip() if evidence_id else None,
                "evidence_url": evidence_url,
                "rule": rule.strip() if rule else None,
                "idempotency_key": idempotency_key.strip() if idempotency_key else None,
                "balance_after": balance_after,
                "previous_hash": self._entries[-1].entry_hash if self._entries else _GENESIS,
            }
            entry = CreditEntry(**payload, entry_hash=_entry_hash(payload))
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry.to_dict(), ensure_ascii=False) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            self._entries.append(entry)
            self._balances[account] = balance_after
            return entry

    def earn(
        self, account: str, amount: int, reason: str, task: str | None = None, **evidence: Any
    ) -> CreditEntry:
        return self.append(
            account=account, kind="earn", amount=amount, reason=reason, task=task, **evidence
        )

    def spend(self, account: str, amount: int, reason: str, task: str | None = None) -> CreditEntry:
        return self.append(account=account, kind="spend", amount=amount, reason=reason, task=task)

    def balance(self, account: str) -> int:
        return self._balances.get(validate_account(account), 0)

    def balances(self) -> dict[str, int]:
        return dict(sorted(self._balances.items()))

    def history(self, *, account: str | None = None, limit: int = 100) -> list[CreditEntry]:
        if not 1 <= limit <= 1000:
            raise BadRequest("limit must be between 1 and 1000")
        entries: Iterable[CreditEntry] = reversed(self._entries)
        if account is not None:
            account = validate_account(account)
            entries = (entry for entry in entries if entry.account == account)
        return list(entries)[:limit][::-1]

    def verify(self) -> dict[str, Any]:
        """Reload from disk and verify sequence, balances, and hash chain."""
        fresh = CreditLedger(self.path) if self.path.exists() else None
        count = len(fresh._entries) if fresh else 0
        return {"valid": True, "entries": count, "balances": fresh.balances() if fresh else {}}

    def alerts(self, *, threshold: int = 0) -> list[dict[str, Any]]:
        if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 0:
            raise BadRequest("threshold must be a non-negative integer")
        return [
            {"account": account, "balance": balance, "threshold": threshold, "level": "low"}
            for account, balance in self.balances().items()
            if balance <= threshold
        ]

    def route(self, candidates: list[dict[str, Any]]) -> dict[str, Any]:
        """Pick the cheapest candidate with enough internal budget.

        Candidates describe locally estimated task costs. This only advises
        routing inside API Forge; it does not call providers or move credits.
        """
        if not isinstance(candidates, list) or not candidates:
            raise BadRequest("candidates must be a non-empty list")
        evaluated: list[dict[str, Any]] = []
        seen: set[str] = set()
        for candidate in candidates:
            if not isinstance(candidate, dict):
                raise BadRequest("each candidate must be an object")
            account = validate_account(candidate.get("account"))
            if account in seen:
                raise BadRequest(f"duplicate candidate account: {account}")
            seen.add(account)
            cost = validate_amount(candidate.get("cost"))
            threshold = candidate.get("threshold", 0)
            if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 0:
                raise BadRequest("threshold must be a non-negative integer")
            balance = self.balance(account)
            evaluated.append(
                {
                    "account": account,
                    "cost": cost,
                    "balance": balance,
                    "threshold": threshold,
                    "affordable": balance >= cost,
                    "low": balance <= threshold,
                }
            )
        affordable = [item for item in evaluated if item["affordable"]]
        selected = min(affordable, key=lambda item: (item["cost"], item["account"]), default=None)
        return {
            "selected": selected["account"] if selected else None,
            "candidates": evaluated,
            "alerts": [item for item in evaluated if item["low"] or not item["affordable"]],
            "note": "Routing advice only; no provider credits were moved or created by this call.",
        }
