---
name: summarize-project-ios
description: Use when the user asks for an overview of an iOS project, for example when joining or taking over a project or estimating work. Read-only static summary with an onboarding part (what the app is, structure, how to get it running, gotchas) and an assessment part (risks, debt, complexity hotspots).
metadata:
  author: "Dawn Technology"
  version: 0.2.5
  role: "project-summary"
  writes_source: "false"
  external_dependencies: "none"
  uses: "aimate (review-architecture's hotspots.py), when installed"
allowed-tools:
  - Bash(xcrun python3 */review-architecture/scripts/hotspots.py *)
  - Bash(xcrun python3 */review-architecture-ios/scripts/ios_platform.py *)
  - Bash(git log *)
  - Bash(git ls-files *)
---

# Summarize Project iOS

Give a developer joining the project, and a tech lead assessing it, an accurate picture of it in one report. This skill is read-only and static: it never edits files, changes git state, builds, or runs the app; it runs only read-only scripts. It is a summary, not a review: it names the key points with evidence and points to specialist skills for depth.

## Policy

Always read [`../ios-standards/references/precedence.md`](../ios-standards/references/precedence.md). Read [`../ios-standards/references/architecture.md`](../ios-standards/references/architecture.md) to name the architecture.

In Claude Code, `<skill-dir>` below is `${CLAUDE_SKILL_DIR}`: use that absolute path as written, and run each script as its own command (no `cd`, variables, or pipes), so the pre-approved commands match.

## Workflow

### 1. Read What the Team Wrote

Check project instructions as `precedence.md` describes, and always read the README and other docs. Follow symlinks and report broken ones. Treat documents as claims: compare every concrete value they state (Xcode version, simulators, deployment targets, script names, commands, architecture) with the project in step 3.

### 2. Map the Project

From project files, record: what the app does; targets and extensions; platforms and deployment targets; architecture; modules and local packages; key dependencies and their pinning; environments and backends per configuration and scheme; code generation; test targets, frameworks, and plans; CI and release setup. Count size from `git ls-files`, separating generated code.

### 3. Check the Gotchas

Run each check and record the result with evidence, even when nothing is found:

| Check | How |
| --- | --- |
| Instruction drift | Every value from step 1 against the project and this machine (`xcodebuild -version`, project settings, scripts on disk; `xcrun simctl list runtimes` only when instructions or scripts name a simulator device or runtime version). |
| Broken links | Tracked symlinks (`git ls-files -s`, mode `120000`) whose target does not exist, including symlinked instruction or skill files. |
| Private access | Package and submodule URLs (`Package.swift`, `Package.resolved`, `.gitmodules`) over SSH or private hosts, and the access a newcomer needs. |
| Files that must come from elsewhere | Referenced files that are gitignored, empty, or written by CI or setup scripts (xcconfig, `.env`, plist keys, secrets), and how a developer gets them. |
| Required tools | Setup scripts, Brewfile, Mintfile, Gemfile, Git LFS, submodules, JDK or other toolchains, plugins and macros that need trust. |
| Backends per configuration | Which server each scheme and configuration uses, especially Debug builds on production. |
| Scheme surprises | Archive, test, and run configurations per shared scheme; test targets in no plan; commented-out targets. |
| Lockfile consistency | `xcrun python3 <skill-dir>/../review-architecture-ios/scripts/ios_platform.py --repo <repo>`: its resolved drift and branch pins, and which `Package.resolved` the app build uses. |
| Generated code | What is generated, by which script, and whether CI checks it is up to date. |
| Dead platforms and targets | Targets, platforms, or test plans that cannot build or are unmaintained. |

### 4. Find the Hotspots

Find `aimate`'s `review-architecture/scripts/hotspots.py` in the folder the host shows when `aimate:review-architecture` (or `review-architecture`) is loaded, or in the aimate plugin next to this plugin. Run it over the last six months: `xcrun python3 <review-architecture-dir>/scripts/hotspots.py --repo <repo> --months 6`. Drop generated and copied files from its ranking (`Generated`, `GeneratedSources`, `*.generated.swift`, OpenAPI output, `.xcstrings`, `.json`/`.yml` specs, vendored files) and name what you dropped. Count recent fix commits per top file (`git log --since=<window start> --no-merges -i -E --grep='(^|[^a-z])(fix|bug|crash)' --name-only --format=`; these are commits, not the merged changes `hotspots.py` counts) and TODO and FIXME clusters in them. Name the three to five areas most likely to regress when changed, and why.

When the script is not there, say so and rank files by changes in the six months before HEAD's commit date (`git log -1 --format=%cs`, then `git log --since=<that date minus 6 months> --no-merges --name-only --format=`) together with their size.

### 5. Assess

Pick the most important risks and debt for a tech lead, at most ten, each with impact (High, Medium, Low), evidence, and whether it is verified in files or inferred (a behavior bug read in code but not reproduced is inferred). Do not audit security or localization in depth: when signs point there, add one line recommending `security-audit-ios` or `fix-localization-ios`, and recommend `test-ios` when the test setup is unclear. Report knowledge concentration as counts and shares, without naming individuals: non-merge commits in the hot spot window per author email, giving the top share and the number of authors.

### 6. Report

Return a chat report with two parts:

**Onboarding**

- `Sources`: instruction files read, project-local skills found and whether used, and other docs read.
- `What it is`: one paragraph.
- `Structure`: targets, modules, architecture, and where to start reading.
- `Getting it running`: numbered steps from a fresh clone to a running app and tests, with the access, files, and tools from step 3.
- `Gotchas`: the key items from step 3, at most ten, each with evidence.

**Assessment**

- `Strengths`: a few lines.
- `Hotspots`: from step 4.
- `Risks and debt`: from step 5.
- `Recommended next steps`: ordered, including which specialist skills to run.
- `Checked`: every step 3 check with its result, including those without findings.
- `Not checked`: anything that needs a build, run, server, or access the session did not have.

In every section, mark each claim that is not read directly from a file or command output as inferred.
