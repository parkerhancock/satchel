# Satchel Manifest

`satchel.yaml` is the source of truth for generated plugin files.

## Required Fields

- `schema`: currently `satchel/v0`.
- `name`: kebab-case plugin name.
- `version`: package version.
- `description`: shared package description.

## Components

```yaml
components:
  skills:
    path: ./skills
  mcp:
    path: ./.mcp.json
  hooks:
    path: ./hooks/hooks.json
```

Component paths must stay inside the package root.

## Targets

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

Marketplace `source` values are target-specific. Codex supports local and
Git-backed sources. Claude supports GitHub, git URL, remote marketplace URL, and
local marketplace sources.
