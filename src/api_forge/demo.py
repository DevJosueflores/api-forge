"""Backward-compatible alias for the starter database helper."""

from .starter import create_starter_database

create_starter_database = create_starter_database

__all__ = ["create_starter_database", "create_starter_database"]
