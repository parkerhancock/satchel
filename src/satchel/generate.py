from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from satchel.core import Diagnostic, GeneratedFile, ManifestData
from satchel.manifest import (
    get_component_path,
    get_target,
    rel_json_path,
    resolve_under_root,
    target_enabled,
)


def build_outputs(root: Path, data: ManifestData) -> list[GeneratedFile]:
    outputs: list[GeneratedFile] = []
    if target_enabled(data, "codex"):
        outputs.append(
            GeneratedFile(
                target="codex",
                path=_target_manifest_path(root, data, "codex", "./.codex-plugin/plugin.json"),
                content=_format_json(_codex_manifest(root, data)),
            )
        )
        codex_marketplace_path = _target_marketplace_path(root, data, "codex")
        if codex_marketplace_path:
            outputs.append(
                GeneratedFile(
                    target="codex-marketplace",
                    path=codex_marketplace_path,
                    content=_format_json(_codex_marketplace(data)),
                )
            )
    if target_enabled(data, "claude"):
        outputs.append(
            GeneratedFile(
                target="claude",
                path=_target_manifest_path(root, data, "claude", "./.claude-plugin/plugin.json"),
                content=_format_json(_claude_manifest(root, data)),
            )
        )
        claude_marketplace_path = _target_marketplace_path(root, data, "claude")
        if claude_marketplace_path:
            outputs.append(
                GeneratedFile(
                    target="claude-marketplace",
                    path=claude_marketplace_path,
                    content=_format_json(_claude_marketplace(root, data)),
                )
            )
    return outputs


def write_outputs(outputs: list[GeneratedFile]) -> None:
    for output in outputs:
        output.path.parent.mkdir(parents=True, exist_ok=True)
        output.path.write_text(output.content, encoding="utf-8")


def stale_outputs(outputs: list[GeneratedFile]) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    for output in outputs:
        if not output.path.exists():
            diagnostics.append(
                Diagnostic(
                    "error",
                    f"generated {output.target} manifest is missing",
                    str(output.path),
                )
            )
            continue
        current = output.path.read_text(encoding="utf-8")
        if current != output.content:
            diagnostics.append(
                Diagnostic(
                    "error",
                    f"generated {output.target} manifest is stale",
                    str(output.path),
                )
            )
    return diagnostics


def portability_report(root: Path, data: ManifestData) -> list[str]:
    lines = [
        f"package: {data.get('name', '<unknown>')}",
        f"schema: {data.get('schema', '<missing>')}",
        "",
        "targets:",
    ]
    for target in ("codex", "claude"):
        if target_enabled(data, target):
            default = (
                "./.claude-plugin/plugin.json"
                if target == "claude"
                else "./.codex-plugin/plugin.json"
            )
            path = _target_manifest_path(
                root,
                data,
                target,
                default,
            )
            lines.append(f"  {target}: native manifest -> {path.relative_to(root).as_posix()}")
        else:
            lines.append(f"  {target}: disabled")

    skills = get_component_path(data, "skills")
    mcp = get_component_path(data, "mcp")
    hooks = get_component_path(data, "hooks")
    lines.extend(["", "components:"])
    lines.append(f"  skills: {'native on both hosts' if skills else 'not declared'}")
    lines.append(f"  mcp: {'shared root .mcp.json path declared' if mcp else 'not declared'}")
    hook_status = "parsed only; behavioral parity not guaranteed" if hooks else "not declared"
    lines.append(f"  hooks: {hook_status}")
    return lines


def _target_manifest_path(root: Path, data: ManifestData, target_name: str, default: str) -> Path:
    target = get_target(data, target_name)
    raw_path = target.get("manifest", default)
    if not isinstance(raw_path, str):
        raw_path = default
    return resolve_under_root(root, raw_path, label=f"targets.{target_name}.manifest")


def _target_marketplace_path(root: Path, data: ManifestData, target_name: str) -> Path | None:
    target = get_target(data, target_name)
    marketplace = target.get("marketplace")
    if not isinstance(marketplace, dict):
        return None
    raw_path = marketplace.get("path")
    if not isinstance(raw_path, str):
        return None
    return resolve_under_root(root, raw_path, label=f"targets.{target_name}.marketplace.path")


def _codex_manifest(root: Path, data: ManifestData) -> dict[str, Any]:
    target = get_target(data, "codex")
    interface = target.get("interface", {})
    if not isinstance(interface, dict):
        interface = {}

    manifest = _common_manifest(data)
    skills = _component_json_path(root, data, "skills", trailing_slash=True)
    if skills:
        manifest["skills"] = skills
    mcp = _component_json_path(root, data, "mcp")
    if mcp:
        manifest["mcpServers"] = mcp

    codex_interface = _codex_interface(data, interface)
    if codex_interface:
        manifest["interface"] = codex_interface
    return manifest


def _codex_marketplace(data: ManifestData) -> dict[str, Any]:
    target = get_target(data, "codex")
    marketplace = _marketplace_config(target)
    interface = target.get("interface", {})
    if not isinstance(interface, dict):
        interface = {}

    display_name = interface.get("displayName") or _title_from_name(str(data.get("name", "")))
    return {
        "name": marketplace.get("name", f"{data['name']}-marketplace"),
        "interface": {
            "displayName": marketplace.get("displayName", display_name),
        },
        "plugins": [
            {
                "name": data["name"],
                "source": marketplace.get("source", {"source": "local", "path": "./"}),
                "policy": {
                    "installation": marketplace.get("installation", "AVAILABLE"),
                    "authentication": marketplace.get("authentication", "ON_INSTALL"),
                },
                "category": marketplace.get("category", interface.get("category", "Productivity")),
            }
        ],
    }


def _claude_manifest(root: Path, data: ManifestData) -> dict[str, Any]:
    target = get_target(data, "claude")
    codex_interface = get_target(data, "codex").get("interface", {})
    if not isinstance(codex_interface, dict):
        codex_interface = {}
    display_name = (
        target.get("displayName")
        or target.get("display_name")
        or codex_interface.get("displayName")
        or _title_from_name(str(data.get("name", "")))
    )

    manifest: dict[str, Any] = {
        "name": data["name"],
        "displayName": display_name,
        "version": data["version"],
        "description": data["description"],
    }
    for field in ("author", "homepage", "repository", "license", "keywords"):
        if field in data:
            manifest[field] = data[field]

    skills = _component_json_path(root, data, "skills", trailing_slash=True)
    if skills:
        manifest["skills"] = skills
    return manifest


def _claude_marketplace(root: Path, data: ManifestData) -> dict[str, Any]:
    target = get_target(data, "claude")
    marketplace = _marketplace_config(target)
    plugin: dict[str, Any] = {
        "name": data["name"],
        "source": marketplace.get("source", "./"),
        "description": data["description"],
        "version": data["version"],
    }
    display_name = target.get("displayName") or target.get("display_name")
    if display_name:
        plugin["displayName"] = display_name
    for field in ("author", "homepage", "repository", "license", "keywords"):
        if field in data:
            plugin[field] = data[field]

    category = marketplace.get("category")
    if category:
        plugin["category"] = category
    skills = _skill_marketplace_paths(root, data)
    if skills:
        plugin["skills"] = skills

    result: dict[str, Any] = {
        "$schema": "https://docs.claude.com/schemas/claude-plugin-marketplace-v1.json",
        "name": marketplace.get("name", f"{data['name']}-marketplace"),
        "description": marketplace.get("description", data["description"]),
        "plugins": [plugin],
    }
    owner = _owner(data)
    if owner:
        result["owner"] = owner
    return result


def _common_manifest(data: ManifestData) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "name": data["name"],
        "version": data["version"],
        "description": data["description"],
    }
    for field in ("author", "homepage", "repository", "license", "keywords"):
        if field in data:
            manifest[field] = data[field]
    return manifest


def _marketplace_config(target: dict[str, Any]) -> dict[str, Any]:
    marketplace = target.get("marketplace", {})
    if isinstance(marketplace, dict):
        return marketplace
    return {}


def _owner(data: ManifestData) -> dict[str, str]:
    author = data.get("author")
    if not isinstance(author, dict):
        return {}
    owner: dict[str, str] = {}
    for key in ("name", "url"):
        value = author.get(key)
        if isinstance(value, str) and value:
            owner[key] = value
    return owner


def _codex_interface(data: ManifestData, interface: dict[str, Any]) -> dict[str, Any]:
    author = data.get("author")
    author_name = author.get("name") if isinstance(author, dict) else author
    result: dict[str, Any] = {}
    defaults = {
        "displayName": _title_from_name(str(data.get("name", ""))),
        "shortDescription": data.get("description"),
        "developerName": author_name,
        "category": "Productivity",
    }

    for field, default in defaults.items():
        value = interface.get(field, default)
        if value:
            result[field] = value

    for field in (
        "longDescription",
        "capabilities",
        "websiteURL",
        "privacyPolicyURL",
        "termsOfServiceURL",
        "defaultPrompt",
        "brandColor",
        "composerIcon",
        "logo",
        "screenshots",
    ):
        if field in interface:
            result[field] = interface[field]
    return result


def _component_json_path(
    root: Path, data: ManifestData, component: str, *, trailing_slash: bool = False
) -> str | None:
    raw_path = get_component_path(data, component)
    if not raw_path:
        return None
    path = resolve_under_root(root, raw_path, label=f"components.{component}.path")
    return rel_json_path(root, path, trailing_slash=trailing_slash)


def _skill_marketplace_paths(root: Path, data: ManifestData) -> list[str]:
    raw_path = get_component_path(data, "skills")
    if not raw_path:
        return []
    skills_root = resolve_under_root(root, raw_path, label="components.skills.path")
    if not skills_root.is_dir():
        return []
    return [
        rel_json_path(root, path)
        for path in sorted(skills_root.iterdir())
        if path.is_dir() and (path / "SKILL.md").exists()
    ]


def _format_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=True) + "\n"


def _title_from_name(name: str) -> str:
    return " ".join(part.capitalize() for part in name.split("-") if part)
