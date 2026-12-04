# Tool and Host Resolution

Resolve capabilities, not brand-specific command names:

1. Honor a route explicitly selected by the user or project.
2. Use native host/Xcode integration.
3. Use an accepted optional provider already available.
4. Use an approved local command-line route.
5. Perform static inspection and report unexecuted verification.

OpenCode, Claude Code, Codex, and GitHub Copilot are supported skill hosts. Tool availability differs; never claim a build, test, launch, screenshot, simulator, or device check that did not execute.

## Build and Test

Build or test commands given in any project instruction file (see `precedence.md`) are the project-selected route: use them first, with their scheme, test plan, and destination. When a path, Xcode version, or simulator they name does not exist here, report the difference (for example "AGENTS.md names Xcode_26.2.app; used Xcode 26.6") and use the closest match.

Commands in a README, CONTRIBUTING, CI configuration, or a fastlane lane are evidence, not the route: take their scheme, test plan, destination, and setup steps, and build and test with the routes below. Do not run a lane or script that changes the machine (global `defaults write`, installs, signing or keychain changes) or forces a clean build without the developer's approval. When project documents disagree (a README names one Xcode or simulator, CI another), executable configuration (CI files, the Fastfile, scheme and test plan files) wins over prose; report the disagreement.

In a fresh worktree or clone, any skill that builds first runs the documented setup steps that write only inside it (Build Readiness: submodules, generated frameworks); report each step and how long it took. Take scheme names from `*.xcodeproj/xcshareddata/xcschemes/` and `*.xcworkspace/xcshareddata/xcschemes/`, not `xcodebuild -list`, which resolves packages first and can run for minutes in a fresh worktree.

Otherwise:

1. Xcode MCP (`xcrun mcpbridge`, Xcode 27 or later): `BuildProject`, `GetBuildLog`, `XcodeRefreshCodeIssuesInFile`, `GetTestList`, `RunSomeTests`, `RunAllTests`, and `RenderPreview`. It uses the active scheme, test plan, and run destination; report which ones.
2. `xcodebuild` and `xcrun simctl`.
3. Static inspection, naming what was not run.

Before using Xcode MCP, call `XcodeListWorkspaces` and use the workspace of the reviewed repository. When Xcode is running but the project is not open, open it with `XcodeOpenWorkspace` and close it with `XcodeCloseWorkspace` at the end. When Xcode is not running or exposes no tools, report Xcode MCP as `unavailable` with the reason and use the next route. Never build or test another project.

When a call waits for the user to approve and nobody may be there (an unattended or delegated run), retry once after doing other work (such as reading references; hosts may block a plain wait), then report Xcode MCP as `blocked: approval pending` and use the next route. When `XcodeOpenWorkspace` times out (for example waiting for the initial run destination while packages resolve in a fresh worktree), wait for the resolution, retry once, then check `XcodeListWorkspaces`: close the workspace if it did open, report `blocked` with the error, and use the next route.

Xcode MCP cannot do a clean build. When a skill needs one (for a complete warning list), use `xcodebuild clean build` (or `clean build-for-testing`) and a dedicated `-derivedDataPath`, and report which builds used which route.

Use `XcodeSwitchScheme`, `XcodeSwitchTestPlan`, and `XcodeSwitchRunDestination` when the active ones do not fit the task. They change what the developer sees in Xcode, so note the original values and switch back at the end.

When Xcode MCP builds but tests return no results, the active run destination may not be a simulator. Switch it to a simulator, or report that and use the next route for tests.

For `xcodebuild`, reuse the project's existing DerivedData when Xcode is not building (a DerivedData folder belongs to the checkout its `info.plist` `WorkspacePath` names), so the run is incremental and already-fetched private packages are reused. Use a separate `-derivedDataPath` when Xcode is building the same project, and for a worktree or clone other than the one the existing DerivedData belongs to (Xcode being open on another checkout is not a reason by itself): create it with a unique name (`mktemp -d`), print its path once, and delete only that folder after the run by its literal path (safety checks block computed paths such as `rm -rf "$(cat file)"`); never delete a folder this run did not create. Resolve packages on the first build of a run when the change touches `Package.resolved` or `Package.swift`, or the worktree or clone is fresh (no DerivedData and no packages yet); later builds add `-skipPackageUpdates -disableAutomaticPackageResolution`, because a fresh fetch can fail on private SSH repositories this machine cannot read.

An app with local Swift packages has more than one `Package.resolved`: the one in the app's workspace (`*.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/` or `*.xcworkspace/xcshareddata/swiftpm/`) drives the app build; a package's own applies only when that package is built alone. Attribute dependency versions and changes to the file that drives the build, and report when the two disagree. When the first resolution fails on a private package, report the package and the error as the blocker.

### Simulator Builds and Signing

Builds and tests for a simulator need no provisioning profile, certificate, or Apple account: Xcode signs simulator apps locally. Missing signing material, `certs/` folders, or `.mobileprovision` files are not a reason to skip a simulator build; try it and report what fails. With `xcodebuild`, a simulator destination (`-destination 'platform=iOS Simulator,name=<device>'`) is enough; pick a device from `xcrun simctl list devices available` whose runtime the installed SDK supports (`xcodebuild -showdestinations -scheme <scheme>` lists working destinations). A newer Xcode point release can ship an SDK with no matching runtime installed; then build with `-destination 'generic/platform=iOS Simulator'`, report the tests as not run with that reason, and do not install runtimes without approval. Add `CODE_SIGNING_ALLOWED=NO` only when the build still fails on signing.

Projects often run build-phase scripts (provisioning hashes, version stamps, generated code) whatever the destination. Read such a script before deciding it blocks the build. Before each build, record `git status` and preserve the exact current contents of tracked files it can rewrite, including existing user edits and approved changes. Afterwards, restore only confirmed build-generated changes from those pre-build snapshots, not from the Git index; if changes cannot be separated safely, stop and ask instead of overwriting them. Report which files were restored. When a build really needs something this machine does not have (a private package it cannot fetch, a secret in a generated file), report it as the blocker with the observed error; never create, copy, or ask for credentials.

Pass `-collect-test-diagnostics never` to test runs: after a failure, the default collection can wait 10 minutes for the simulator, and failure details come from the result bundle. Pass `-resultBundlePath` with a unique temporary path and read counts and failures with `xcrun xcresulttool get test-results summary --path <bundle> --compact` (`tests` and `test-details` for more). Delete the bundle afterwards unless the user wants it.

Read-only skills use only Xcode MCP tools that read, select a scheme, test plan, or run destination, build, test, run the app, report diagnostics, render previews, or search documentation; never `XcodeWrite`, `XcodeUpdate`, `XcodeMV`, `XcodeRM`, or `XcodeMakeDir`.

### CocoaPods

Run `pod install` (never `pod update`) when `Pods/` is missing or older than `Podfile.lock`. It may rewrite checksums or the `COCOAPODS` version in the tracked `Podfile.lock`; restore the tracked file afterwards and copy it to the ignored `Pods/Manifest.lock`, or the "[CP] Check Pods Manifest.lock" phase fails. A pod whose source cannot be fetched (deleted or private repository) is a blocker: report the pod, version, source, and error. When an exact copy of that version exists on this machine (another checkout's `Pods/`, matching checksum), placing it in the CocoaPods cache so the unchanged Podfile installs it needs the developer's approval; list every cache entry added and remove exactly those, by literal path, before finishing. Never edit a pod's source code.

### Build Readiness

Before a migration or another larger change, check read-only whether the project can be built and run here, so all prerequisites are agreed at once:

- **Dependency sources**: every Swift package and pod source can be reached (`git ls-remote <url> HEAD` for git sources, the CocoaPods trunk for released pods). A private or deleted repository is a blocker.
- **Toolchain gap**: the Xcode the project documents or last used (README, CI configuration, `.xcode-version`) against the installed one. A much newer Xcode rejects old pod deployment targets (below the oldest it supports) and third-party code missing newer availability annotations.
- **Simulator architectures**: `EXCLUDED_ARCHS[sdk=iphonesimulator*] = arm64` in pod or project settings means an x86_64-only simulator build; check `xcodebuild -showdestinations` and the installed runtimes, because recent Xcode versions offer no Rosetta destinations, so tests and launches may be impossible.
- **Submodules and generated code**: `git submodule status` (a leading `-` means not initialized), binary targets or frameworks the build generates (an xcframework built by Gradle for Kotlin Multiplatform, code generators), and the toolchains they need (Java, Ruby). The project's documented setup steps (`git submodule update --init`, the documented generator command) are allowed when they only write inside the worktree; report each step and how long it took. Steps that change the machine need approval. Before running a generator or Gradle build, check its task list for tasks that upload analytics or telemetry (for example SKIE's `skieUploadAnalytics*`); when the user or project restricts outside access, ask first or skip those tasks (Gradle `-x <task>`), and report it.
- **Test target**: whether it is expected to compile (CI status, known failures); otherwise the comparison is a compile check.

Record each finding with evidence and a proposed route. Build-only overrides (a deployment target raised in the generated `Pods` project, or `IPHONEOS_DEPLOYMENT_TARGET=<version>` on the `xcodebuild` command line) need the developer's approval, change no tracked file, and make a build that must never ship; with a raised app target the compiler no longer checks the real minimum, so check availability of new code by hand. Name the lasting fix (update the dependency, fix the Podfile) as a team follow-up.

### Baseline

A baseline shows what already fails before a change, so later failures can be attributed. Build it from unchanged code before any change: record HEAD and a clean `git status`, and never edit tracked files while a baseline build runs. To rebuild it later, set the changes aside with a patch round trip (`git diff --binary > <patch>`, `git checkout -- .` and move new files out of the tree, build, then `git apply <patch>` and move them back); `git stash` is shared between worktrees, so avoid it there. Launch the app once on a simulator as a smoke test. When the test target does not compile, record the errors and compare `build-for-testing` results instead of test runs.

In a review, prove that a failure is pre-existing by building the change's base, not the current target branch, which may already contain a fix: the merge base with the target branch for a pull request or branch comparison, the parent (`<commit>^`) for a single commit, and the range start for a range. Name the commit built. When a failure appears only on the change, rerun the failing tests once on the change; if they pass, report them as flaky, not as caused by the change. Ignored build products the base needs (a generated xcframework) may be copied from the change's worktree when the inputs that produce them (submodule commit, generator sources) are identical at both commits; say so. Check the base out as a detached worktree inside the current repository (for example `.worktrees/<name>-base`) and remove it before reporting. Opening a temporary worktree with Xcode MCP creates a DerivedData folder: note its path from `XcodeListWorkspaces` or the folder's `info.plist` `WorkspacePath`, and delete it by literal path after removing the worktree.

## Reporting

Report the routes in the order of Build and Test above (project route, Xcode MCP, `xcodebuild`, static inspection), each as:

- `available`: native Xcode route or accepted optional provider used;
- `fallback`: command-line or company fallback used;
- `unavailable`: the route was tried or confirmed missing, with the observed reason, such as "no Xcode tools in this session", not a guessed cause; a route that was not attempted is reported as not run, never as `unavailable`;
- `blocked: <reason>`: the route exists but failed for an environment reason, such as a pending approval, no matching simulator runtime, or a missing prerequisite, with the observed error;
- `not-required`: irrelevant to this task.

For automation, distinguish `simulator-verified`, `device-verified`, and `device-not-run: <reason>`. Physical-device operations require prior trust, Developer Mode, valid signing, and explicit project/tool capability. Never manage credentials, certificates, profiles, trust, passcodes, biometrics, or device-management controls.

GitHub operations remain in generic `aimate` and use its saved `gh` route. Do not reimplement them here.
