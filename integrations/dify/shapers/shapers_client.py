"""Transport shared by the Dify provider and its three read-only tools."""

import json
from collections.abc import Mapping
from http.client import HTTPException, HTTPSConnection
from typing import Any


class ShapersError(RuntimeError):
    """Safe to show in Dify. Never include upstream messages or credentials."""


def post(credentials: Mapping[str, Any], path: str, data: dict, timeout: int = 60) -> dict:
    key = credentials.get("api_key")
    if not isinstance(key, str) or not key.strip() or not key.isascii() or not key.isprintable():
        raise ShapersError("Enter a valid Shapers API key.")
    # HTTPSConnection never forwards credentials on redirects or retries billable calls.
    conn = HTTPSConnection("shapers.si", timeout=timeout)
    try:
        conn.request("POST", path, body=json.dumps(data).encode(), headers={
            "X-API-Key": key.strip(),
            "Accept": "application/json, text/event-stream" if path == "/mcp" else "application/json",
            "Content-Type": "application/json",
        })
        response = conn.getresponse()
        if response.status != 200:
            raise ShapersError(f"Shapers request failed (HTTP {response.status}).")
        payload = json.loads(response.read())
    except (OSError, HTTPException, ValueError):
        raise ShapersError("Unable to read the Shapers response.") from None
    finally:
        conn.close()
    # Shapers can also return a tool error with HTTP 200.
    if (
        not isinstance(payload, dict)
        or not payload
        or payload.get("error")
        or payload.get("isError")
        or payload.get("view") == "error"
    ):
        raise ShapersError("Shapers could not complete the request.")
    return payload


def required_text(value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Enter a nonempty value.")
    return value.strip()


def result_limit(value: Any, default: int, maximum: int) -> int:
    if value is None:
        return default
    if isinstance(value, str) and value.isdecimal():
        value = int(value)
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if type(value) is not int or not 1 <= value <= maximum:
        raise ValueError(f"Limit must be a whole number from 1 to {maximum}.")
    return value
