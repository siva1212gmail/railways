"""Regenerate postman_collection.json from the app's live OpenAPI schema.

Run after ANY endpoint change:  python scripts/generate_postman.py
NEVER hand-edit postman_collection.json (RULES.md §11).
"""

import json
import sys
from pathlib import Path
from typing import Any

# Make the project root importable when running as a standalone script
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from fastapi.testclient import TestClient  # noqa: E402

from app.common.logger import get_logger  # noqa: E402
from app.main import app  # noqa: E402

logger = get_logger("generate_postman")

OUTPUT_FILE = ROOT_DIR / "postman_collection.json"
OPENAPI_PATH = "/openapi.json"
POSTMAN_SCHEMA = "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"
HTTP_METHODS = {"get", "post", "put", "patch", "delete"}


def _sample_from_schema(schema: dict[str, Any], components: dict[str, Any]) -> dict[str, Any]:
    """Build a naive sample request body from an OpenAPI schema ($ref one level deep)."""
    if "$ref" in schema:
        ref_name = schema["$ref"].split("/")[-1]
        schema = components.get("schemas", {}).get(ref_name, {})

    sample: dict[str, Any] = {}
    for name, prop in schema.get("properties", {}).items():
        if "default" in prop:
            sample[name] = prop["default"]
        elif "example" in prop:
            sample[name] = prop["example"]
        elif prop.get("type") == "integer":
            sample[name] = 0
        elif prop.get("type") == "number":
            sample[name] = 0.0
        elif prop.get("type") == "boolean":
            sample[name] = False
        else:
            sample[name] = "string"
    return sample


def _request_item(path: str, method: str, operation: dict[str, Any], components: dict[str, Any]) -> dict[str, Any]:
    """Convert one OpenAPI operation into a Postman v2.1 request item."""
    name = operation.get("summary") or operation.get("operationId") or f"{method.upper()} {path}"

    request: dict[str, Any] = {
        "method": method.upper(),
        "header": [],
        "url": {
            "raw": "{{BASE_URL}}" + path,
            "host": ["{{BASE_URL}}"],
            "path": [segment for segment in path.strip("/").split("/")],
        },
        "description": operation.get("description", ""),
    }

    query_params = [p for p in operation.get("parameters", []) if p.get("in") == "query"]
    if query_params:
        request["url"]["query"] = [
            {
                "key": param["name"],
                "value": str(param.get("schema", {}).get("default", "")),
                "description": param.get("description", ""),
            }
            for param in query_params
        ]

    body_schema = (
        operation.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema")
    )
    if body_schema:
        sample = _sample_from_schema(body_schema, components)
        request["body"] = {
            "mode": "raw",
            "raw": json.dumps(sample, indent=2),
            "options": {"raw": {"language": "json"}},
        }

    if operation.get("security"):
        request["header"].append({"key": "Authorization", "value": "Bearer {{ACCESS_TOKEN}}"})

    return {"name": name, "request": request}


def build_collection(openapi: dict[str, Any]) -> dict[str, Any]:
    """Group all operations into Postman folders keyed by their first OpenAPI tag."""
    components = openapi.get("components", {})
    folders: dict[str, dict[str, Any]] = {}

    for path, methods in openapi.get("paths", {}).items():
        for method, operation in methods.items():
            if method.lower() not in HTTP_METHODS:
                continue
            tag = (operation.get("tags") or ["Default"])[0]
            folder = folders.setdefault(tag, {"name": tag, "item": []})
            folder["item"].append(_request_item(path, method, operation, components))

    return {
        "info": {
            "_postman_id": "00000000-0000-4000-8000-000000000001",
            "name": openapi.get("info", {}).get("title", "API"),
            "description": (
                "AUTO-GENERATED from the live OpenAPI schema by scripts/generate_postman.py. "
                "DO NOT hand-edit."
            ),
            "schema": POSTMAN_SCHEMA,
        },
        "item": list(folders.values()),
        "variable": [
            {"key": "BASE_URL", "value": "http://localhost:8000"},
            {"key": "ACCESS_TOKEN", "value": ""},
        ],
    }


def main() -> None:
    with TestClient(app) as client:
        openapi = client.get(OPENAPI_PATH).json()

    collection = build_collection(openapi)
    OUTPUT_FILE.write_text(json.dumps(collection, indent=2), encoding="utf-8")

    endpoint_count = sum(len(folder["item"]) for folder in collection["item"])
    logger.info(
        "Generated %s | folders=%d endpoints=%d",
        OUTPUT_FILE.name,
        len(collection["item"]),
        endpoint_count,
    )


if __name__ == "__main__":
    main()
