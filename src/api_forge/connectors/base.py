"""Connector contract.

A connector is the meeting point between API Forge and a real source system.
It scans the source structure into the normalized schema model and performs
real row operations against that source. Implementations must validate every
identifier against the scanned allowlist and parameterize every value.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from ..models import DatabaseSchema


class Connector(ABC):
    name: str

    @abstractmethod
    def scan(self) -> DatabaseSchema:
        """Return the current real structure of the connected source."""

    @abstractmethod
    def list_rows(self, table: str, *, limit: int = 100, offset: int = 0) -> list[dict[str, Any]]:
        """Return rows from an allowlisted table."""

    @abstractmethod
    def get_row(self, table: str, key: Any) -> dict[str, Any] | None:
        """Return one row by its single-column primary key, if present."""

    @abstractmethod
    def create_row(self, table: str, values: dict[str, Any]) -> dict[str, Any]:
        """Insert and return the created row."""

    @abstractmethod
    def update_row(
        self, table: str, key: Any, values: dict[str, Any], *, partial: bool
    ) -> dict[str, Any] | None:
        """Replace (PUT) or patch (PATCH) one row and return it."""

    @abstractmethod
    def delete_row(self, table: str, key: Any) -> bool:
        """Delete one row; return True when a row was removed."""
