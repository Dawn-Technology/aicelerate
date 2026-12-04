---
name: review-ios
description: Use when the user explicitly asks for an iOS review, or when the project's instructions (such as AGENTS.md) route Swift or Xcode reviews to review-ios. Runs aimate's review of a pull request or local changes with iOS depth added to it, covering SwiftUI, UIKit, concurrency, lifecycle, accessibility, TCA, MVVM + Coordinators, XCTest, XCUITest, Swift Testing, deployment targets, and Apple-platform API compatibility. Requires the aimate plugin.
metadata:
  author: "Dawn Technology"
  version: 0.3.9
  role: "ios-review-layer"
  requires: "aimate (review-pr, review-local, code-review)"
---

# iOS Review

## Purpose

Review an iOS change through `aimate`'s `review-pr` (pull or merge request) or `review-local` (local changes, commits, or files). They run `code-review`, which owns the method, severities, output format, and posting of comments. This skill is a layer, not a separate reviewer: it adds the iOS baseline, the iOS checks per module, `ios-standards`, and a build and test run through Xcode. It never edits code.

## Requires aimate

Before anything else, check that the entry skill (step 1) and `aimate`'s `code-review` are in the host's skill list: in Claude Code as `aimate:review-pr` or `aimate:review-local` and `aimate:code-review`; in hosts that load skills by bare name (GitHub Copilot, OpenCode) without the prefix. Only check here; step 2 loads the entry skill. If missing, stop and say: "review-ios is a layer on top of the aimate plugin; install aimate from the same marketplace and run the review again." Do not review without it.

## Policy

Always read these shared references before reviewing:

- [`../ios-standards/references/precedence.md`](../ios-standards/references/precedence.md)
- [`../ios-standards/references/architecture.md`](../ios-standards/references/architecture.md)
- [`../ios-standards/references/tooling.md`](../ios-standards/references/tooling.md)

Read these when the change or project involves them:

- [`../ios-standards/references/tca.md`](../ios-standards/references/tca.md): reducers, stores, other TCA code;
- [`../ios-standards/references/testing.md`](../ios-standards/references/testing.md): added or changed tests;
- [`../ios-standards/references/legacy-projects.md`](../ios-standards/references/legacy-projects.md): an older or mixed architecture, UI framework, or test framework;
- [`../ios-standards/references/security.md`](../ios-standards/references/security.md): secrets, authentication, biometrics, cryptography, networking configuration, logging, deep links, web content, file storage, analytics, entitlements, the privacy manifest, or CI;
- [`../ios-standards/references/accessibility.md`](../ios-standards/references/accessibility.md): user interface, text styles, colors, images, controls, gestures, media, forms, or navigation, with [`../ios-standards/references/appt.md`](../ios-standards/references/appt.md) for the Appt link in an accessibility finding's fix direction;
- [`../ios-standards/references/localization.md`](../ios-standards/references/localization.md): user-facing text, string catalogs or `.strings` files, date, number, or unit formatting, or Info.plist texts;
- [`../ios-standards/references/performance.md`](../ios-standards/references/performance.md): lists or other scrolling screens, images, custom layouts, or the state a large view observes;
- [`../ios-standards/references/apple-docs.md`](../ios-standards/references/apple-docs.md): before any availability, deprecation, or other version-sensitive Apple API claim;
- [`../ios-standards/references/capability-providers.md`](../ios-standards/references/capability-providers.md): before using or reporting optional providers.

Accepted optional specialists may deepen one module when available; they do not override project precedence or supply evidence by themselves. Do not stop when one is absent.

## Workflow

### 1. Choose the Review Entry

- A pull or merge request (URL or number): `review-pr`.
- Local changes, a commit, a branch comparison, or files: `review-local`.
- Called by another skill with a diff and `output_target: calling-skill`: `code-review` directly, in machine mode.

Pass the user's request (scope, output target, whether to post) through unchanged. The entry skill owns provider access, scope sizing, chunking, comments, approvals, and cleanup. A report-only request (in chat, no comments, approvals, or submitted review) answers its question about posting up front: post nothing, and run its cleanup (including any base-build worktree) before showing the report, in the same response. Its stop before posting does not apply.

### 2. Start the Entry Skill

Load the entry skill and run its steps until the code to review is available: for `review-pr`, provider detection, metadata, and its checkout of the pull request (a new worktree inside the current repository, never another checkout of the developer's); for `review-local`, the scope and changes. Stop before the step that invokes `code-review` (`review-pr`'s Step 5, `review-local`'s Step 2). When calling `code-review` directly, skip this step.

### 3. Establish the iOS Baseline

On that code, determine the actual deployment target, toolchain constraints, UI framework, architecture, dependency versions, and test framework from project evidence. When the review covers commits not at HEAD (a commit or range in `review-local`), read that evidence at the reviewed head commit with `git show <commit>:<path>`, without checking anything out, and name that commit in the baseline. List the instruction locations and project skills at that commit too, with `git ls-tree -r --name-only <commit> -- <path>`, because a file listing shows HEAD. Record conflicts between project policy and company defaults.

Check project instructions and project-local skills as `precedence.md` describes. When there are none, say "No project instructions; baseline inferred from project evidence" and name the evidence used for each item.

### 4. Verify

Unless the user asks for a static-only review, run `test-ios` (in Claude Code `aimate-ios:test-ios`) for the tests affected by the change, on the entry skill's code, before `code-review` runs: pass the checkout path and the changed files. Use its `Verification`, `Selection`, `Results`, and `Gaps` as this review's verification (a change no test covers is a gap); its `Baseline` repeats step 3, so do not show it twice. Never invent a build or test result.

To show that a failure already existed before the change, build the change's base as Baseline in `tooling.md` describes. That base-build worktree belongs to this skill: `review-local`'s rule against worktrees protects the developer's checkout and does not forbid it. When the reviewed commit is not HEAD (a commit or range in `review-local`), run `test-ios` in a detached worktree at that commit, created and removed as that Baseline describes, never on HEAD: unchanged files (dependencies, build settings, callers) can differ between them.

### 5. Build the iOS Review Context

Prepare additions to `code-review`'s input fields. The entry skill builds that input in the step that invokes `code-review` (`review-pr`'s Step 5, `review-local`'s Step 2); add to what it puts there, never replace it:

- `code_input.review_baseline` (a text field): put the iOS part in a section headed "iOS baseline (review-ios)", so its source stays visible. When the entry skill gathered no baseline, that section is the whole field; otherwise append it after the entry skill's text. A baseline this skill gathered is never the entry skill's own. The section holds the step 3 baseline; the step 4 results (a failure the change causes is evidence for a finding, a pre-existing failure is a gap); the checks of every engaged module from the table below; and the rules, with severity notes, of the `ios-standards` references read for this change.
- `review_context.focus_areas`: append the engaged modules by name (for example "Concurrency, SwiftUI, Accessibility") to the entry skill's focus areas. Modules steer attention only: every finding keeps one of `code-review`'s categories (a missing test, accessibility gap, or performance cost is usually `maintainability`, a crash, race, or stalled pagination `logic`, a secret `security`) and may name the module in its title.
- `review_context.constraints`: append the real deployment target and dependency versions, and the iOS review rules below, to the entry skill's constraints. State that String Catalogs (`.xcstrings`) and `.strings` files are resources: review them, but do not count their lines toward the size that decides whether `code-review` splits the review into chunks.

With a baseline supplied, `code-review` and the entry skill use it instead of gathering project context again; they still read the changed code and whatever else the change needs.

Engaged modules, checked only when the change touches them:

| Module | Concrete risks to trace |
| --- | --- |
| Swift | ownership, mutation, error semantics, API contracts, value/reference behavior |
| Concurrency | actor isolation and opt-outs without a reason (`nonisolated`, `@concurrent`, `Task.detached`, `@unchecked Sendable`; see `architecture.md`), `Sendable`, task ownership, cancellation, ordering, stale results, continuation safety |
| SwiftUI | state ownership, identity, update loops, bindings, navigation, lifecycle, adaptive layout, previews |
| UIKit | lifecycle ordering, containment, reuse, bindings, main-thread UI work, interoperability |
| Architecture | navigation, lifecycle, async work, or the pattern's own types (reducers, stores, view models, coordinators): the checks in `architecture.md`, including one pattern per feature and layers that earn their place, and the project's pattern (TCA or MVVM + Coordinators); general design stays with `code-review`'s lenses |
| Accessibility | the `accessibility.md` criteria touched: labels and traits, Dynamic Type and clipping, contrast, touch targets, focus, gestures and motion alternatives, forms and sign-in, status announcements; WCAG criterion in the title (for example `[WCAG 2.5.8]`) |
| Localization | new text localized for every supported language, keys matching the catalog, plurals, concatenation, locale-aware formatting; see `localization.md` |
| Performance | observation granularity (one observed value holding both the items and a loading or pagination flag re-evaluates the whole list on every flag change), work in `body`, row layout cost, image decoding and caching, custom `Layout` caching, pagination triggers; see `performance.md` |
| Compatibility | availability against the real deployment target and resolved dependency versions |
| Tests | observable behavior, deterministic async control, failure/cancellation/order cases, framework and naming |
| Security | secret storage, Keychain, biometrics bound to secrets, client-only enforcement, logging privacy, transport exceptions and trust, cryptography, deep links and server-supplied links, web content bridges, analytics data, debug features in release, CI changes; see `security.md` |
| Privacy and platform | permissions and usage descriptions, privacy manifest, entitlements, data at rest, background behavior |

iOS review rules to pass as constraints:

- For every changed asynchronous operation, answer four questions: who owns the task, what cancels it, what prevents an older result replacing a newer one, and how cancellation is told apart from failure and a valid empty result. Actor isolation prevents data races; it does not answer those questions.
- Version-sensitive Apple claims follow `apple-docs.md`, and TCA claims `tca.md`. A finding that depends on framework or dependency behavior cites documentation or source at the resolved version; otherwise it is a residual gap, not a finding (`code-review`'s rule). Prefer compiler and project evidence over an external skill's assumed future toolchain.
- Do not report continued use of UIKit, MVVM, XCTest, or another established pattern by itself (a mix of patterns inside one feature is not one: check it as `architecture.md` says); recommend a migration only when evidence shows the design blocks safe change or testing.
- Severity follows `code-review`'s shared standard. The severity tables in `accessibility.md`, `localization.md`, and `security.md` map iOS cases to its labels (`security-violation`, `request-for-change`, `optional`); when they differ, `code-review`'s standard decides.

### 6. Finish the Review

Continue the entry skill from where step 2 stopped, adding the step 5 context when it assembles `code-review`'s input (when calling `code-review` directly, put it in the input yourself). Let the entry skill finish as it normally does: its report, comments (only when the request allows them), and output are the result. Severities, categories, finding format, deduplication, and machine-mode output are `code-review`'s; do not restate or change them. In hosts where all skills run in one agent, keep `code-review`'s output structure anyway.

When the user gets the result in chat, show a `Baseline` section and a `Verification` section (steps 3 and 4) first, then the entry skill's report unchanged.
