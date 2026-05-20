from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

from satchel import __version__
from satchel.core import Diagnostic, SatchelError
from satchel.generate import build_outputs, portability_report, stale_outputs, write_outputs
from satchel.manifest import NAME_RE, load_manifest, raise_for_errors, validate_manifest
from satchel.validate import host_diagnostics, marketplace_diagnostics, structural_diagnostics


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        return args.func(args)
    except SatchelError as exc:
        print(str(exc), file=sys.stderr)
        return 1


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="satchel")
    parser.add_argument("--version", action="version", version=f"satchel {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init = subparsers.add_parser("init", help="create a minimal Satchel package")
    init.add_argument("path", help="package directory to create or update")
    init.add_argument("--name", help="plugin name; defaults to the directory name")
    init.add_argument("--force", action="store_true", help="overwrite Satchel-owned starter files")
    init.set_defaults(func=_cmd_init)

    generate = subparsers.add_parser("generate", help="generate host manifests")
    generate.add_argument("path", nargs="?", default=".", help="package directory")
    generate.set_defaults(func=_cmd_generate)

    check = subparsers.add_parser("check", help="validate source and generated manifests")
    check.add_argument("path", nargs="?", default=".", help="package directory")
    check.add_argument(
        "--host",
        action="store_true",
        help="run non-mutating host validators when available",
    )
    check.add_argument(
        "--host-timeout",
        type=int,
        default=30,
        help="seconds to wait for each host validator",
    )
    check.add_argument(
        "--json",
        action="store_true",
        help="write machine-readable diagnostics to stdout",
    )
    check.add_argument(
        "--release",
        action="store_true",
        help="require release-ready remote marketplace sources",
    )
    check.set_defaults(func=_cmd_check)

    smoke = subparsers.add_parser("smoke", help="regenerate and validate a clean package copy")
    smoke.add_argument("path", nargs="?", default=".", help="package directory")
    smoke.add_argument(
        "--host",
        action="store_true",
        help="run non-mutating host validators when available",
    )
    smoke.add_argument(
        "--host-timeout",
        type=int,
        default=30,
        help="seconds to wait for each host validator",
    )
    smoke.set_defaults(func=_cmd_smoke)

    report = subparsers.add_parser("report", help="show a portability report")
    report.add_argument("path", nargs="?", default=".", help="package directory")
    report.set_defaults(func=_cmd_report)
    return parser


def _cmd_init(args: argparse.Namespace) -> int:
    root = Path(args.path).expanduser()
    name = args.name or _default_name(root.name)
    if not NAME_RE.fullmatch(name):
        raise SatchelError("plugin name must be kebab-case lowercase ASCII")
    display_name = " ".join(part.capitalize() for part in name.split("-") if part)
    root.mkdir(parents=True, exist_ok=True)

    _write_starter_file(
        root / "satchel.yaml",
        _starter_manifest(name, display_name),
        force=args.force,
    )
    _write_starter_file(
        root / "skills" / "example" / "SKILL.md",
        _starter_skill(),
        force=args.force,
    )
    print(f"created Satchel package at {root}")
    return 0


def _cmd_generate(args: argparse.Namespace) -> int:
    root, data = load_manifest(args.path)
    diagnostics = validate_manifest(root, data)
    _print_diagnostics(diagnostics)
    raise_for_errors(diagnostics)

    outputs = build_outputs(root, data)
    write_outputs(outputs)
    for output in outputs:
        print(f"generated {output.target}: {output.path.relative_to(root)}")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    root, data = load_manifest(args.path)
    diagnostics = validate_manifest(root, data)
    if not _has_errors(diagnostics):
        diagnostics.extend(stale_outputs(build_outputs(root, data)))
        diagnostics.extend(structural_diagnostics(root, data))
        diagnostics.extend(marketplace_diagnostics(root, data, release=args.release))
        if args.host and not _has_errors(diagnostics):
            diagnostics.extend(host_diagnostics(root, data, timeout=args.host_timeout))
    if args.json:
        _print_check_json(root, diagnostics)
    else:
        _print_diagnostics(diagnostics)
    if _has_errors(diagnostics):
        return 1
    if not args.json:
        print("satchel check passed")
    return 0


def _cmd_smoke(args: argparse.Namespace) -> int:
    source_root, _ = load_manifest(args.path)
    with tempfile.TemporaryDirectory(prefix="satchel-smoke-") as tempdir:
        smoke_root = Path(tempdir) / source_root.name
        _copy_package(source_root, smoke_root)

        root, data = load_manifest(smoke_root)
        diagnostics = validate_manifest(root, data)
        if not _has_errors(diagnostics):
            outputs = build_outputs(root, data)
            write_outputs(outputs)
            diagnostics.extend(stale_outputs(outputs))
            diagnostics.extend(structural_diagnostics(root, data))
            if args.host and not _has_errors(diagnostics):
                diagnostics.extend(host_diagnostics(root, data, timeout=args.host_timeout))

        _print_diagnostics(diagnostics)
        if _has_errors(diagnostics):
            return 1

    print("satchel smoke passed")
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    root, data = load_manifest(args.path)
    diagnostics = validate_manifest(root, data)
    _print_diagnostics(diagnostics)
    raise_for_errors(diagnostics)
    print("\n".join(portability_report(root, data)))
    return 0


def _print_diagnostics(diagnostics: list[Diagnostic]) -> None:
    for diagnostic in diagnostics:
        print(diagnostic.format(), file=sys.stderr)


def _print_check_json(root: Path, diagnostics: list[Diagnostic]) -> None:
    errors = sum(1 for diagnostic in diagnostics if diagnostic.severity == "error")
    warnings = sum(1 for diagnostic in diagnostics if diagnostic.severity == "warning")
    print(
        json.dumps(
            {
                "ok": errors == 0,
                "path": str(root),
                "summary": {
                    "errors": errors,
                    "warnings": warnings,
                },
                "diagnostics": [diagnostic.to_json() for diagnostic in diagnostics],
            },
            indent=2,
            ensure_ascii=True,
        )
    )


def _has_errors(diagnostics: list[Diagnostic]) -> bool:
    return any(diagnostic.severity == "error" for diagnostic in diagnostics)


def _copy_package(source: Path, destination: Path) -> None:
    ignore = shutil.ignore_patterns(
        ".git",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        "__pycache__",
        "*.pyc",
    )
    shutil.copytree(source, destination, symlinks=False, ignore=ignore)


def _write_starter_file(path: Path, content: str, *, force: bool) -> None:
    if path.exists() and not force:
        raise SatchelError(f"refusing to overwrite existing file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _default_name(path_name: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", path_name.lower()).strip("-")
    return normalized or "my-plugin"


def _starter_manifest(name: str, display_name: str) -> str:
    return f"""schema: satchel/v0
name: {name}
version: 0.1.0
description: Product-agnostic agent extension.
author:
  name: Your Team
keywords:
  - agents
  - skills

components:
  skills:
    path: ./skills

targets:
  codex:
    enabled: true
    manifest: ./.codex-plugin/plugin.json
    interface:
      displayName: {display_name}
      shortDescription: Product-agnostic agent extension.
      category: Productivity
      capabilities:
        - Read

  claude:
    enabled: true
    manifest: ./.claude-plugin/plugin.json
    displayName: {display_name}

  copilot:
    enabled: true
    manifest: ./.github/plugin/plugin.json
    marketplace:
      path: ./.github/plugin/marketplace.json
      name: {name}-marketplace

  antigravity:
    enabled: false
    experimental: true
    output: ./.agents/plugins/{name}
"""


def _starter_skill() -> str:
    return """---
name: example
description: Use this skill as a minimal portable Satchel example.
---

# Example

Describe what this shared skill does. Keep host-specific behavior in generated
manifests or host-specific directories.
"""


if __name__ == "__main__":
    raise SystemExit(main())
