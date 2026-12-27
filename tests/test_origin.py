"""Offline distribution and preflight regression tests."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from scripts import check_origin as gate

ROOT = Path(__file__).resolve().parents[1]
MCP = "https://shapers.si/mcp"
LEGACY = "mcp.shapers.si"


def manifest(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


class DistributionTest(unittest.TestCase):
    def test_manifests(self):
        self.assertEqual(manifest(".mcp.json")["mcpServers"]["shapers"], {"type": "http", "url": MCP})
        for path in ("plugin.json", ".cursor-plugin/plugin.json"):
            self.assertEqual(manifest(path)["mcpServers"], "./.mcp.json")
        gemini = manifest("gemini-extension.json")
        remote = gemini["mcpServers"]["shapers"]
        self.assertEqual(remote["httpUrl"], MCP)
        self.assertEqual(remote["headers"], {"X-API-Key": "${SHAPERS_API_KEY}"})
        self.assertTrue(gemini["settings"][0]["sensitive"])
        for path in (".grok-plugin/plugin.json", "glama.json", "package.json", "plugin.json",
                     ".cursor-plugin/plugin.json", "gemini-extension.json", ".mcp.json"):
            self.assertNotIn(LEGACY, json.dumps(manifest(path)).lower())

    def test_install_and_skill_examples(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        pin = f"SHAPERS_MCP_URL=https://{LEGACY}/mcp"
        self.assertIn(pin, readme)
        self.assertNotIn(LEGACY, readme.replace(pin, "").lower())
        for path in [ROOT / "docs/public-work-verification.md", *ROOT.glob("skills/*/SKILL.md")]:
            self.assertNotIn(LEGACY, path.read_text(encoding="utf-8").lower())
        skill = (ROOT / "skills/shapers-x402/SKILL.md").read_text(encoding="utf-8")
        for text in (readme, skill):
            self.assertIn(MCP, text)
            for route in gate.AMOUNTS:
                self.assertIn("POST https://shapers.si" + route, text)
        for path in ("/.well-known/x402", "/openapi.json", "/mcp/x402/listing"):
            self.assertIn("https://shapers.si" + path, skill)


class PreflightTest(unittest.TestCase):
    def setUp(self):
        self.resources = [
            {"path": path, "method": "POST", "resource": gate.ORIGIN + path,
             "accepts": [{"scheme": "exact", "network": gate.NETWORK, "asset": gate.ASSET,
                          "payTo": gate.PAYEE, "amount": amount}]}
            for path, amount in gate.AMOUNTS.items()
        ]

    def test_bad_discovery(self):
        doc = {"enabled": True, "resources": self.resources}
        gate.check_resources(doc)
        for key, bad in (("method", "GET"), ("resource", f"https://{LEGACY}/tools/find_candidates"),
                         ("path", self.resources[1]["path"])):
            with self.subTest(key=key), patch.dict(self.resources[0], {key: bad}):
                with self.assertRaises(ValueError):
                    gate.check_resources(doc)

    def test_bad_payment_terms(self):
        item = self.resources[0]
        resource = {"url": item["resource"]}
        doc = {"x402Version": 2, "resource": resource, "accepts": item["accepts"]}
        gate.check_challenge(doc, item["path"])
        for key in ("network", "amount", "asset", "payTo", "scheme"):
            with self.subTest(key=key), patch.dict(item["accepts"][0], {key: "wrong"}):
                with self.assertRaises(ValueError):
                    gate.check_challenge(doc, item["path"])
        resource["url"] = f"https://{LEGACY}" + item["path"]
        with self.assertRaises(ValueError):
            gate.check_challenge(doc, item["path"])
