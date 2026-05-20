# Changelog

All notable changes to Satchel are tracked here.

## Unreleased

- Added `satchel standards check`, a standards source registry, baseline
  snapshots, and a scheduled Standards Watch workflow for upstream host docs.
- Added a maintainer-gated Claude Code workflow that can draft PRs from
  standards-watch issues.

## 0.2.0 - 2026-05-20

- Added `satchel --version`.
- Added `satchel check --json` with machine-readable diagnostics and stable
  diagnostic codes.
- Added release smoke workflow support for PyPI and GitHub-tag installs.
- Added public install badges and PyPI-first quick start docs.
- Added marketplace installability docs and `satchel check --release`.
- Added release diagnostics for missing or local-only marketplace sources.
- Added `satchel smoke --target` and `satchel pack --target` for target-scoped
  validation and archive builds.
- Added marketplace patch mode with preservation of host-owned marketplace
  metadata.
- Added generated schema reference docs from `schemas/satchel.schema.json`.
- Added a host validator plugin registry for non-mutating CLI validators and
  structural fallback checks.
- Hardened CI and publish workflows with release checks, host-aware smoke
  tests, schema-doc checks, and target archive builds.

## 0.1.0 - 2026-05-20

- Initial public alpha release.
- Added `satchel.yaml` source manifests.
- Added Codex, Claude, GitHub Copilot, and experimental Antigravity target
  adapters.
- Added generation, drift checks, structural validation, and clean-copy smoke
  tests.
- Added fixture suite, JSON Schema, CI, release workflow, and release-auditor
  demo.
