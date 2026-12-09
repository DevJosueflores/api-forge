"""Generate an OpenAPI 3.1 document from a normalized schema."""

from __future__ import annotations

from typing import Any

from .models import Column, DatabaseSchema, Table


def _json_type(column: Column) -> dict[str, Any]:
    declared = column.declared_type.upper()
    if "BOOL" in declared:
        schema: dict[str, Any] = {"type": "boolean"}
    elif "INT" in declared:
        schema = {"type": "integer"}
    elif any(token in declared for token in ("REAL", "FLOA", "DOUB", "NUMERIC", "DECIMAL")):
        schema = {"type": "number"}
    else:
        schema = {"type": "string"}
    if column.nullable:
        schema = {"anyOf": [schema, {"type": "null"}]}
    return schema


def _table_schema(table: Table, *, for_create: bool = False) -> dict[str, Any]:
    properties = {column.name: _json_type(column) for column in table.columns}
    required = [
        column.name
        for column in table.columns
        if not column.nullable
        and column.default is None
        and not column.autoincrement
        and not (for_create and column.primary_key and "INT" in column.declared_type.upper())
    ]
    schema: dict[str, Any] = {
        "type": "object",
        "properties": properties,
        "additionalProperties": False,
    }
    if required:
        schema["required"] = required
    return schema


def _response(description: str, schema: dict[str, Any] | None = None) -> dict[str, Any]:
    response: dict[str, Any] = {"description": description}
    if schema is not None:
        response["content"] = {"application/json": {"schema": schema}}
    return response


def generate_openapi(schema: DatabaseSchema, *, title: str = "API Forge", include_credits: bool = False) -> dict[str, Any]:
    paths: dict[str, Any] = {
        "/health": {
            "get": {
                "summary": "Health check",
                "responses": {"200": _response("Service is healthy", {"type": "object"})},
            }
        }
    }
    if include_credits:
        paths["/credits"] = {"get": {"summary": "Internal credit balances and low-budget alerts", "responses": {"200": _response("Balances", {"type": "object"})}}}
        paths["/credits/history"] = {"get": {"summary": "Append-only internal credit history", "responses": {"200": _response("Entries", {"type": "array", "items": {"type": "object"}})}}}
        paths["/credits/entries"] = {"post": {"summary": "Append a spend or an evidenced earn credit entry", "requestBody": {"required": True, "content": {"application/json": {"schema": {"type": "object", "properties": {"account": {"type": "string"}, "kind": {"enum": ["earn", "spend"]}, "amount": {"type": "integer", "minimum": 1}, "reason": {"type": "string"}, "task": {"type": ["string", "null"]}, "origin": {"enum": ["official_reward", "referral", "marketplace", "verified_savings", "official_balance"]}, "evidence_id": {"type": "string"}, "evidence_url": {"type": "string", "format": "uri"}, "rule": {"type": "string"}, "idempotency_key": {"type": "string"}}, "required": ["account", "kind", "amount", "reason"], "additionalProperties": False}}}}, "responses": {"201": _response("Recorded entry", {"type": "object"}), "400": _response("Bad request"), "409": _response("Insufficient internal credits")}}}
        paths["/credits/route"] = {"post": {"summary": "Advise routing to the cheapest affordable internal budget", "requestBody": {"required": True, "content": {"application/json": {"schema": {"type": "object", "properties": {"candidates": {"type": "array", "items": {"type": "object"}}}, "required": ["candidates"], "additionalProperties": False}}}}, "responses": {"200": _response("Routing advice", {"type": "object"})}}}
    components: dict[str, Any] = {}
    error_schema = {
        "type": "object",
        "properties": {
            "error": {
                "type": "object",
                "properties": {
                    "code": {"type": "string"},
                    "message": {"type": "string"},
                },
                "required": ["code", "message"],
            }
        },
        "required": ["error"],
    }
    components["Error"] = error_schema

    for table in schema.tables:
        component_name = "".join(part.capitalize() for part in table.name.split("_")) or "Row"
        components[component_name] = _table_schema(table)
        components[f"{component_name}Create"] = _table_schema(table, for_create=True)
        item_ref = {"$ref": f"#/components/schemas/{component_name}"}
        create_ref = {"$ref": f"#/components/schemas/{component_name}Create"}
        error_ref = {"$ref": "#/components/schemas/Error"}
        paths[f"/api/{table.name}"] = {
            "get": {
                "summary": f"List {table.name}",
                "parameters": [
                    {"name": "limit", "in": "query", "schema": {"type": "integer", "default": 100}},
                    {"name": "offset", "in": "query", "schema": {"type": "integer", "default": 0}},
                ],
                "responses": {
                    "200": _response("Rows", {"type": "array", "items": item_ref}),
                    "400": _response("Bad request", error_ref),
                },
            },
            "post": {
                "summary": f"Create {table.name} row",
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": create_ref}},
                },
                "responses": {
                    "201": _response("Created row", item_ref),
                    "400": _response("Bad request", error_ref),
                    "409": _response("Conflict", error_ref),
                },
            },
        }
        keys = table.primary_key_columns
        if len(keys) == 1:
            pk = keys[0]
            parameter = {
                "name": pk.name,
                "in": "path",
                "required": True,
                "schema": _json_type(pk),
            }
            paths[f"/api/{table.name}/{{{pk.name}}}"] = {
                "get": {
                    "summary": f"Get one {table.name} row",
                    "parameters": [parameter],
                    "responses": {
                        "200": _response("Row", item_ref),
                        "404": _response("Not found", error_ref),
                    },
                },
                "put": {
                    "summary": f"Replace one {table.name} row",
                    "parameters": [parameter],
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": create_ref}},
                    },
                    "responses": {
                        "200": _response("Updated row", item_ref),
                        "400": _response("Bad request", error_ref),
                        "404": _response("Not found", error_ref),
                    },
                },
                "patch": {
                    "summary": f"Patch one {table.name} row",
                    "parameters": [parameter],
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        column.name: _json_type(column)
                                        for column in table.columns
                                    },
                                    "additionalProperties": False,
                                }
                            }
                        },
                    },
                    "responses": {
                        "200": _response("Updated row", item_ref),
                        "400": _response("Bad request", error_ref),
                        "404": _response("Not found", error_ref),
                    },
                },
                "delete": {
                    "summary": f"Delete one {table.name} row",
                    "parameters": [parameter],
                    "responses": {
                        "204": _response("Deleted"),
                        "404": _response("Not found", error_ref),
                    },
                },
            }

    return {
        "openapi": "3.1.0",
        "info": {
            "title": title,
            "version": "0.1.0",
            "description": f"Generated by API Forge from the {schema.connector} connector scan.",
        },
        "paths": paths,
        "components": {"schemas": components},
    }
