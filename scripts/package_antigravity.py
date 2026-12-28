"""Build a standalone Antigravity plugin using only reviewed client files."""

import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / ".antigravity-plugin"


def build(output_dir):
    manifest = NATIVE / "plugin.json"
    version = json.loads(manifest.read_bytes())["version"]
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / f"Shapers-Antigravity-{version}.zip"
    files = {
        "plugin.json": manifest,
        "README.md": NATIVE / "README.md",
        "LICENSE": ROOT / "LICENSE",
        "mcp_config.json": ROOT / "mcp_config.json",
        "assets/shapers.svg": ROOT / "assets/shapers.svg",
        "skills/shapers-shortlist/SKILL.md": ROOT / "skills/shapers-shortlist/SKILL.md",
        "skills/shapers-x402/SKILL.md": ROOT / "skills/shapers-x402/SKILL.md",
    }
    with ZipFile(target, "w") as archive:
        for name, source in files.items():
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, source.read_bytes(), compress_type=ZIP_DEFLATED)
    return target


if __name__ == "__main__":
    print(build(ROOT / "dist"))
