"""Extensible registry where connectors meet the API Forge core."""

from __future__ import annotations

from collections.abc import Callable

from .base import Connector
from .sqlite import SQLiteConnector

ConnectorFactory = Callable[[str], Connector]


class ConnectorRegistry:
    def __init__(self) -> None:
        self._factories: dict[str, ConnectorFactory] = {}

    def register(self, name: str, factory: ConnectorFactory) -> None:
        key = name.strip().lower()
        if not key:
            raise ValueError("connector name must not be empty")
        self._factories[key] = factory

    def create(self, name: str, target: str) -> Connector:
        key = name.strip().lower()
        try:
            factory = self._factories[key]
        except KeyError as exc:
            available = ", ".join(self.names()) or "none"
            raise ValueError(f"unknown connector {name!r}; available: {available}") from exc
        return factory(target)

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._factories))


def default_registry() -> ConnectorRegistry:
    registry = ConnectorRegistry()
    registry.register("sqlite", SQLiteConnector)
    return registry
