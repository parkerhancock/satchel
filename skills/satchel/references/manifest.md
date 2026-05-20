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
different source object conventions. Keep Antigravity marked experimental until
the generated package has been tested against the current host.

Prefer `docs/schema.md` for the complete human-readable schema and
`schemas/satchel.schema.json` for editor integration.
