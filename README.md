<p align="center">
  <img src="assets/logo.svg" alt="Satchel logo" width="112" />
</p>

<p align="center">
  <img src="assets/cover.svg" alt="Satchel builds Codex and Claude plugin manifests from one satchel.yaml source package" width="760" />
</p>

<h1 align="center">Satchel</h1>

<p align="center">
  <strong>Satchel lets agent plugin authors build Codex and Claude extensions from one source package.</strong>
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> |
  <a href="#features">Features</a> |
  <a href="#usage">Usage</a> |
  <a href="#launch-readiness">Launch Readiness</a>
</p>

> Status: early alpha. Satchel can generate and check Codex and Claude plugin
> manifests and marketplace files today. Host install smoke tests and release
> packaging are still needed before public launch.

## Why Satchel

Codex and Claude plugins share useful building blocks: skills, `SKILL.md`
metadata, supporting files, and MCP configuration. Their manifests and
marketplace catalogs are different enough that dual-target plugin repos can
drift.

Satchel makes `satchel.yaml` the source of truth. Authors edit one portable
package, then generate host-specific files and fail CI when generated outputs
are stale.

## Quick Start

```bash
git clone https://github.com/parkerhancock/satchel.git
cd satchel
uv run satchel init my-plugin
uv run satchel generate my-plugin
uv run satchel check my-plugin
```

The generated files live at:

```text
my-plugin/.codex-plugin/plugin.json
my-plugin/.claude-plugin/plugin.json
```

## Plugin Install

Satchel is packaged with Satchel. The repository root contains `satchel.yaml`,
the generated host manifests, generated marketplace files, and a shared
`skills/satchel/SKILL.md`.

Claude Code:

```bash
claude plugin marketplace add parkerhancock/satchel
claude plugin install satchel@satchel-marketplace
```

Codex:

```bash
codex plugin marketplace add parkerhancock/satchel
```

Then restart Codex, open the plugin directory, choose the Satchel marketplace,
and install the Satchel plugin. Codex can also read the generated repo
marketplace at `.agents/plugins/marketplace.json`, which points back to the
Git-backed Satchel plugin source.

## Features

| Feature | What it does |
| --- | --- |
| **Neutral manifest** | Reads `satchel.yaml` as the package source of truth. |
| **Dual generation** | Emits deterministic Codex and Claude plugin manifests. |
| **Drift checks** | Fails when generated manifests are missing or stale. |
| **Path safety** | Rejects component and output paths that escape the package root. |
| **Skill validation** | Checks each skill directory for `SKILL.md`, `name`, and `description`. |
| **Portability report** | Summarizes target support and shared components. |

## Usage

Create a package:

```bash
uv run satchel init my-plugin
```

Generate host manifests:

```bash
uv run satchel generate my-plugin
```

Check source validity and generated-file drift:

```bash
uv run satchel check my-plugin
```

Print a portability report:

```bash
uv run satchel report my-plugin
```

## Manifest

Minimal `satchel.yaml`:

```yaml
schema: satchel/v0
name: my-plugin
version: 0.1.0
description: Shared agent extension.
author:
  name: Your Team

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
      displayName: My Plugin
      shortDescription: Shared agent extension.
      category: Productivity
      capabilities:
        - Read

  claude:
    enabled: true
    manifest: ./.claude-plugin/plugin.json
    displayName: My Plugin
```

## Output Model

| Source | Codex output | Claude output |
| --- | --- | --- |
| `name`, `version`, `description` | `.codex-plugin/plugin.json` | `.claude-plugin/plugin.json` |
| `components.skills.path` | `skills` field | `skills` field |
| `components.mcp.path` | `mcpServers` field | planned validation only |
| `targets.codex.interface` | `interface` object | not emitted |
| `targets.claude.displayName` | not emitted | `displayName` |
| `targets.codex.marketplace` | `.agents/plugins/marketplace.json` | not emitted |
| `targets.claude.marketplace` | not emitted | `.claude-plugin/marketplace.json` |

Generated manifests should be treated as build outputs. Edit `satchel.yaml`
instead.

## Commands

| Command | Purpose |
| --- | --- |
| `satchel init <path>` | Create a minimal package with `satchel.yaml` and one skill. |
| `satchel generate <path>` | Generate enabled host manifests. |
| `satchel check <path>` | Validate source and fail on stale generated files. |
| `satchel report <path>` | Print a simple portability report. |

## Launch Readiness

Satchel should not be announced publicly until these are done:

- **Install smoke tests**: test the generated Claude and Codex marketplace flows
  in clean host environments.
- **Host validation adapters**: expose `claude plugin validate` through
  `satchel check` when available and add a Codex structural validator for
  generated plugin packages.
- **CI workflow**: add a GitHub Action that runs lint, tests, `satchel check`,
  and optional host validators.
- **Public packaging**: add release metadata, publish to PyPI, and document
  `pipx install satchel` or `uv tool install satchel`.
- **Project hygiene**: add `CONTRIBUTING.md`, issue templates, and a small
  roadmap.
- **Schema documentation**: document every `satchel.yaml` field, default, and
  portability rule.
- **Fixture suite**: add `skills-only`, `skills-and-mcp`, `claude-rich`,
  `codex-rich`, and `unsupported-mixed` conformance fixtures.
- **Security policy**: document that Satchel parses packages without executing
  package code, define symlink behavior, and keep path traversal tests.
- **Real demo**: ship one non-trivial dual-target plugin beyond Satchel itself.

Good follow-up work after launch:

- generated marketplace patch mode
- `satchel pack --target codex|claude`
- `satchel smoke --target codex|claude`
- optional `plugin-scanner verify` integration
- JSON Schema for `satchel.yaml`
- generated docs for portability reports

## Development

```bash
uv run ruff check .
uv run pytest
uv run satchel report examples/basic
```

## License

Satchel is released under the [MIT License](LICENSE).
