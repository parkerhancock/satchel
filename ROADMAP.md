# Roadmap

Satchel is public alpha software. The roadmap prioritizes correctness,
validation, and developer ergonomics before adding many more targets.

## Current Surface

- Neutral `satchel.yaml` source manifest.
- Codex, Claude, GitHub Copilot, and experimental Antigravity target adapters.
- Generated manifest and marketplace outputs.
- Source validation, drift checks, structural output validation, and smoke
  tests.
- JSON Schema and fixture-based conformance tests.
- `satchel --version` and `satchel check --json` for automation.
- On-demand release smoke workflow for PyPI and GitHub-tag installs.
- Marketplace installability docs and `satchel check --release`.
- Target-scoped smoke tests and package archives.
- Marketplace patch mode for preserving host-owned metadata.
- Generated schema reference docs from the JSON Schema.

## Near-Term Work

- Host-specific validator plugins as CLIs expose stable non-mutating commands.

## Possible Integrations

- Optional `plugin-scanner verify` integration.
- More target adapters through the existing adapter interface.
- Richer portability reports for hooks and MCP server behavior.
