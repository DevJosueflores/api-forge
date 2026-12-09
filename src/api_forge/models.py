"""Normalized schema model shared by every connector."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class Column:
    name: str
    declared_type: str
    nullable: bool
    primary_key: bool = False
    default: str | None = None
    autoincrement: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ForeignKey:
    column: str
    referenced_table: str
    referenced_column: str
    on_update: str = "NO ACTION"
    on_delete: str = "NO ACTION"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Table:
    name: str
    columns: tuple[Column, ...]
    foreign_keys: tuple[ForeignKey, ...] = field(default_factory=tuple)

    @property
    def column_names(self) -> tuple[str, ...]:
        return tuple(column.name for column in self.columns)

    @property
    def primary_key_columns(self) -> tuple[Column, ...]:
        return tuple(column for column in self.columns if column.primary_key)

    def column(self, name: str) -> Column | None:
        return next((column for column in self.columns if column.name == name), None)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "columns": [column.to_dict() for column in self.columns],
            "foreign_keys": [fk.to_dict() for fk in self.foreign_keys],
        }


@dataclass(frozen=True)
class DatabaseSchema:
    connector: str
    tables: tuple[Table, ...]

    def table(self, name: str) -> Table | None:
        return next((table for table in self.tables if table.name == name), None)

    def to_dict(self) -> dict[str, Any]:
        return {
            "connector": self.connector,
            "tables": [table.to_dict() for table in self.tables],
        }
