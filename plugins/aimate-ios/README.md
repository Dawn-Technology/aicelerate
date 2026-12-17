# aimate-ios

Native iOS skills for Swift projects, as an add-on to `aimate`. `review-ios`, `review-architecture-ios`, and `security-audit-ios` are layers: they run `aimate`'s review or audit and add iOS depth to it, instead of keeping their own copy.

## Status

Version 0.1 requires `aimate`; every skill was tested on real projects. Most skills are read-only. `fix-localization-ios` and `raise-minimum-ios` first present a plan, and change files only after the developer confirms, on a new branch, without committing.

## Install

Install both from the `aicelerate` marketplace; the layered skills stop with a message when `aimate` is missing. Teams without iOS apps install only `aimate`.

```bash
# Claude Code
claude plugin install aimate@aicelerate
claude plugin install aimate-ios@aicelerate

# GitHub Copilot CLI
copilot plugin install aimate@aicelerate
copilot plugin install aimate-ios@aicelerate
```

### Other hosts

OpenCode reads the same `SKILL.md` files; add this plugin's skills directory to its configuration and restart it:

```json
{
  "$schema": "https://opencode.ai/config.json",
  "skills": {
    "paths": ["/absolute/path/to/aicelerate/plugins/aimate-ios/skills"]
  }
}
```

For Codex and other Agent Skills hosts, install or symlink the skill folders into the host's skills directory. Keep the complete `aimate-ios/skills` tree together so relative references resolve.

## Skills

| Skill | Use it to | Changes |
| --- | --- | --- |
| `review-ios` | Review a pull request or local changes: `aimate`'s review plus iOS checks, build, and tests | Nothing (comments only when asked) |
| `test-ios` | Run the tests affected by a change, or named tests, on a simulator | Nothing |
| `review-architecture-ios` | Review architecture and design quality: `aimate`'s `review-architecture` plus Swift module and platform checks | One report file in `docs/` |
| `summarize-project-ios` | Get an overview, gotchas, and risks of a project | Nothing |
| `security-audit-ios` | Audit a whole project for security problems: `aimate`'s ASVS audit plus OWASP MASVS | Two report files in `docs/` |
| `accessibility-audit-ios` | Validate a whole app's accessibility against WCAG 2.2 A and AA, with Appt code samples | One report file in `docs/`; a temporary UI test only after confirmation |
| `fix-localization-ios` | Find and fix localization problems | Code and string catalogs, after confirmation |
| `raise-minimum-ios` | Raise the minimum iOS version and remove code for older versions | Code and project files, after confirmation |
| `ios-standards` | Shared company iOS policy the other skills read | — |

Ask for a skill by name, for example "run security-audit-ios on this project". In Claude Code you can also use `/aimate-ios:<skill>`.

### `review-ios`

Generic `aimate` review skills never call `review-ios`, so teams that do not build iOS apps are unaffected. To route a project's reviews through it, add this block to the project's `AGENTS.md` (ideally in the company iOS template):

```markdown
<!-- aimate-ios:start -->
## aimate-ios

- Architecture: TCA <!-- or: MVVM + Coordinators -->
- When a review includes Swift or Xcode project files, run it through `review-ios` from `aimate-ios`, which runs the generic review with iOS depth added.
<!-- aimate-ios:end -->
```

## Xcode Tools

The skills build and test through Xcode 27's MCP tools when Xcode is running, and fall back to `xcodebuild` otherwise. Add `xcrun mcpbridge` as a stdio MCP server in your agent host, for example:

```bash
claude mcp add xcode -- xcrun mcpbridge
```

Xcode may ask you to allow the agent's connection. The skills never use Xcode MCP's file-editing tools.

## Optional Capability Providers

Optional third-party skills can add review depth; see [`capability-providers.md`](skills/ios-standards/references/capability-providers.md). Their absence never prevents a review. Project policy in `AGENTS.md` and the actual Xcode settings outrank company defaults.

## Scope

V1 excludes signing changes, provisioning, certificates, archives, TestFlight, App Store Connect, release automation, physical devices, and incidental architecture migrations. No skill commits or pushes; reviewing and committing changes stays with the developer.
