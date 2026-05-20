# Satchel Manifest Reference

Use `satchel.yaml` as the package source of truth. The schema is `satchel/v0`.

Required root fields:

- `name`: lowercase kebab-case package name.
- `version`: package version.
- `description`: short package description.

Common optional fields:

- `author`
- `homepage`
- `repository`
- `license`
- `keywords`

Components are declared under `components` and must point to relative paths
inside the package root. Supported components are `skills`, `mcp`, `hooks`,
`agents`, `commands`, `lsp`, `rules`, and `apps`.

Targets live under `targets`. The current adapters are `codex`, `claude`,
`copilot`, and experimental `antigravity`.

Codex output:

```yaml
targets:
  codex:
    enabled: true
    manifest: ./.codex-plugin/plugin.json
    marketplace:
      path: ./.agents/plugins/marketplace.json
      patch: true
    interface:
      displayName: My Plugin
```

Claude output:

```yaml
targets:
  claude:
    enabled: true
    manifest: ./.claude-plugin/plugin.json
    marketplace:
      path: ./.claude-plugin/marketplace.json
      patch: true
    displayName: My Plugin
```

Copilot output:

```yaml
targets:
  copilot:
    enabled: true
    manifest: ./.github/plugin/plugin.json
    marketplace:
      path: ./.github/plugin/marketplace.json
      patch: true
```

Experimental Antigravity output:

```yaml
targets:
  antigravity:
    enabled: false
    experimental: true
    output: ./.agents/plugins/my-plugin
```

Marketplace `source` values are target-specific. Codex, Claude, and Copilot use
different source object conventions. Use `marketplace.patch: true` only when an
existing marketplace file contains host-owned metadata that should survive
generation. Keep Antigravity marked experimental until the generated package has
been tested against the current host.

Prefer `docs/schema.md` for the human guide, `docs/schema-reference.md` for the
generated field reference, and `schemas/satchel.schema.json` for editor
integration.
