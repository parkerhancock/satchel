from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import yaml

from satchel.generate import build_outputs, stale_outputs, write_outputs
from satchel.manifest import load_manifest, validate_manifest


def test_generates_codex_and_claude_manifests(tmp_path: Path) -> None:
    _write_package(tmp_path)
    root, data = load_manifest(tmp_path)

    diagnostics = validate_manifest(root, data)
    assert [d for d in diagnostics if d.severity == "error"] == []

    outputs = build_outputs(root, data)
    write_outputs(outputs)

    codex = json.loads((tmp_path / ".codex-plugin/plugin.json").read_text())
    claude = json.loads((tmp_path / ".claude-plugin/plugin.json").read_text())

    assert codex["name"] == "demo-plugin"
    assert codex["skills"] == "./skills/"
    assert codex["mcpServers"] == "./.mcp.json"
    assert codex["interface"]["displayName"] == "Demo Plugin"
    assert claude["displayName"] == "Demo Plugin"
    assert claude["skills"] == "./skills/"


def test_stale_output_detection(tmp_path: Path) -> None:
    _write_package(tmp_path)
    root, data = load_manifest(tmp_path)
    outputs = build_outputs(root, data)

    missing = stale_outputs(outputs)
    assert len(missing) == 2

    write_outputs(outputs)
    assert stale_outputs(outputs) == []

    (tmp_path / ".codex-plugin/plugin.json").write_text("{}\n", encoding="utf-8")
    stale = stale_outputs(outputs)
    assert len(stale) == 1
    assert "stale" in stale[0].message


def test_rejects_paths_that_escape_package_root(tmp_path: Path) -> None:
    _write_package(tmp_path)
    manifest_path = tmp_path / "satchel.yaml"
    data = yaml.safe_load(manifest_path.read_text())
    data["targets"]["codex"]["manifest"] = "../plugin.json"
    manifest_path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")

    root, manifest = load_manifest(tmp_path)
    diagnostics = validate_manifest(root, manifest)

    assert any("escapes package root" in diagnostic.message for diagnostic in diagnostics)


def test_generates_marketplaces_when_declared(tmp_path: Path) -> None:
    _write_package(tmp_path, include_marketplaces=True)
    root, data = load_manifest(tmp_path)

    diagnostics = validate_manifest(root, data)
    assert [d for d in diagnostics if d.severity == "error"] == []

    outputs = build_outputs(root, data)
    write_outputs(outputs)

    codex = json.loads((tmp_path / ".agents/plugins/marketplace.json").read_text())
    claude = json.loads((tmp_path / ".claude-plugin/marketplace.json").read_text())

    assert codex["name"] == "demo-marketplace"
    assert codex["plugins"][0]["source"]["source"] == "url"
    assert codex["plugins"][0]["policy"]["installation"] == "AVAILABLE"
    assert claude["name"] == "demo-marketplace"
    assert claude["plugins"][0]["source"]["source"] == "github"
    assert claude["plugins"][0]["skills"] == ["./skills/example"]


def test_patches_marketplace_when_enabled(tmp_path: Path) -> None:
    _write_package(tmp_path, include_marketplaces=True)
    manifest_path = tmp_path / "satchel.yaml"
    data = yaml.safe_load(manifest_path.read_text())
    data["targets"]["codex"]["marketplace"]["patch"] = True
    manifest_path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    marketplace_path = tmp_path / ".agents/plugins/marketplace.json"
    marketplace_path.parent.mkdir(parents=True)
    marketplace_path.write_text(
        json.dumps(
            {
                "name": "host-marketplace",
                "interface": {
                    "displayName": "Host Name",
                    "subtitle": "Keep this",
                },
                "plugins": [
                    {
                        "name": "other-plugin",
                        "source": "./other",
                    },
                    {
                        "name": "demo-plugin",
                        "source": "./stale",
                        "policy": {
                            "installation": "BLOCKED",
                            "x-host": "keep",
                        },
                        "x-plugin": "keep",
                    },
                ],
                "x-marketplace": "keep",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    root, data = load_manifest(tmp_path)
    write_outputs(build_outputs(root, data))
    patched = json.loads(marketplace_path.read_text())
    demo_plugin = patched["plugins"][1]

    assert patched["name"] == "demo-marketplace"
    assert patched["x-marketplace"] == "keep"
    assert patched["interface"]["displayName"] == "Demo Plugin"
    assert patched["interface"]["subtitle"] == "Keep this"
    assert patched["plugins"][0]["name"] == "other-plugin"
    assert demo_plugin["source"]["url"] == "https://github.com/example/demo-plugin.git"
    assert demo_plugin["policy"]["installation"] == "AVAILABLE"
    assert demo_plugin["policy"]["authentication"] == "ON_INSTALL"
    assert demo_plugin["policy"]["x-host"] == "keep"
    assert demo_plugin["x-plugin"] == "keep"
    assert stale_outputs(build_outputs(root, data)) == []

    demo_plugin["source"] = "./stale"
    marketplace_path.write_text(json.dumps(patched, indent=2) + "\n", encoding="utf-8")
    stale = stale_outputs(build_outputs(root, data))

    assert len(stale) == 1
    assert stale[0].target == "codex-marketplace"


def test_generates_copilot_manifest_and_marketplace_when_declared(tmp_path: Path) -> None:
    _write_package(tmp_path, include_copilot=True)
    root, data = load_manifest(tmp_path)

    diagnostics = validate_manifest(root, data)
    assert [d for d in diagnostics if d.severity == "error"] == []

    write_outputs(build_outputs(root, data))

    manifest = json.loads((tmp_path / ".github/plugin/plugin.json").read_text())
    marketplace = json.loads((tmp_path / ".github/plugin/marketplace.json").read_text())

    assert manifest["name"] == "demo-plugin"
    assert manifest["skills"] == "./skills/"
    assert manifest["mcpServers"] == "./.mcp.json"
    assert marketplace["name"] == "demo-marketplace"
    assert marketplace["plugins"][0]["source"]["type"] == "github"


def test_generates_antigravity_package_when_declared(tmp_path: Path) -> None:
    _write_package(tmp_path, include_antigravity=True)
    (tmp_path / "hooks").mkdir()
    (tmp_path / "hooks/hooks.json").write_text('{"format": {"Stop": []}}\n', encoding="utf-8")
    (tmp_path / "agents/reviewer").mkdir(parents=True)
    (tmp_path / "agents/reviewer/AGENT.md").write_text("Review code.\n", encoding="utf-8")
    root, data = load_manifest(tmp_path)

    diagnostics = validate_manifest(root, data)
    assert [d for d in diagnostics if d.severity == "error"] == []

    write_outputs(build_outputs(root, data))

    output_root = tmp_path / ".agents/plugins/demo-plugin"
    manifest = json.loads((output_root / "plugin.json").read_text())
    mcp = json.loads((output_root / "mcp_config.json").read_text())
    hooks = json.loads((output_root / "hooks.json").read_text())

    assert manifest == {"name": "demo-plugin"}
    assert mcp == {"mcpServers": {}}
    assert hooks == {"format": {"Stop": []}}
    assert (output_root / "skills/example/SKILL.md").exists()
    assert (output_root / "agents/reviewer/AGENT.md").exists()


def test_satchel_package_generated_outputs_are_fresh() -> None:
    package_root = Path(__file__).resolve().parents[1]
    root, data = load_manifest(package_root)

    diagnostics = validate_manifest(root, data)
    assert [d for d in diagnostics if d.severity == "error"] == []
    assert stale_outputs(build_outputs(root, data)) == []


def test_committed_examples_generated_outputs_are_fresh() -> None:
    examples_root = Path(__file__).resolve().parents[1] / "examples"
    package_root = examples_root / "release-auditor"

    root, data = load_manifest(package_root)
    diagnostics = validate_manifest(root, data)
    assert [d for d in diagnostics if d.severity == "error"] == []
    assert stale_outputs(build_outputs(root, data)) == []


def test_json_schema_is_valid_json() -> None:
    package_root = Path(__file__).resolve().parents[1]
    schema = json.loads((package_root / "schemas/satchel.schema.json").read_text())

    assert schema["title"] == "Satchel Manifest"
    assert schema["properties"]["schema"]["const"] == "satchel/v0"


def test_generated_schema_reference_is_fresh() -> None:
    package_root = Path(__file__).resolve().parents[1]
    script = package_root / "scripts/generate_schema_docs.py"

    result = subprocess.run(
        [sys.executable, str(script), "--check"],
        cwd=package_root,
        text=True,
        capture_output=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr


def _write_package(
    root: Path,
    *,
    include_marketplaces: bool = False,
    include_copilot: bool = False,
    include_antigravity: bool = False,
) -> None:
    (root / "skills/example").mkdir(parents=True)
    (root / "skills/example/SKILL.md").write_text(
        """---
name: example
description: Example portable skill.
---

# Example
""",
        encoding="utf-8",
    )
    (root / ".mcp.json").write_text('{"mcpServers": {}}\n', encoding="utf-8")
    marketplace_yaml = (
        """
    marketplace:
      path: ./.agents/plugins/marketplace.json
      name: demo-marketplace
      source:
        source: url
        url: https://github.com/example/demo-plugin.git
      category: Productivity
      installation: AVAILABLE
      authentication: ON_INSTALL"""
        if include_marketplaces
        else ""
    )
    claude_marketplace_yaml = (
        """
    marketplace:
      path: ./.claude-plugin/marketplace.json
      name: demo-marketplace
      source:
        source: github
        repo: example/demo-plugin
      category: Productivity"""
        if include_marketplaces
        else ""
    )
    copilot_yaml = (
        """
  copilot:
    enabled: true
    manifest: ./.github/plugin/plugin.json
    marketplace:
      path: ./.github/plugin/marketplace.json
      name: demo-marketplace
      source:
        type: github
        repo: example/demo-plugin"""
        if include_copilot
        else ""
    )
    antigravity_components_yaml = (
        """
  hooks:
    path: ./hooks/hooks.json
  agents:
    path: ./agents"""
        if include_antigravity
        else ""
    )
    antigravity_target_yaml = (
        """
  antigravity:
    enabled: true
    experimental: true
    output: ./.agents/plugins/demo-plugin"""
        if include_antigravity
        else ""
    )
    (root / "satchel.yaml").write_text(
        f"""schema: satchel/v0
name: demo-plugin
version: 0.1.0
description: Demo product-agnostic plugin.
author:
  name: Example Team
keywords:
  - agents
  - skills
components:
  skills:
    path: ./skills
  mcp:
    path: ./.mcp.json
{antigravity_components_yaml}
targets:
  codex:
    enabled: true
    manifest: ./.codex-plugin/plugin.json
{marketplace_yaml}
    interface:
      displayName: Demo Plugin
      shortDescription: Demo product-agnostic plugin.
      category: Productivity
      capabilities:
        - Read
  claude:
    enabled: true
    manifest: ./.claude-plugin/plugin.json
{claude_marketplace_yaml}
    displayName: Demo Plugin
{copilot_yaml}
{antigravity_target_yaml}
""",
        encoding="utf-8",
    )
