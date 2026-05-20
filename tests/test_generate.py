from __future__ import annotations

import json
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


def _write_package(root: Path) -> None:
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
    (root / "satchel.yaml").write_text(
        """schema: satchel/v0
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
targets:
  codex:
    enabled: true
    manifest: ./.codex-plugin/plugin.json
    interface:
      displayName: Demo Plugin
      shortDescription: Demo product-agnostic plugin.
      category: Productivity
      capabilities:
        - Read
  claude:
    enabled: true
    manifest: ./.claude-plugin/plugin.json
    displayName: Demo Plugin
""",
        encoding="utf-8",
    )
