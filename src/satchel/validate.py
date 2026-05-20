from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from satchel.core import Diagnostic, ManifestData
from satchel.targets import enabled_adapters


def structural_diagnostics(
    root: Path, data: ManifestData, *, target: str | None = None
) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    for adapter in enabled_adapters(data, target=target):
        diagnostics.extend(adapter.validate_outputs(root, data))
    return diagnostics


def marketplace_diagnostics(
    root: Path, data: ManifestData, *, release: bool = False, target: str | None = None
) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    for adapter in enabled_adapters(data, target=target):
        diagnostics.extend(adapter.marketplace_diagnostics(root, data, release=release))
    return diagnostics


def host_diagnostics(
    root: Path, data: ManifestData, *, timeout: int = 30, target: str | None = None
) -> list[Diagnostic]:
    diagnostics: list[Diagnostic] = []
    enabled = {adapter.name for adapter in enabled_adapters(data, target=target)}

    if "claude" in enabled:
        diagnostics.extend(
            _run_optional_validator(
                "claude",
                ["claude", "plugin", "validate", str(root)],
                timeout,
            )
        )

    if "codex" in enabled:
        diagnostics.append(
            Diagnostic(
                "warning",
                "codex has no non-mutating plugin validator; structural checks were used",
                "codex",
                code="SATCHEL_HOST_VALIDATOR_UNAVAILABLE",
                target="codex",
            )
        )

    if "copilot" in enabled:
        if shutil.which("copilot"):
            diagnostics.append(
                Diagnostic(
                    "warning",
                    "copilot CLI is installed, but no non-mutating plugin validator is "
                    "documented; structural checks were used",
                    "copilot",
                    code="SATCHEL_HOST_VALIDATOR_UNAVAILABLE",
                    target="copilot",
                )
            )
        else:
            diagnostics.append(
                Diagnostic(
                    "warning",
                    "copilot CLI not found; structural checks were used",
                    "copilot",
                    code="SATCHEL_HOST_CLI_MISSING",
                    target="copilot",
                )
            )

    if "antigravity" in enabled:
        if shutil.which("antigravity") or shutil.which("agy"):
            diagnostics.append(
                Diagnostic(
                    "warning",
                    "antigravity CLI found, but Satchel has no verified non-mutating validator yet",
                    "antigravity",
                    code="SATCHEL_HOST_VALIDATOR_UNAVAILABLE",
                    target="antigravity",
                )
            )
        else:
            diagnostics.append(
                Diagnostic(
                    "warning",
                    "antigravity CLI not found; experimental structural checks were used",
                    "antigravity",
                    code="SATCHEL_HOST_CLI_MISSING",
                    target="antigravity",
                )
            )
    return diagnostics


def _run_optional_validator(name: str, command: list[str], timeout: int) -> list[Diagnostic]:
    if not shutil.which(command[0]):
        return [
            Diagnostic(
                "warning",
                f"{name} validator not found; skipped",
                name,
                code="SATCHEL_HOST_CLI_MISSING",
                target=name,
            )
        ]
    try:
        result = subprocess.run(
            command,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return [
            Diagnostic(
                "error",
                f"{name} validator timed out after {timeout}s",
                name,
                code="SATCHEL_HOST_VALIDATOR_TIMEOUT",
                target=name,
            )
        ]

    output = "\n".join(part for part in (result.stdout.strip(), result.stderr.strip()) if part)
    if result.returncode != 0:
        message = f"{name} validator failed"
        if output:
            message = f"{message}: {output}"
        return [
            Diagnostic(
                "error",
                message,
                name,
                code="SATCHEL_HOST_VALIDATOR_FAILED",
                target=name,
            )
        ]
    return []
