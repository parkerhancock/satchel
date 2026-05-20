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
  agents:
    path: ./agents
  rules:
    path: ./rules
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
different source object conventions. Antigravity marketplace behavior is not
enabled yet; use it as an experimental local package output until host
validation is wired in.
