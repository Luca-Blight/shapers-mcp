"""Stdio-to-Streamable-HTTP JSON-RPC bridge for the Shapers MCP server."""

from __future__ import annotations

import json
import sys
from typing import Any, TextIO
import urllib.error
import urllib.request

from . import DEFAULT_MCP_URL, __version__


def parse_sse_events(body: str) -> list[dict[str, Any]]:
    """Parse SSE event payloads containing JSON-RPC messages."""
    events: list[dict[str, Any]] = []
    data_lines: list[str] = []

    def flush_event() -> None:
        if not data_lines:
            return
        raw = "\n".join(data_lines).strip()
        data_lines.clear()
        if not raw:
            return
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            events.extend(item for item in parsed if isinstance(item, dict))
        elif isinstance(parsed, dict):
            events.append(parsed)

    for raw_line in body.splitlines():
        line = raw_line.rstrip("\r")
        if line == "":
            flush_event()
            continue
        if line.startswith(":"):
            continue
        if line.startswith("data:"):
            value = line[5:]
            if value.startswith(" "):
                value = value[1:]
            data_lines.append(value)

    flush_event()
    return events


def _jsonrpc_error(request_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "error": {"code": code, "message": message},
    }


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Keep credentials and session IDs at the explicitly selected endpoint."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class StreamableHTTPBridge:
    """Forwards line-delimited JSON-RPC messages from stdio to a Streamable HTTP MCP endpoint."""

    def __init__(
        self,
        url: str = DEFAULT_MCP_URL,
        api_key: str | None = None,
        bearer_token: str | None = None,
        timeout: float = 120.0,
        session_id: str | None = None,
    ) -> None:
        self.url = url
        self._opener = urllib.request.build_opener(_NoRedirect)
        self.api_key = api_key or None
        self.bearer_token = bearer_token or None
        self.timeout = timeout
        self.session_id = session_id

    def _build_headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": f"shapers-mcp/{__version__}",
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        if self.api_key:
            headers["X-API-Key"] = self.api_key
        if self.bearer_token:
            headers["Authorization"] = f"Bearer {self.bearer_token}"
        return headers

    def _decode_response_body(self, content_type: str, body: str) -> list[dict[str, Any]]:
        if not body.strip():
            return []
        if "text/event-stream" in content_type.lower():
            return parse_sse_events(body)
        parsed = json.loads(body)
        if isinstance(parsed, list):
            return [item for item in parsed if isinstance(item, dict)]
        if isinstance(parsed, dict):
            return [parsed]
        return []

    def send_message(
        self,
        payload: dict[str, Any],
        stderr: TextIO | None = None,
    ) -> list[dict[str, Any]]:
        """Send one JSON-RPC message over HTTP POST and return any response objects."""
        err_stream = stderr if stderr is not None else sys.stderr
        has_id = isinstance(payload, dict) and "id" in payload
        req_id = payload.get("id") if isinstance(payload, dict) else None
        raw_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            self.url,
            data=raw_bytes,
            headers=self._build_headers(),
            method="POST",
        )

        try:
            with self._opener.open(req, timeout=self.timeout) as resp:
                sid = resp.headers.get("Mcp-Session-Id")
                if sid:
                    self.session_id = sid
                if resp.status == 202:
                    return []
                body = resp.read().decode("utf-8", errors="replace")
                content_type = resp.headers.get("Content-Type", "")
                return self._decode_response_body(content_type, body)
        except urllib.error.HTTPError as exc:
            err_body = ""
            try:
                err_body = exc.read().decode("utf-8", errors="replace")
            except Exception:
                pass
            if not has_id:
                print(f"shapers-mcp: HTTP {exc.code} on notification: {err_body[:200]}", file=err_stream)
                return []
            try:
                parsed = json.loads(err_body)
                if isinstance(parsed, dict) and "jsonrpc" in parsed and "error" in parsed:
                    if parsed.get("id") is None:
                        parsed["id"] = req_id
                    return [parsed]
            except ValueError:
                pass
            snippet = (err_body.strip() or exc.reason or "HTTP error")[:300]
            return [_jsonrpc_error(req_id, -32000, f"HTTP {exc.code}: {snippet}")]
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            print(f"shapers-mcp: transport error: {exc}", file=err_stream)
            if has_id:
                return [_jsonrpc_error(req_id, -32000, f"Transport error: {exc}")]
            return []

    def serve_stdio(
        self,
        stdin: TextIO = sys.stdin,
        stdout: TextIO = sys.stdout,
        stderr: TextIO = sys.stderr,
    ) -> None:
        """Read newline-delimited JSON-RPC from stdin and write responses to stdout."""
        for raw_line in stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError as exc:
                stdout.write(
                    json.dumps(
                        _jsonrpc_error(None, -32700, f"Parse error: {exc}"),
                        separators=(",", ":"),
                    )
                    + "\n"
                )
                stdout.flush()
                continue

            responses = self.send_message(payload, stderr=stderr)
            for resp in responses:
                stdout.write(json.dumps(resp, separators=(",", ":")) + "\n")
            if responses:
                stdout.flush()
