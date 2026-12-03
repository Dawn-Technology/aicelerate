---
name: accessibility-audit-ios
description: Use when the user asks to check or validate the accessibility of a whole iOS app or Swift project, for example against WCAG 2.2 or WCAG 2.1 AA, before a release, or for the European Accessibility Act. Static scan per screen of VoiceOver labels and traits, Dynamic Type, contrast, touch targets, focus, gestures, forms, sign-in, and media, with a status per WCAG criterion in an untracked report in docs/. Then offers a thorough check that runs Apple's automated accessibility audit in XCUITest on a simulator. For accessibility review of a single change, use review-ios instead.
metadata:
  author: "Dawn Technology"
  version: 0.3.5
  role: "accessibility-audit"
  writes_source: "true"
  external_dependencies: "optional: Appt code samples (appt.org, raw.githubusercontent.com/appt-org/appt-samples), read only when network access is allowed"
---

# Accessibility Audit iOS

Validate a whole iOS app against WCAG 2.2 Level A and AA, applied to native screens, in a report. Part 1 is a static scan that only reads the repository and writes the report. Parts 2 and 3, only when the developer asks, build the app and run Apple's automated accessibility audit.

## Policy

Always read these shared references:

- [`../ios-standards/references/accessibility.md`](../ios-standards/references/accessibility.md)
- [`../ios-standards/references/precedence.md`](../ios-standards/references/precedence.md)
- [`../ios-standards/references/appt.md`](../ios-standards/references/appt.md) for Appt's UIKit and SwiftUI code samples per criterion

Read [`../ios-standards/references/tooling.md`](../ios-standards/references/tooling.md) and [`../ios-standards/references/testing.md`](../ios-standards/references/testing.md) before the thorough check, and [`../ios-standards/references/apple-docs.md`](../ios-standards/references/apple-docs.md) before a version-sensitive Apple API claim.

## Part 1: Static Scan (read-only)

Do not edit, stage, commit, branch, or build, and do not run the app. Read-only commands (`git ls-files`, `git grep`, `git status`, `xcrun simctl list`) and the bundled scripts in `scripts/` are allowed. The only file written is the report.

### 1. Baseline

Check project instructions as `precedence.md` describes; note accessibility rules, a target level (for example WCAG 2.1 AA), accepted exceptions, design tokens, and UI test conventions. List the app targets and extensions with UI frameworks, deployment targets, orientations, and localizations. Note what Part 3 needs: whether a UI test target exists and whether an iOS 17 or later simulator runtime is installed (`xcrun simctl list runtimes`).

### 2. Screen Inventory

List the screens (SwiftUI destinations, tabs, sheets, covers; view controllers and storyboard scenes; alerts and overlays), grouped by feature with their main file. Mark screens with web content (`WKWebView`, `SFSafariViewController`), media playback, forms, sign-in, payments, and onboarding, and those behind a gate: login, biometrics, a feature flag or remote config, consent, or an offline or error state.

### 3. Check Every Criterion

Work through every row of the `accessibility.md` Criteria table and its Platform Settings section. Search tracked sources, storyboards and XIBs, asset catalogs, and Info.plists, not build output or third-party packages, and record the searches as evidence. Work search-first:

1. Run the search hints in `accessibility.md` over the whole app and group the hits by screen and by shared component.
2. Read the shared components (buttons, rows, cells, text styles, colors, navigation bars) once; a problem there affects every screen using them.
3. Read each screen's own code around the hits. With many screens, read every screen with hits and at least one screen per feature without; list the screens read and not read in `Method and limits`.
4. When the host can run subagents, split the work by feature or criterion group and merge into one row per criterion.

Use the Appt topics `appt.md` lists for each criterion: when the network is allowed, read the samples for the screen's framework (UIKit or SwiftUI) to learn which APIs to search for and what correct use looks like, and keep the Appt links for fix directions.

When source cannot settle a criterion (rendered contrast, clipping, real VoiceOver order, behavior on older iOS versions), give it `needs check` and say what to check; do not guess `pass` or `fail`.

For contrast, run `python3 <skill-dir>/scripts/color_contrast.py --repo <repo> --list` to resolve asset-catalog colors in light and dark appearance, then `--pair <foreground> <background>` for pairs you can show are used together (name the file and line). Name colors by folder path (`Foreground/Base`) when a short name is ambiguous, and a hex color used in one appearance only as `#light/#dark`. Find which color reaches the text with Resolving Colors and Content in `accessibility.md`. A pair from design tokens without a confirmed use is an assumption: give it `needs check`, not `fail`.

### 4. Trace Before Classifying

For each hit, establish the screen, whether it is reachable in release builds, and which users it affects (VoiceOver, Voice Control, Switch Control, Full Keyboard Access, large text, low vision, limited dexterity). Drop the false positives listed in `accessibility.md` and classify with its severity table. Give every criterion one status:

| Status | When |
| --- | --- |
| `fail` | A reachable finding for the criterion. |
| `pass` | Checked from source without findings, and nothing about it needs a running app or a person. |
| `needs check` | Source shows no failure but cannot settle it: it needs the automated audit or a tester (the `audit:` or `manual` marks in `accessibility.md`), or a decision source cannot make, such as whether data counts as user data. Say what to check. |
| `not applicable` | The app has no such content (for example no video for 1.2.x), with the evidence. |

### 5. Write the Report

Write the report once to `<repo-root>/docs/<project-name>-accessibility-audit-<YYYY-MM-DD>.md` (add `-2`, `-3` instead of overwriting) and leave it untracked. Sections:

- `Summary`: the standard (WCAG 2.2 A and AA, interpreted for screens per WCAG2Mobile), the counts of `fail`, `needs check`, `pass`, and `not applicable` and the number of `fail` criteria in the WCAG 2.1 AA baseline, both as `check_report.py` prints them, and the three findings that affect users most.
- `Baseline`: instruction files and rules applied, targets, UI frameworks, orientations, localizations, references read.
- `Screens`: the inventory, with web-content screens named as needing a web WCAG check.
- `Criteria`: one table with exactly one row per criterion in `accessibility.md`, in its order, with the columns `SC | Level | In 2.1 AA | Status | Evidence`. The SC cell starts with the number (for example `1.4.4 Resize Text`), and the Status cell holds one of `fail`, `needs check`, `pass`, `not applicable`. Do not group criteria in one row or list them in prose.
- `Findings`: grouped by screen, each with severity, WCAG criterion, `file:line`, who is affected and how, and a fix direction with the matching Appt link for the screen's framework.
- `Platform settings`: which iOS accessibility settings the app respects, for the App Store's Accessibility Nutrition Labels.
- `Needs a tester`: every `manual` item as a short test step (for example "VoiceOver: open Settings, check focus moves into the sheet"), with Appt's guide for that assistive technology.
- `Method and limits`: the searches, whether the Appt samples were read or only linked (and why), what static inspection cannot show, and that this is not a formal conformance claim.

Before replying, run `python3 <skill-dir>/scripts/check_report.py --report <report path>` and fix the report until it passes, and use the counts it prints in the summary. Then go through every criterion that has a `manual` mark in `accessibility.md` and is not `not applicable`, and make sure `Needs a tester` has a step for it; the script does not check this.

When another skill calls this one, also return the machine-mode output of aimate's `code-review` skill (the YAML in its Output Interface; load `aimate:code-review`, or `code-review` where hosts use bare names, and read that section): `category: documentation` for missing labels and text, `maintainability` otherwise, the WCAG criterion in each `title` (for example `[WCAG 1.4.4]`), and "whole-app accessibility audit" in `summary.scope`.

## Part 2: Offer the Thorough Check

In the chat reply, give the report path, the summary, and the top three findings. Ask whether the developer wants a thorough check, explaining:

- One temporary XCUITest file opens the main screens and runs `performAccessibilityAudit()` on each, at the default and largest accessibility text size, in light and dark appearance. It confirms what the static scan can only suspect: contrast, missing labels and traits, clipped text, Dynamic Type, small hit areas.
- It needs a UI test target, a simulator with iOS 17 or later, and a way to reach the screens (UI test helpers, launch arguments, or a test account the project already uses). Name what Part 1 found missing, for example "there is no UI test target: you would need to add one in Xcode first".
- It works on a new branch, builds, and runs only these tests; nothing is committed.

Stop and wait; on hosts where asking ends your turn, end it. Without a yes, the audit ends with the static report.

## Part 3: Thorough Check (after the developer agrees)

1. Require a clean working tree, apart from the untracked report; if it is not clean, stop and say so. Create a branch such as `chore/accessibility-audit` from the base the developer confirms. Never commit or push.
2. Find the UI test target. If there is none, stop and explain that the developer needs to add one in Xcode; do not create targets or edit the project file. If the target's folder is a synchronized group (Xcode 16 and later), add the file there; otherwise ask the developer to add the file to the target in Xcode and wait.
3. Write `AccessibilityAuditUITests.swift` with one test per screen or flow. Reuse the project's launch arguments, mock data, and navigation helpers. Use test accounts only from the project's test configuration, and never ask for or write credentials. Call `try app.performAccessibilityAudit(for: .all) { issue in … }` with a handler that prints one line per issue (`A11Y-AUDIT | <screen> | <size and appearance> | <issue.auditType> | <issue.element?.debugDescription> | <issue.compactDescription>`) and returns `true`, so every screen is audited instead of stopping at the first issue. Run the largest text size with the launch arguments `-UIPreferredContentSizeCategoryName UICTContentSizeCategoryAccessibilityXXXL`. Set dark appearance with `xcrun simctl ui <device> appearance dark`, and restore the simulator's original appearance afterwards.
4. Build and run only these tests through the `tooling.md` route, and collect the `A11Y-AUDIT` lines from the test output. Report a screen the test could not reach, with the reason.
5. Map each issue to WCAG criteria with the audit-type mapping in `accessibility.md` and trace it to code where possible. Mark static findings it confirmed, `needs check` items it resolved, and new findings. An issue on a system control or third-party view is reported as such, at most `optional`.
6. Update the same report: add an `Automated audit` section (screens, sizes, appearances, simulator, route, and every issue with its criterion), and update the `Criteria` statuses and `Findings`.
7. Ask whether to keep the test file as a regression test (the developer commits it) or remove it. Do not delete the branch yourself.
