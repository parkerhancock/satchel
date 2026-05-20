from __future__ import annotations

from satchel.core import ManifestData
from satchel.targets.antigravity import AntigravityAdapter
from satchel.targets.base import TargetAdapter
from satchel.targets.claude import ClaudeAdapter
from satchel.targets.codex import CodexAdapter
from satchel.targets.copilot import CopilotAdapter

_ADAPTERS: tuple[TargetAdapter, ...] = (
    CodexAdapter(),
    ClaudeAdapter(),
    CopilotAdapter(),
    AntigravityAdapter(),
)


def all_adapters() -> tuple[TargetAdapter, ...]:
    return _ADAPTERS


def enabled_adapters(data: ManifestData) -> list[TargetAdapter]:
    return [adapter for adapter in _ADAPTERS if adapter.enabled(data)]
