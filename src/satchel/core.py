from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


class SatchelError(Exception):
    """Raised when a package cannot be processed safely."""


@dataclass(frozen=True)
class Diagnostic:
    severity: str
    message: str
    path: str | None = None

    def format(self) -> str:
        prefix = f"{self.severity}: "
        if self.path:
            return f"{prefix}{self.path}: {self.message}"
        return f"{prefix}{self.message}"


@dataclass(frozen=True)
class GeneratedFile:
    target: str
    path: Path
    content: str | bytes


@dataclass(frozen=True)
class PortabilityFinding:
    target: str
    component: str
    status: str
    detail: str


ManifestData = dict[str, Any]
