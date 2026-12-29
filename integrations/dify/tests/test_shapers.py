"""Offline tests. Run from the plugin root so the client is importable."""

import json
import unittest
from unittest.mock import patch

from shapers_client import ShapersError, post, required_text, result_limit


class ClientTests(unittest.TestCase):
    def setUp(self):
        conn = patch("shapers_client.HTTPSConnection")
        self.connection = conn.start()
        self.addCleanup(conn.stop)
        self.http = self.connection.return_value
        self.response = self.http.getresponse.return_value
        self.response.status = 200
        self.credentials = {"api_key": "example-key"}

    def test_profile_sent_as_json_to_fixed_host(self):
        self.response.read.return_value = b'{"login_name": "example"}'
        data = post(self.credentials, "/tools/get_profile", {"handle": "example"})
        self.assertEqual(data, {"login_name": "example"})
        self.connection.assert_called_once_with("shapers.si", timeout=60)
        args, kwargs = self.http.request.call_args
        self.assertEqual(args, ("POST", "/tools/get_profile"))
        self.assertEqual(json.loads(kwargs["body"]), {"handle": "example"})
        self.assertEqual(kwargs["headers"]["X-API-Key"], "example-key")
        self.http.close.assert_called_once()

    def test_missing_or_unsafe_key_never_sends(self):
        for key in (None, "", " ", "secret\nInjected: value"):
            with self.assertRaises(ShapersError):
                post({"api_key": key}, "/mcp", {})
        self.connection.assert_not_called()

    def test_redirects_and_http_errors_are_not_retried(self):
        for status in (302, 307, 401, 402, 429, 503):
            self.response.status = status
            self.http.reset_mock()
            with self.assertRaisesRegex(ShapersError, f"HTTP {status}"):
                post(self.credentials, "/tools/get_profile", {"handle": "example"})
            self.http.request.assert_called_once()
            self.response.read.assert_not_called()
            self.http.close.assert_called_once()

    def test_tool_and_protocol_errors_are_redacted(self):
        for body in (b"private", b"[]", b"{}", b'{"isError":true,"message":"private"}',
                     b'{"error":"private"}', b'{"view":"error","message":"private"}'):
            self.response.read.return_value = body
            with self.assertRaises(ShapersError) as error:
                post(self.credentials, "/mcp", {})
            self.assertNotIn("private", str(error.exception))
            self.assertNotIn("example-key", str(error.exception))

    def test_timeout_is_redacted_and_connection_closed(self):
        self.http.getresponse.side_effect = TimeoutError("private")
        with self.assertRaises(ShapersError) as error:
            post(self.credentials, "/mcp", {})
        self.assertNotIn("private", str(error.exception))
        self.http.close.assert_called_once()

    def test_invalid_inputs(self):
        for value in ("", None, "  "):
            with self.assertRaises(ValueError):
                required_text(value)
        for limit in (True, 0, -1, 1.5, 21, "1.1"):
            with self.assertRaises(ValueError):
                result_limit(limit, 20, 20)
        self.assertEqual(result_limit(None, 20, 20), 20)
        self.assertEqual(result_limit("25", 10, 25), 25)
