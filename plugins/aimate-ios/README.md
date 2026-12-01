# aimate-ios

Native iOS specialist skills for Swift projects, as an add-on to `aimate`. The review skills (`review-ios`, `review-architecture-ios`) are layers on top of `aimate`'s review skills: they run the generic review and add iOS depth to it, instead of keeping their own copy. The audit skills return findings in the output format of `aimate`'s `code-review`. The plugin keeps company policy small, uses native Xcode tooling first, and composes a few optional third-party skills where they add depth.

## Status

Version 0.1 is added as a stack of pull requests, one group of skills at a time. This README lists the skills added so far; the last pull request in the stack completes it.

## Install

Install `aimate` and `aimate-ios` from the `aicelerate` marketplace: `aimate-ios` requires `aimate`, and its review skills stop with a message when `aimate` is missing. Other departments can continue installing only `aimate`.

```bash
# Claude Code
claude plugin install aimate@aicelerate
claude plugin install aimate-ios@aicelerate

# GitHub Copilot CLI
copilot plugin install aimate@aicelerate
copilot plugin install aimate-ios@aicelerate
```

### OpenCode

OpenCode reads the same portable `SKILL.md` files. Add this plugin's skills directory to the project or global configuration:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "skills": {
    "paths": ["/absolute/path/to/aicelerate/plugins/aimate-ios/skills"]
  }
}
```

OpenCode loads configuration at startup; restart it after changing the path or skill files.

Alternatively, install or symlink the skill folders into `.opencode/skills/`, `~/.config/opencode/skills/`, or a shared `.agents/skills/` directory.

### Codex and other Agent Skills hosts

Install or symlink the individual skill folders into the host's Agent Skills directory. The user-facing skills use standard `SKILL.md` frontmatter and do not depend on Claude-specific hooks. Keep the complete `aimate-ios/skills` tree together so relative references resolve.

## Skills

| Skill | Use it to | Changes |
| --- | --- | --- |
| `review-architecture-ios` | Review architecture and design quality, with a refactoring roadmap | One report file in `docs/` |

Ask for a skill by name. In Claude Code you can also use `/aimate-ios:<skill>`.

### `review-architecture-ios`

iOS layer on top of `aimate`'s `review-architecture`, which it loads by skill name (it stops with a message when `aimate` is missing): the same churn-first method, severities, roadmap, and report in `docs/`, with what the generic version cannot do for iOS. Two bundled scripts read the Swift module graph (package targets, declared dependencies, actual imports, app target links) and iOS platform health (deployment targets, Swift language settings, branch-pinned packages, `Package.resolved` drift, availability code) without writing to the repo. iOS rules cover TCA and MVVM + Coordinators layer mapping and signals such as hand-written `Equatable` that hides state from `TestStore`, side effects outside dependencies, and feature flags read in views. Uses `aimate`'s scripts and report template when `aimate` is installed and a condensed method otherwise. All scripts run with `xcrun python3`, the Python 3.9 that Xcode ships, so nothing extra needs installing. Writes one untracked report file; never edits source.

Ask for it by name, for example "run review-architecture-ios on this project".

### `ios-standards`

Internal company-policy foundation used by the user-facing iOS skills. It is not a replacement for official Apple or maintained community guidance.

## Xcode Tools

The skills work through Xcode itself, and need Xcode 27 or later running. They use Xcode's built-in MCP tools for builds, tests, compiler diagnostics, previews, and documentation search. To operate the app on a simulator, for example to reproduce a QA ticket, ask the agent in Xcode 27 directly; no plugin skill is needed. When the project is not open yet, the skills open it in Xcode, and they switch the scheme, test plan, or run destination back when they changed it. Without Xcode they fall back to `xcodebuild` for builds and tests. Add `xcrun mcpbridge` as a stdio MCP server in your agent host, for example:

```bash
claude mcp add xcode -- xcrun mcpbridge
```

Xcode may ask you to allow the agent's connection. The skills use Xcode MCP only to read, build, test, and search documentation, never its file-editing tools; the skills that change code edit files directly on their own branch after the developer confirms.

## Optional Capability Providers

See the [`capability providers` reference](skills/ios-standards/references/capability-providers.md). Optional providers add review depth; their absence never prevents static review.

Projects should record approved providers and project-specific architecture or toolchain rules in `AGENTS.md`. Explicit project policy and actual Xcode settings outrank company defaults.

## Scope

V1 excludes signing changes, provisioning, certificates, archives, TestFlight, App Store Connect, release automation, physical devices, and incidental architecture migrations. No skill commits or pushes; reviewing and committing changes stays with the developer.
