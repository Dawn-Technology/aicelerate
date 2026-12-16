---
name: configure-mcp
description: "[DEPRECATED] Old name of the Aimate setup wizard, kept as a redirect. Invoke only when configure-mcp is typed by name."
metadata:
  author: "Janne de Vos <janne.de.vos@dawn.tech>"
  version: 2.0.0
  dependencies:
    - configure-aimate
---

> [!WARNING]
> `configure-mcp` is renamed to `configure-aimate`. This name still works and hands over to `configure-aimate`, but it will be removed in a future major release. Update any prompt, agent definition, or project instruction that names it.

# Configure MCP (deprecated)

This skill only keeps the old name working. All behaviour lives in [`configure-aimate`](../configure-aimate/SKILL.md).

1. **Tell the user first**, before any other work: "`configure-mcp` is now `configure-aimate`. Running `configure-aimate` for you — please use the new name from now on." Say this every time the skill runs.
2. **Run `configure-aimate`** with the same request. Follow it exactly as if the user had called it by name.
