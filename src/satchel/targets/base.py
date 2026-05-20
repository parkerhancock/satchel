from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Protocol

from satchel.core import Diagnostic, GeneratedFile, ManifestData, PortabilityFinding, SatchelError
from satchel.manifest import get_component_path, get_target, rel_json_path, resolve_under_root


class TargetAdapter(Protocol):
    name: str
    enabled_by_default: bool
    default_manifest_path: str | None

    def enabled(self, data: ManifestData) -> bool: ...

    def validate(self, root: Path, data: ManifestData) -> list[Diagnostic]: ...

    def outputs(self, root: Path, data: ManifestData) -> list[GeneratedFile]: ...

    def report(self, root: Path, data: ManifestData) -> list[PortabilityFinding]: ...

    def validate_outputs(self, root: Path, data: ManifestData) -> list[Diagnostic]: ...


class BaseTargetAdapter:
    name = ""
    enabled_by_default = False
    default_manifest_path: str | None = None

    def enabled(self, data: ManifestData) -> bool:
        targets = data.get("targets", {})
        if isinstance(targets, dict) and self.name in targets:
            target = targets.get(self.name)
            if not isinstance(target, dict):
                return False
            return target.get("enabled", True) is not False
        return self.enabled_by_default

    def validate(self, root: Path, data: ManifestData) -> list[Diagnostic]:
        if not self.enabled(data):
            return []

        diagnostics: list[Diagnostic] = []
        target = get_target(data, self.name)
        if self.default_manifest_path is not None:
            diagnostics.extend(
                self._validate_path_field(
                    root,
                    target.get("manifest", self.default_manifest_path),
                    f"targets.{self.name}.manifest",
                )
            )
        else:
            raw_manifest = target.get("manifest")
            if raw_manifest is not None:
                diagnostics.extend(
                    self._validate_path_field(
                        root,
                        raw_manifest,
                        f"targets.{self.name}.manifest",
                    )
                )

        marketplace = target.get("marketplace")
        if marketplace is None:
            return diagnostics
        if not isinstance(marketplace, dict):
            diagnostics.append(
                Diagnostic(
                    "error",
                    f"targets.{self.name}.marketplace must be a mapping",
                    "satchel.yaml",
                    code="SATCHEL_TARGET_FIELD_TYPE",
                    target=self.name,
                )
            )
            return diagnostics
        marketplace_path = marketplace.get("path")
        if marketplace_path is not None:
            diagnostics.extend(
                self._validate_path_field(
                    root,
                    marketplace_path,
                    f"targets.{self.name}.marketplace.path",
                )
            )
        return diagnostics

    def outputs(self, root: Path, data: ManifestData) -> list[GeneratedFile]:
        return []

    def report(self, root: Path, data: ManifestData) -> list[PortabilityFinding]:
        if not self.enabled(data):
            return [
                PortabilityFinding(
                    self.name,
                    "target",
                    "ignored",
                    "target disabled",
                )
            ]
        manifest_path = self.manifest_path(root, data)
        if manifest_path is None:
            return [
                PortabilityFinding(
                    self.name,
                    "target",
                    "native",
                    "enabled",
                )
            ]
        return [
            PortabilityFinding(
                self.name,
                "manifest",
                "native",
                manifest_path.relative_to(root).as_posix(),
            )
        ]

    def validate_outputs(self, root: Path, data: ManifestData) -> list[Diagnostic]:
        return []

    def manifest_path(self, root: Path, data: ManifestData) -> Path | None:
        if self.default_manifest_path is None:
            return None
        target = get_target(data, self.name)
        raw_path = target.get("manifest", self.default_manifest_path)
        if not isinstance(raw_path, str):
            raw_path = self.default_manifest_path
        return resolve_under_root(root, raw_path, label=f"targets.{self.name}.manifest")

    def marketplace_path(self, root: Path, data: ManifestData) -> Path | None:
        target = get_target(data, self.name)
        marketplace = target.get("marketplace")
        if not isinstance(marketplace, dict):
            return None
        raw_path = marketplace.get("path")
        if not isinstance(raw_path, str):
            return None
        return resolve_under_root(root, raw_path, label=f"targets.{self.name}.marketplace.path")

    def _validate_path_field(self, root: Path, raw_path: Any, label: str) -> list[Diagnostic]:
        if not isinstance(raw_path, str):
            return [
                Diagnostic(
                    "error",
                    f"{label} must be a path",
                    "satchel.yaml",
                    code="SATCHEL_PATH_TYPE",
                    target=self.name,
                )
            ]
        try:
            resolve_under_root(root, raw_path, label=label)
        except SatchelError as exc:
            return [
                Diagnostic(
                    "error",
                    str(exc),
                    "satchel.yaml",
                    code="SATCHEL_PATH_INVALID",
                    target=self.name,
                )
            ]
        return []


def common_manifest(data: ManifestData) -> dict[str, Any]:
    manifest: dict[str, Any] = {
        "name": data["name"],
        "version": data["version"],
        "description": data["description"],
    }
    for field in ("author", "homepage", "repository", "license", "keywords"):
        if field in data:
            manifest[field] = data[field]
    return manifest


def marketplace_config(target: dict[str, Any]) -> dict[str, Any]:
    marketplace = target.get("marketplace", {})
    if isinstance(marketplace, dict):
        return marketplace
    return {}


def owner(data: ManifestData) -> dict[str, str]:
    author = data.get("author")
    if not isinstance(author, dict):
        return {}
    result: dict[str, str] = {}
    for key in ("name", "email", "url"):
        value = author.get(key)
        if isinstance(value, str) and value:
            result[key] = value
    return result


def title_from_name(name: str) -> str:
    return " ".join(part.capitalize() for part in name.split("-") if part)


def component_json_path(
    root: Path, data: ManifestData, component: str, *, trailing_slash: bool = False
) -> str | None:
    raw_path = get_component_path(data, component)
    if not raw_path:
        return None
    path = resolve_under_root(root, raw_path, label=f"components.{component}.path")
    return rel_json_path(root, path, trailing_slash=trailing_slash)


def component_path(root: Path, data: ManifestData, component: str) -> Path | None:
    raw_path = get_component_path(data, component)
    if not raw_path:
        return None
    return resolve_under_root(root, raw_path, label=f"components.{component}.path")


def skill_marketplace_paths(root: Path, data: ManifestData) -> list[str]:
    skills_root = component_path(root, data, "skills")
    if not skills_root or not skills_root.is_dir():
        return []
    return [
        rel_json_path(root, path)
        for path in sorted(skills_root.iterdir())
        if path.is_dir() and (path / "SKILL.md").exists()
    ]


def copied_tree_outputs(
    target: str, root: Path, source: Path | None, destination: Path
) -> list[GeneratedFile]:
    if source is None or not source.is_dir():
        return []
    if source.resolve() == destination.resolve():
        return []

    outputs: list[GeneratedFile] = []
    for source_file in sorted(path for path in source.rglob("*") if path.is_file()):
        if source_file.is_symlink():
            continue
        resolved = source_file.resolve()
        try:
            resolved.relative_to(root.resolve())
        except ValueError as exc:
            raise SatchelError(f"component file escapes package root: {source_file}") from exc
        relative = source_file.relative_to(source)
        outputs.append(
            GeneratedFile(
                target=target,
                path=destination / relative,
                content=source_file.read_bytes(),
            )
        )
    return outputs


def json_component_content(root: Path, data: ManifestData, component: str) -> str | None:
    path = component_path(root, data, component)
    if path is None or not path.exists():
        return None
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SatchelError(f"components.{component}.path is not valid JSON: {path}") from exc
    return format_json(parsed)


def format_json(data: dict[str, Any]) -> str:
    return json.dumps(data, indent=2, ensure_ascii=True) + "\n"


def require_fields(
    document: dict[str, Any], fields: tuple[str, ...], *, target: str, path: Path
) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    for field in fields:
        value = document.get(field)
        if not isinstance(value, str) or not value.strip():
            diagnostics.append(
                Diagnostic(
                    "error",
                    f"{target} output missing required field {field!r}",
                    str(path),
                    code="SATCHEL_OUTPUT_FIELD_MISSING",
                    target=target,
                )
            )
    return diagnostics


def validate_relative_reference(
    value: Any, *, target: str, field: str, path: Path
) -> Diagnostic | None:
    if not isinstance(value, str):
        return Diagnostic(
            "error",
            f"{target} {field} must be a path string",
            str(path),
            code="SATCHEL_OUTPUT_PATH_TYPE",
            target=target,
            component=field,
        )
    if value.startswith("./"):
        return None
    return Diagnostic(
        "warning",
        f"{target} {field} should start with './'",
        str(path),
        code="SATCHEL_OUTPUT_PATH_STYLE",
        target=target,
        component=field,
    )
