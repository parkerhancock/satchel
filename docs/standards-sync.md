# Standards Sync

Satchel watches upstream host plugin documentation so adapter drift is visible
before it becomes a release problem.

The source registry lives in `standards/sources.yaml`. It tracks official
documentation pages for Codex, Claude Code, GitHub Copilot CLI, and
Antigravity, plus optional non-mutating CLI help probes.

Run the watch locally:

```bash
uv run satchel standards check .
```

Update snapshots after intentionally accepting upstream changes:

```bash
uv run satchel standards check . --update
```

Run optional local CLI probes:

```bash
uv run satchel standards check . --include-commands
```

Exit codes:

| Code | Meaning |
| --- | --- |
| `0` | All checked sources match committed snapshots. |
| `1` | A required source could not be fetched. |
| `2` | One or more sources are new or changed. |

The scheduled `Standards Watch` workflow runs weekly and on demand. When it
detects a changed source, it updates snapshots in the workflow workspace and
opens or comments on a `standards-watch` issue with the machine-readable report.
The workflow does not commit changes automatically. A maintainer should review
the upstream diff, update Satchel adapters or docs if needed, run validation,
and commit the refreshed snapshots.

Snapshots intentionally store hashes and source metadata, not full upstream
documentation. This keeps the repository small and avoids copying substantial
third-party docs into Satchel.
