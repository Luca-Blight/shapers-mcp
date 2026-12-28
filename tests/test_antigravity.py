"""Check the native bundle without requiring a Google account or CLI."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from scripts.package_antigravity import ROOT, build


class AntigravityTest(unittest.TestCase):
    def test_native_package(self):
        with TemporaryDirectory() as directory, ZipFile(build(Path(directory))) as package:
            manifest = json.loads(package.read("plugin.json"))
            self.assertEqual(manifest["$schema"], "https://antigravity.google/schemas/v1/plugin.json")
            self.assertEqual(manifest["name"], "shapers")
            self.assertCountEqual(package.namelist(), [
                "plugin.json", "README.md", "LICENSE", manifest["logo"], "mcp_config.json",
                "skills/shapers-shortlist/SKILL.md", "skills/shapers-x402/SKILL.md",
            ])
            config = json.loads(package.read("mcp_config.json"))
            self.assertEqual(config, {"mcpServers": {"shapers": {"url": "https://shapers.si/mcp"}}})
            for name in package.namelist():
                self.assertNotIn(b"mcp.shapers.si", package.read(name))
                if name.startswith("skills/"):
                    self.assertEqual(package.read(name), (ROOT / name).read_bytes())
