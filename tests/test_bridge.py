"""Unit tests for the Shapers MCP stdio-to-Streamable-HTTP bridge."""

from __future__ import annotations

from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from unittest.mock import patch
from pathlib import Path
import sys
import threading
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shapers_mcp import DEFAULT_MCP_URL, __version__
from shapers_mcp.cli import build_parser
from shapers_mcp.bridge import StreamableHTTPBridge, parse_sse_events


class _Recorder:
    def __init__(self) -> None:
        self.requests: list[tuple[dict[str, str], dict]] = []
        self.mode = "json"


class _MockMCPHandler(BaseHTTPRequestHandler):
    recorder: _Recorder

    def log_message(self, format: str, *args: object) -> None:
        return

    def do_GET(self) -> None:
        self.recorder.requests.append(({}, {}))
        self.send_error(400)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        headers = {k.lower(): v for k, v in self.headers.items()}
        self.recorder.requests.append((headers, body))

        if self.recorder.mode == "redirect":
            self.send_response(302)
            self.send_header("Location", "/other")
            self.end_headers()
            return

        method = body.get("method")
        if self.recorder.mode == "error_401":
            err = json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": body.get("id"),
                    "error": {"code": -32001, "message": "Unauthorized"},
                }
            ).encode("utf-8")
            self.send_response(401)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(err)))
            self.end_headers()
            self.wfile.write(err)
            return

        if self.recorder.mode == "error_500":
            msg = b"upstream failure"
            self.send_response(500)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(msg)))
            self.end_headers()
            self.wfile.write(msg)
            return

        if method == "notifications/initialized":
            self.send_response(202)
            self.end_headers()
            return

        if method == "initialize":
            resp = json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {
                        "protocolVersion": "2025-06-18",
                        "serverInfo": {"name": "si.shapers/shapers", "version": "0.2.5"},
                    },
                }
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Mcp-Session-Id", "sess-abc-123")
            self.send_header("Content-Length", str(len(resp)))
            self.end_headers()
            self.wfile.write(resp)
            return

        if self.recorder.mode == "sse":
            sse = (
                "event: message\n"
                'data: {"jsonrpc":"2.0","method":"notifications/progress","params":{"progress":1}}\n\n'
                "event: message\n"
                'data: {"jsonrpc":"2.0","id":' + json.dumps(body["id"]) + ',"result":{"tools":[{"name":"find_candidates"}]}}\n\n'
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(sse)))
            self.end_headers()
            self.wfile.write(sse)
            return

        resp = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": body["id"],
                "result": {"tools": [{"name": "find_candidates"}]},
            }
        ).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(resp)))
        self.end_headers()
        self.wfile.write(resp)


class EndpointTest(unittest.TestCase):
    @unittest.skipUnless(sys.version_info >= (3, 11), "tomllib requires Python 3.11+")
    def test_python_release_version(self):
        import tomllib

        with (Path(__file__).resolve().parents[1] / "pyproject.toml").open("rb") as source:
            version = tomllib.load(source)["project"]["version"]
        self.assertEqual(__version__, version)
        output = io.StringIO()
        with redirect_stdout(output), self.assertRaises(SystemExit) as exit_status:
            build_parser().parse_args(["--version"])
        self.assertEqual(exit_status.exception.code, 0)
        self.assertEqual(output.getvalue().strip(), f"shapers-mcp {version}")

    @patch.dict(os.environ, {}, clear=True)
    def test_default_and_override_precedence(self):
        self.assertEqual(DEFAULT_MCP_URL, "https://shapers.si/mcp")
        self.assertEqual(StreamableHTTPBridge().url, DEFAULT_MCP_URL)
        self.assertEqual(build_parser().parse_args([]).url, DEFAULT_MCP_URL)
        os.environ["SHAPERS_MCP_URL"] = ""
        self.assertEqual(build_parser().parse_args([]).url, DEFAULT_MCP_URL)
        os.environ["SHAPERS_MCP_URL"] = "https://mcp.shapers.si/mcp"
        self.assertEqual(build_parser().parse_args([]).url, os.environ["SHAPERS_MCP_URL"])
        custom = "https://example.test/mcp"
        self.assertEqual(build_parser().parse_args(["--url", custom]).url, custom)


class BridgeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.recorder = _Recorder()

        class Handler(_MockMCPHandler):
            recorder = self.recorder

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        host, port = self.server.server_address
        self.url = f"http://{host}:{port}/mcp"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()

    def test_session_id_notification_and_auth_headers(self) -> None:
        stdin = io.StringIO(
            "\n".join(
                [
                    json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
                    json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                    json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
                ]
            )
            + "\n"
        )
        stdout = io.StringIO()
        stderr = io.StringIO()

        bridge = StreamableHTTPBridge(
            url=self.url,
            api_key="sh_test_key",
            bearer_token="tok_xyz",
        )
        bridge.serve_stdio(stdin, stdout, stderr)

        lines = [json.loads(line) for line in stdout.getvalue().splitlines() if line.strip()]
        self.assertEqual(len(lines), 2)
        self.assertEqual(lines[0]["id"], 1)
        self.assertEqual(lines[0]["result"]["serverInfo"]["name"], "si.shapers/shapers")
        self.assertEqual(lines[1]["id"], 2)
        self.assertEqual(lines[1]["result"]["tools"][0]["name"], "find_candidates")

        self.assertEqual(len(self.recorder.requests), 3)
        self.assertEqual(self.recorder.requests[0][0]["user-agent"], f"shapers-mcp/{__version__}")
        self.assertEqual(self.recorder.requests[0][0]["x-api-key"], "sh_test_key")
        self.assertEqual(self.recorder.requests[0][0]["authorization"], "Bearer tok_xyz")
        self.assertNotIn("mcp-session-id", self.recorder.requests[0][0])
        self.assertEqual(self.recorder.requests[1][0]["mcp-session-id"], "sess-abc-123")
        self.assertEqual(self.recorder.requests[2][0]["mcp-session-id"], "sess-abc-123")

    def test_redirect_does_not_replay_credentials(self):
        self.recorder.mode = "redirect"
        bridge = StreamableHTTPBridge(url=self.url, api_key="test", session_id="private")
        reply = bridge.send_message({"jsonrpc": "2.0", "id": 7, "method": "tools/list"})
        self.assertEqual(len(self.recorder.requests), 1)
        self.assertIn("HTTP 302", reply[0]["error"]["message"])

    def test_sse_stream_response(self) -> None:
        self.recorder.mode = "sse"
        bridge = StreamableHTTPBridge(url=self.url)
        responses = bridge.send_message({"jsonrpc": "2.0", "id": 7, "method": "tools/list"})
        self.assertEqual(len(responses), 2)
        self.assertEqual(responses[0]["method"], "notifications/progress")
        self.assertEqual(responses[1]["id"], 7)
        self.assertEqual(responses[1]["result"]["tools"][0]["name"], "find_candidates")

    def test_http_errors_return_jsonrpc_error(self) -> None:
        bridge = StreamableHTTPBridge(url=self.url)

        self.recorder.mode = "error_401"
        res_401 = bridge.send_message({"jsonrpc": "2.0", "id": 9, "method": "tools/list"})
        self.assertEqual(res_401[0]["id"], 9)
        self.assertEqual(res_401[0]["error"]["code"], -32001)

        self.recorder.mode = "error_500"
        res_500 = bridge.send_message({"jsonrpc": "2.0", "id": 10, "method": "tools/list"})
        self.assertEqual(res_500[0]["id"], 10)
        self.assertEqual(res_500[0]["error"]["code"], -32000)
        self.assertIn("HTTP 500", res_500[0]["error"]["message"])

    def test_parse_sse_multiline_data(self) -> None:
        payload = 'event: message\ndata: {"jsonrpc":"2.0",\ndata: "id":3,"result":{}}\n\n'
        parsed = parse_sse_events(payload)
        self.assertEqual(parsed, [{"jsonrpc": "2.0", "id": 3, "result": {}}])


if __name__ == "__main__":
    unittest.main()
