# Repo-owned agents

How [`implement-ticket`](../SKILL.md) finds the agents a repository defines, and starts them.

## Find them

```bash
# definitions the repo owns, with their frontmatter (find works in every shell, zsh included)
find .claude/agents .github/agents -maxdepth 1 -name '*.md' -print -exec head -20 {} + 2>/dev/null

# instructions that route work to a named agent
grep -rniE 'sub-?agent|\bagents?\b' CLAUDE.md AGENTS.md CONTRIBUTING.md \
  .github/copilot-instructions.md .github/instructions 2>/dev/null
```

`name` and `description` are the routing rule; `model` and `tools` are part of it. Read the body too —
a repo agent usually carries the conventions stage 5 has to follow anyway.

## Start them

| Host | Repo-owned agent definitions | How you dispatch |
| --- | --- | --- |
| Claude Code | `.claude/agents/*.md` (plus `~/.claude/agents/` and plugin agents) | the `Agent` tool, `subagent_type` set to the definition's `name` |
| GitHub Copilot CLI | `.github/agents/*.agent.md` (loaded as trusted config for the session directory and any `--add-dir`) | the CLI's subagent tool (`runSubagent`), or `copilot --agent <name>` for a whole session |

Both formats are Markdown with YAML frontmatter — `name`, `description`, and often `model` and `tools`.

**The repo's own agents come first.** A definition checked into the repo is
an instruction: where the repo routes a kind of work — migrations, frontend, tests, review — to a named
agent, use that agent, with the `model` and `tools` its definition specifies. Repo-owned definitions
outrank your user-level agents, which outrank a generic explorer or reviewer; where the repo names
none, generic is fine. If a mandated agent is missing or unusable, do the work yourself and name it in
the stage 10 report.
