# Satchel Workflows

## Add Satchel To A Plugin Repo

1. Create `satchel.yaml`.
2. Put shared skills under `skills/<name>/SKILL.md`.
3. Configure `targets.codex` and `targets.claude`.
4. Run `satchel generate .`.
5. Run `satchel check .`.
6. Validate with host tools when available.

## Make A Repo Recursive

For a repo that is itself a plugin:

1. Add `satchel.yaml` at the repo root.
2. Add `skills/<repo-name>/SKILL.md`.
3. Configure generated manifests and marketplace paths.
4. Generate outputs with `satchel generate .`.
5. Add a regression test that `stale_outputs(build_outputs(...))` is empty.

## Before Release

- Run lint and tests.
- Run `satchel check .`.
- Run `claude plugin validate .` when Claude Code is installed.
- Confirm the Codex marketplace path and source type match the intended install
  flow.
