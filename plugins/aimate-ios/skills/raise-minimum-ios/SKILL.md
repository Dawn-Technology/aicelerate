---
name: raise-minimum-ios
description: Use when the user wants to raise an iOS app's minimum deployment target (for example from iOS 16 to 18) and clean up code that only existed for the older versions. Scans first and presents a plan; changes code only after the developer confirms, on a new branch, without committing.
metadata:
  author: "Dawn Technology"
  version: 0.1.6
  role: "deployment-target-upgrade"
  writes_source: "true"
  external_dependencies: "optional"
allowed-tools:
  - Bash(xcrun python3 ${CLAUDE_SKILL_DIR}/scripts/availability.py *)
  - Bash(xcrun python3 ${CLAUDE_SKILL_DIR}/../review-architecture-ios/scripts/ios_platform.py *)
---

# Raise Minimum iOS

Raise the minimum iOS version and remove what only existed for older versions: always-true availability checks, backport wrappers, and backport packages. Three phases: scan, plan with confirmation, execute. Never change a file before the developer confirms the plan.

## Policy

Always read:

- [`../ios-standards/references/precedence.md`](../ios-standards/references/precedence.md)
- [`../ios-standards/references/tooling.md`](../ios-standards/references/tooling.md) for build and test routes, DerivedData, and package flags.
- [`../ios-standards/references/architecture.md`](../ios-standards/references/architecture.md), so cleanup follows the architecture.
- [`../ios-standards/references/change-workflow.md`](../ios-standards/references/change-workflow.md) for the plan, the execution, and the report.

Read [`../ios-standards/references/tca.md`](../ios-standards/references/tca.md) when the project uses TCA, and [`../ios-standards/references/apple-docs.md`](../ios-standards/references/apple-docs.md) before claiming an API is available or deprecated at a version.

Run scripts as `xcrun python3 <skill-dir>/...` (in Claude Code, `<skill-dir>` is `${CLAUDE_SKILL_DIR}`), one command per call, with no `cd`, variables, or pipes, so the pre-approved commands match.

## Phase 1: Scan (read-only)

Check project instructions as `precedence.md` describes. Then collect, with evidence:

1. **Minimums**: every Xcode target and package with its iOS minimum, from `xcrun python3 <skill-dir>/../review-architecture-ios/scripts/ios_platform.py --repo <repo>` (use only its minimum lines, not its dead checks for other platforms or lockfile drift). Mark which will be raised, including the project-level default when an iOS target inherits it or it equals the old minimum. Note each `Package.swift` tools version: a `.vNN` case newer than the tools version knows fails to build (`.v18` needs swift-tools-version 6.0), so use the string form `.iOS("18.0")` there; changing the tools version is not part of the step and needs approval. Count only targets that build for iOS (`SDKROOT` `iphoneos` or `iphoneos` in `SUPPORTED_PLATFORMS`); an inherited `IPHONEOS_DEPLOYMENT_TARGET` on a tvOS, watchOS, or macOS target is not a step. Targets already above the new minimum, and other platforms, stay unchanged unless the user asks.
2. **Availability checks**: run `xcrun python3 <skill-dir>/scripts/availability.py --repo <repo> --min iOS=<new>`, adding `--min` for other platforms only when raised too. Group results into always-true, always-false, backport candidates, review, and still needed.
3. **Backports**: modules, files, and wrappers that exist only for older iOS (a `Backport` module, `.backport.` modifiers, wrappers marked `deprecated:` at or below the new minimum), with the system API each maps to.
4. **Backport packages**: packages that become unused or only pass through to the system at the new minimum on every platform that the targets using the package build for (for example `navigation-stack-backport`, or `SwiftUIIntrospect` calls for old versions). When another platform of the package (tvOS, watchOS) still needs it, list it under Follow-ups with the blocking platform.
5. **Required migrations**: changes the build forces at the new minimum. Known cases:

   | From | Forced when the raise crosses | Change |
   | --- | --- | --- |
   | `swift-perception` (`@Perception.Bindable`, `WithPerceptionTracking`, `@Perceptible`) | iOS 17 | `@Bindable`, unwrap `WithPerceptionTracking`, `@Observable`, `import Observation`; required because Perception makes its API unavailable or deprecated at iOS 17 |
   | `NavigationStackBackport` | iOS 16 | system `NavigationStack` and `navigationDestination` |

   A row applies only when the old minimum is below that version and the new one at or above it. Anything else surfaces in phase 3.
6. **Expected new deprecation warnings**: APIs the project uses that are deprecated at or below the new minimum, for example `onChange(of:perform:)` at iOS 17. List only deprecations confirmed with `apple-docs.md` or seen in a build, not "likely" ones. Without a probe build at the new minimum (`IPHONEOS_DEPLOYMENT_TARGET=<new>` on the `xcodebuild` command line, which changes no file), say the count is "found by the build comparison in phase 3".
7. **Documents and scripts** that state the old minimum: README, project instructions, CI scripts, fastlane, license or metadata files.
8. **Follow-ups not done by this skill**: modernizations the new minimum allows but does not require (`ObservableObject` to `@Observable`, `NavigationView` to `NavigationStack`), extension targets or legacy widget setups that only served old versions, and other platforms' minimums.
9. **Verification plan**: schemes and test plans to build and run, with known limits (for example snapshot tests that already fail, or test targets that are disabled).

## Phase 2: Plan and Confirm

Present the plan as `change-workflow.md` describes. In the summary, give the from and to version, the targets and packages that change, and risks such as other platforms sharing code or generated files. Detail sections:

- `Steps`: numbered, each with what changes and where: 1 minimums, 2 dead availability code, 3 backport wrappers, 4 backport packages, 5 required migrations, 6 new deprecation warnings, 7 documents and scripts.
- `Follow-ups`: from scan item 8.
- `Not changed` (targets and platforms left alone), `Verification` (from scan item 9), and `Branch` (for example `chore/ios-<new>-minimum`) as in `change-workflow.md`.

## Phase 3: Execute (after confirmation)

Follow Execute in `change-workflow.md`, always with the before-and-after comparison, and these rules:

1. Make the first build a clean build, since an incremental one gives an incomplete warning list. Xcode MCP cannot clean: use `xcodebuild` as `tooling.md` describes.
2. Carry out confirmed steps 1–5 in order and build after each, so a failure points to one step. An unpredicted migration, a type-checker timeout, or a concurrency error is a change outside the confirmed steps: ask first.
3. When removing an availability check, keep the code of the remaining branch exactly, and keep checks for other platforms. When that branch always returns or throws, move the code after the check into an `#else` or delete it, so no unreachable code is left. Delete a wrapper or package only when nothing uses it any more, with the imports and target dependencies that only served it.
4. After steps 1–5, do a clean build and compare its warnings with the first build as unique warnings by file and message (ignore line and column numbers, tool timestamps, and source-excerpt lines). New deprecation warnings are step 6: fix them when step 6 was confirmed. Any other new warning (concurrency, isolation) is outside the confirmed steps: report it and ask.
5. Do step 7, then the final clean build and test run.
6. Leave `Package.resolved` to Xcode unless a removed package must leave it for the build to resolve; say so.

## Report

End with the sections of `change-workflow.md` (warnings before and after go in `Verification`), plus `Follow-ups` from the plan and from execution.
