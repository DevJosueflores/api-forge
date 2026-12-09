"""API Forge: scan real structure through connectors and forge a real API."""

from .models import Column, DatabaseSchema, ForeignKey, Table

__version__ = "0.1.0"

__all__ = ["Column", "DatabaseSchema", "ForeignKey", "Table", "__version__"]
