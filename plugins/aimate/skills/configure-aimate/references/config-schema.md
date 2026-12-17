# Aimate project configuration schema

This file is the source of truth for `.aimate.json` and `.aimate.local.json`. The machine-readable [JSON Schema](../assets/aimate.schema.json) gives IDE autocomplete and validation. `configure-aimate` writes these files. Aimate skills read them at invocation through [`resolve-config.md`](resolve-config.md).

The files are read only when a skill runs, never on every turn. Do not copy their content into `AGENTS.md`.

## Files and layering

| File | Scope | Version control |
| --- | --- | --- |
| `.aimate.json` | Team policy for the project | Committed |
| `.aimate.local.json` | Personal overrides for one developer | Ignored through `.gitignore` |

Both files live in the project root next to `.mcp.json`. The project root is the Git root when available. Either file may be absent. Both are plain JSON without comments.

Precedence, highest first:

1. Explicit instruction in the current request.
2. Options passed by a caller: a wrapper skill or a pipeline step.
3. `.aimate.local.json`.
4. `.aimate.json`.
5. The skill's documented default.

Merge rules:

- Objects merge key by key.
- Within a slot, `skill`, `steps`, and the string shorthand replace one another. A higher layer that sets any of them replaces the whole selection of the lower layer.
- `options` merge key by key, so a personal file can change one option without restating the skill.
- Arrays, including `steps`, are replaced as a whole and never concatenated.

## Top-level keys

| Key | Required | Purpose |
| --- | --- | --- |
| `$schema` | No | URL of the JSON Schema for IDE support |
| `version` | Yes | Schema version, currently `1`. Increase only for breaking changes |
| `routing` | No | CLI/MCP routes per capability |
| `stages` | No | Skill selection per flow slot, and extra review checks |

Use this `$schema` value:

```text
https://raw.githubusercontent.com/Dawn-Technology/aicelerate/main/plugins/aimate/skills/configure-aimate/assets/aimate.schema.json
```

Unknown top-level keys are preserved and ignored.

## Routing

Each capability has a `preferred` and a `fallback` route. A route is a CLI name, `mcp:<server-name>` for a named project MCP server, or `none`.

```json
{
  "routing": {
    "github": { "preferred": "gh", "fallback": "mcp:github-acme" },
    "gitlab": { "preferred": "glab", "fallback": "none" },
    "jira": { "preferred": "acli", "fallback": "mcp:atlassian-acme" },
    "confluence": { "preferred": "mcp:atlassian-acme", "fallback": "none" },
    "figma": { "preferred": "mcp:figma-acme", "fallback": "none" },
    "sentry": { "preferred": "mcp:sentry-acme", "fallback": "none" },
    "sentry-releases": { "preferred": "sentry-cli", "fallback": "none" },
    "browser": { "preferred": "playwright-cli", "fallback": "mcp:playwright" }
  }
}
```

Supported values follow the tool-routing matrix in [`../SKILL.md`](../SKILL.md#tool-routing). GitLab always uses `glab`. Keep only the capabilities the project uses.

## Stages and slots

The stages follow the Aimate flow in the repository README: SPEC → PLAN → BUILD → REVIEW. Each slot is one activity within a stage.

| Stage | Slot | Default skill | Purpose |
| --- | --- | --- | --- |
| `spec` | `prd` | `aimate:write-prd` | Write the PRD and user stories |
| `spec` | `split` | `aimate:split-spec` | Cut a spec into tickets |
| `plan` | `prepare` | `aimate:prepare-ticket` | Make a ticket ready to build |
| `plan` | `plan` | `aimate:write-plan` | Write an optional task breakdown |
| `plan` | `estimate` | `aimate:estimate-time` | Estimate hours |
| `plan` | `size` | `aimate:estimate-size` | Size in story points |
| `build` | `implement` | `aimate:implement-ticket` | Build a ticket end to end and deliver it |
| `build` | `commit` | `aimate:write-commit-message` | Author and create commits |
| `review` | `code-review` | `aimate:review-pr` | Review a PR/MR |
| `review` | `local` | `aimate:review-local` | Review local changes before a PR/MR exists |
| `review` | `resolve` | `aimate:resolve-pr-feedback` | Resolve review threads |
| `review` | `ci` | `aimate:fix-ci` | Fix a failing pipeline |

`build.commit` applies to every commit, including commits made by other skills.

An omitted slot uses its default. Checks (`asvs-audit`, `wcag-audit`, architecture, `test-pr-*`) and support skills have no slot; they use only `routing`.

### Slot values

```json
{
  "stages": {
    "plan": {
      "size": "none"
    },
    "build": {
      "implement": { "options": { "deliver": "draft-pr" } }
    },
    "review": {
      "code-review": {
        "steps": [
          { "skill": "ios-review" },
          { "skill": "aimate:review-pr", "options": { "after-report": "stop" } }
        ]
      }
    }
  }
}
```

- A string is shorthand for `{ "skill": "..." }`.
- `skill` names any skill available to the host: an Aimate skill, a project skill, or a skill from another plugin. The `aimate:` prefix marks Aimate skills. Matching accepts the name with or without the prefix.
- An object with only `options` keeps the default skill and changes its options.
- `"none"` disables the slot. A skill whose slot is `none` runs only when the user names it explicitly.
- `steps` is a pipeline that runs in order. Each step is a skill name or `{ "skill", "options" }`.
- `options` are honored only by skills that document them. Options for Aimate skills are listed below. Other skills receive them as plain context.
- A slot controls direct invocations. When an Aimate skill calls another Aimate skill as a fixed dependency, such as `implement-ticket` calling `review-local`, the dependency runs without dispatch but still applies its slot `options`.

### Extra review checks

`stages.review.extra-checks` lists skills that add findings to every Aimate code review: `review-pr`, `review-local`, the self-review inside `implement-ticket`, and `review-and-resolve-pr`. Use it for a platform or project review, such as an iOS review, that should run next to the Aimate review rather than replace it.

```json
{
  "stages": {
    "review": {
      "extra-checks": ["ios-review"]
    }
  }
}
```

`code-review` invokes each check on the same scope with `Invoked as review check`, then merges the returned findings into its own list under the [finding standard](../../code-review/SKILL.md#finding-standard). A check that is unavailable is reported as a residual gap; the review continues.

## Options for Aimate skills

Defaults preserve the behavior Aimate had before configuration existed.

| Skill | Option | Values | Default | Effect |
| --- | --- | --- | --- | --- |
| `implement-ticket` | `deliver` | `"pr"`, `"draft-pr"`, `"push"`, `"none"` | `"pr"` | At stage 8, open a PR/MR, open it as draft, only push the branch, or keep the commits on a local branch |
| `write-commit-message` | `confirm` | `true`, `false` | `false` | Show the draft and wait for approval before committing. Ignored when an autonomous skill such as `implement-ticket` commits |
| `review-pr` | `after-report` | `"stop"`, `"post-comments"` | `"stop"` | After the report, wait for a decision or post all findings as inline comments |

Approving a PR/MR or requesting changes always requires an explicit user instruction. No option changes this.

## Example

`.aimate.json` (team):

```json
{
  "$schema": "https://raw.githubusercontent.com/Dawn-Technology/aicelerate/main/plugins/aimate/skills/configure-aimate/assets/aimate.schema.json",
  "version": 1,
  "routing": {
    "github": { "preferred": "gh", "fallback": "mcp:github-acme" }
  },
  "stages": {
    "build": {
      "implement": { "options": { "deliver": "draft-pr" } }
    },
    "review": {
      "extra-checks": ["ios-review"]
    }
  }
}
```

`.aimate.local.json` (personal):

```json
{
  "version": 1,
  "stages": {
    "build": {
      "commit": { "options": { "confirm": true } }
    }
  }
}
```

## Legacy `AGENTS.md` blocks

Before 5.0.0, routing lived in an `aimate:tool-routing` block (or the older `aimate:tool-preferences` block) in `AGENTS.md`. During 5.x, when no configuration file defines `routing`, skills still read that block. `configure-aimate` offers to migrate it into `.aimate.json` and to replace it with the pointer from [`../assets/templates/agents-aimate-pointer.md`](../assets/templates/agents-aimate-pointer.md).
