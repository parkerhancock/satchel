# Roadmap

Satchel is ready for public alpha once the first tagged release is published.
The remaining release step is operational: cut a tag, publish the package, and
run host install smoke tests against the released artifact.

## Current Surface

- Neutral `satchel.yaml` source manifest.
- Codex, Claude, GitHub Copilot, and experimental Antigravity target adapters.
- Generated manifest and marketplace outputs.
- Source validation, drift checks, structural output validation, and smoke
  tests.
- JSON Schema and fixture-based conformance tests.

## Near-Term Work

- `satchel pack --target codex|claude|copilot|antigravity`
- `satchel smoke --target codex|claude|copilot|antigravity`
- Host-specific validator plugins as CLIs expose stable non-mutating commands.
- Marketplace patch mode for preserving host-owned metadata.
- Generated documentation from the JSON Schema.

## Possible Integrations

- Optional `plugin-scanner verify` integration.
- More target adapters through the existing adapter interface.
- Richer portability reports for hooks and MCP server behavior.

