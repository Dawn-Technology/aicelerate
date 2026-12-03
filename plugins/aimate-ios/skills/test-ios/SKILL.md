---
name: test-ios
description: Use when the user asks to run iOS tests, such as the tests affected by a change, a named test, class, target, or test plan, or the full suite, on a simulator. Builds and runs tests through Xcode MCP or xcodebuild and reports results; never edits source or test files.
metadata:
  author: "Dawn Technology"
  version: 0.2.4
  role: "simulator-test-runner"
  writes_source: "false"
  external_dependencies: "none"
---

# Test iOS

Run the tests the user asks for on a simulator and report exactly what ran and what happened. This skill never edits source, test, project, or scheme files, never changes git state, and never fixes a failing test; suggest a fix only when asked.

## Policy

Always read these shared references before running anything:

- [`../ios-standards/references/precedence.md`](../ios-standards/references/precedence.md)
- [`../ios-standards/references/tooling.md`](../ios-standards/references/tooling.md)

Read [`../ios-standards/references/testing.md`](../ios-standards/references/testing.md) when reporting missing coverage.

## Workflow

When another skill calls this one (for example `review-ios` with a checkout path and changed files), work in that path, select the tests affected by those files, ask nothing, and return the step 4 sections to the caller.

### 1. Baseline

Check project instructions as `precedence.md` describes, and use their build and test commands, schemes, test plans, simulators, and known flaky tests. Report every disagreement with this machine (a missing simulator or Xcode path) and the substitute used.

Find the workspace or project, schemes, test plans (`*.xctestplan` and scheme test actions), and test targets, including `.testTarget` entries in local packages. Check build prerequisites as Build Readiness in `tooling.md` describes, and run the project's documented setup steps when they only write inside the checkout. Pick the simulator the instructions name, or an available iPhone simulator whose runtime meets the deployment target; name it by id when names are ambiguous.

### 2. Select Tests

Decide before running:

| Request | Selection |
| --- | --- |
| Named test, class, or target | Exactly that, with `-only-testing:<Target>/<Class>/<test>` |
| Test plan or full suite | That plan, or the scheme's default plan as the instructions specify |
| Tests affected by a change | Map each changed file to the target that compiles it (`project.pbxproj` or `Package.swift`), find test targets that depend on that target, then search those for tests that use the changed types. Run only those. |

When no test exists or none covers the change, say so with the evidence (for example "LocationQuery.swift is compiled only into WidgetsExtension; no test target depends on it"). Do not present unrelated tests as verifying the change: build the affected scheme, report it as a build, not a test, and offer the full suite.

When the project has no test targets at all, confirm it from the project files without trying test actions, build the scheme from the instructions as the only verification, and report it as such.

### 3. Run

Use the routes in `tooling.md` order, starting with the project-selected route, and follow its DerivedData, package, and result-bundle rules. Use the longest available command timeout; run long builds in the background and wait rather than restarting them.

When a test fails, rerun only the failing tests once. A test that passes on rerun is reported as flaky, not as passing. A failure that a project instruction lists as known flaky is reported as such. Otherwise say whether the failure is in code the change touches; do not claim it is pre-existing without evidence. Never switch branches or stash changes to compare with a base.

UI tests (XCUITest) and snapshot tests run only when requested, when they cover the change, or when the selected plan contains them; say when skipped. Physical devices are out of scope: report `device-not-run: not in V1`.

### 4. Report

Open with these sections:

- `Baseline`: project instruction files found and their disagreements with this machine, workspace or project, scheme, test plan, destination (name, runtime, id), and Xcode version.
- `Verification`: every route in `tooling.md`'s Build and Test order with its exact state as `tooling.md`'s Reporting defines (with the outcome or observed reason, or not run with the reason), the exact commands or tool calls used, setup steps run (submodules, generated code), and how long setup, build, and tests took.
- `Selection`: what was selected and why, with changed files mapped to targets and tests, or the evidence that no test covers them.
- `Results`: passed, failed, skipped, and flaky counts from the result bundle or tool output. For each failure: test identifier, assertion message, `file:line`, and whether the rerun confirmed it.
- `Gaps`: what was not run and why, including missing coverage and any build-only verification used instead.

Never report tests as passed when only a build ran, and never invent counts.
