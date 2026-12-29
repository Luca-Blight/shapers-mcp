"""Run Dify's registered tools with synthetic responses and no network access."""

import json
import unittest
from unittest.mock import patch

from dify_plugin import DifyPluginEnv
from dify_plugin.core.plugin_registration import PluginRegistration
from dify_plugin.errors.tool import ToolProviderCredentialValidationError

from shapers_client import ShapersError


class ActionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(patch("socket.socket.connect", side_effect=AssertionError("Network disabled")))
        cls.registration = PluginRegistration(DifyPluginEnv())

    def setUp(self):
        self.credentials = {"api_key": "example-key"}
        connection = self.enterContext(patch("shapers_client.HTTPSConnection"))
        self.http = connection.return_value
        self.response = self.http.getresponse.return_value
        self.response.status = 200

    def respond(self, data):
        self.response.read.return_value = json.dumps(data).encode()

    def check_request(self, path, payload):
        self.http.request.assert_called_once()
        args, kwargs = self.http.request.call_args
        self.assertEqual(args, ("POST", path))
        self.assertEqual(json.loads(kwargs["body"]), payload)
        self.assertEqual(kwargs["headers"]["X-API-Key"], self.credentials["api_key"])

    def invoke(self, name, params):
        tool = self.registration.get_tool_cls("shapers", name).from_credentials(self.credentials)
        messages = list(tool.invoke(params))
        self.assertEqual([m.type.value for m in messages], ["json", "text"])
        self.assertTrue(messages[1].message.text)
        return messages[0].message.json_object

    def test_validation_only_lists_tools(self):
        provider = self.registration.get_tool_provider_cls("shapers")()
        self.respond({"jsonrpc": "2.0", "id": 1, "result": {"tools": [{"name": "get_profile"}]}})
        provider.validate_credentials(self.credentials)
        self.check_request("/mcp", {
            "jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {},
        })
        self.respond({"jsonrpc": "2.0", "id": 1, "result": {}})
        with self.assertRaises(ToolProviderCredentialValidationError):
            provider.validate_credentials(self.credentials)

    def test_rejected_key(self):
        self.response.status = 401
        provider = self.registration.get_tool_provider_cls("shapers")()
        with self.assertRaisesRegex(ToolProviderCredentialValidationError, "401") as error:
            provider.validate_credentials(self.credentials)
        self.assertNotIn("example-key", str(error.exception))

    def test_candidates(self):
        self.respond({"candidates": []})
        brief = "Build ROS 2 path planners"
        result = self.invoke("find_candidates", {"job_description": brief, "limit": 3})
        self.check_request("/tools/find_candidates", {"input": brief, "limit": 3})
        self.assertEqual(result, {"candidates": []})
        self.respond({"unknown": []})
        with self.assertRaises(ShapersError):
            self.invoke("find_candidates", {"job_description": brief})

    def test_projects(self):
        projects = {"projects": [{"repo": "org/other"}]}
        self.respond(projects)
        result = self.invoke("find_similar_projects", {"repo": "org/example"})
        self.check_request("/tools/find_similar_projects", {"repo": "org/example", "limit": 10})
        self.assertEqual(result, projects)

    def test_profile(self):
        profile = {"view": "profile", "login_name": "example"}
        self.respond(profile)
        result = self.invoke("get_profile", {"handle": " @example "})
        self.check_request("/tools/get_profile", {"handle": "example"})
        self.assertEqual(result, profile)
