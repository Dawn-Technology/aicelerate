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
| `review-ios` | Review a pull request or local changes with `aimate`'s review, plus iOS depth | Nothing (comments only when asked) |
| `test-ios` | Run the tests affected by a change, or named tests, on a simulator | Nothing |
| `review-architecture-ios` | Review architecture and design quality, with a refactoring roadmap | One report file in `docs/` |

Ask for a skill by name. In Claude Code you can also use `/aimate-ios:<skill>`.

### `review-ios`

Review of Swift and native iOS changes as a layer on top of `aimate`. It runs `aimate`'s `review-pr` (for a pull or merge request) or `review-local` (for local changes), which review through `code-review`, and adds iOS depth to that same review: the project's iOS baseline (deployment target, frameworks, architecture), the iOS checks for each module the change touches (Swift, concurrency, SwiftUI, UIKit, accessibility, localization, security, compatibility, tests), the company `ios-standards`, and a build and test run through Xcode. It passes these to `code-review` as its `review_baseline`, `focus_areas`, and `constraints`, so there is one review with one set of findings, severities, and comments, and fixes to `aimate`'s review apply to iOS reviews automatically.

Generic `aimate` review skills never call `review-ios`, so teams that do not build iOS apps are unaffected. Run it in one of two ways:

- **Manually**: ask for an iOS review, for example "run review-ios on this branch".
- **Per project**: add this block to the project's `AGENTS.md`, ideally in the company iOS template so new projects get it automatically.

```markdown
<!-- aimate-ios:start -->
## aimate-ios

- Architecture: TCA <!-- or: MVVM + Coordinators -->
- When a review includes Swift or Xcode project files, run it through `review-ios` from `aimate-ios`, which runs the generic review with iOS depth added.
<!-- aimate-ios:end -->
```

### `test-ios`

Builds and runs tests on a simulator and reports what ran: the tests affected by a change, a named test, class, target, or test plan, or the full suite. It uses the project's own build and test commands first, then Xcode MCP or `xcodebuild`. When no test covers a change, it says so and builds the affected scheme instead. It never edits source or test files and never fixes failing tests.

Ask for it by name, for example "run test-ios for the tests affected by my last commit".

### `review-architecture-ios`

iOS layer on top of `aimate`'s `review-architecture`, which it loads by skill name (it stops with a message when `aimate` is missing): the same churn-first method, severities, roadmap, and report in `docs/`, with what the generic version cannot do for iOS. Two bundled scripts read the Swift module graph (package targets, declared dependencies, actual imports, app target links) and iOS platform health (deployment targets, Swift language settings, branch-pinned packages, `Package.resolved` drift, availability code) without writing to the repo. iOS rules cover TCA and MVVM + Coordinators layer mapping and signals such as hand-written `Equatable` that hides state from `TestStore`, side effects outside dependencies, and feature flags read in views. Uses `aimate`'s `hotspots.py` and report template; it keeps no copy of the generic method. All scripts run with `xcrun python3`, the Python 3.9 that Xcode ships, so nothing extra needs installing. Writes one untracked report file; never edits source.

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
