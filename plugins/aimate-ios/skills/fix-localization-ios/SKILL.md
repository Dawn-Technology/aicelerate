---
name: fix-localization-ios
description: Use when the user asks to check or fix localization across a whole iOS app, such as missing or wrong translations, hard-coded text that is not localized, wrong-bundle lookups, plurals, and date or number formatting. Scans first and presents what it will fix; changes code and string catalogs only after the developer approves, on a new branch, without committing. Stopping after the scan gives a localization audit. For localization review of a single change, use review-ios instead.
metadata:
  author: "Dawn Technology"
  version: 0.3.5
  role: "localization-fix"
  writes_source: "true"
  external_dependencies: "none"
allowed-tools:
  - Bash(xcrun python3 ${CLAUDE_SKILL_DIR}/scripts/xcstrings.py *)
---

# Fix Localization iOS

Find what users of each supported language see wrong, present the fixes, and apply them after the developer approves. Three phases: scan, plan with approval, fix. Never change a file before approval. It does not judge on-screen layout.

## Policy

Always read these shared references:

- [`../ios-standards/references/localization.md`](../ios-standards/references/localization.md)
- [`../ios-standards/references/precedence.md`](../ios-standards/references/precedence.md)
- [`../ios-standards/references/tooling.md`](../ios-standards/references/tooling.md) for the build in phase 3.
- [`../ios-standards/references/change-workflow.md`](../ios-standards/references/change-workflow.md) for the plan, the fixes, and the report.

Run the script as `xcrun python3 <skill-dir>/scripts/xcstrings.py ...` (in Claude Code, `<skill-dir>` is `${CLAUDE_SKILL_DIR}`), one command per call, with no `cd`, variables, array expansions, or pipes, so the pre-approved command matches.

## Phase 1: Scan (read-only)

### Baseline

Check project instructions as `precedence.md` describes; note supported languages, single-language decisions, tone of voice (for example informal "je" or formal "u"), terminology, and translation workflow (SwiftGen, generated symbols, an external translation service, or files exported to translators). Determine the supported languages as `localization.md` describes and report every source and any disagreement. List the targets and packages with their catalogs or `.strings` tables.

### Inventory With Scripts

Parse the catalogs and tables with a script, not by eye: per catalog and language, the number of keys, missing entries, and states; stale keys; duplicate keys in `.strings`; and values in the wrong language. Then extract every key looked up in code per module with its bundle argument and match it exactly against that bundle's catalog. Convert Swift literals to catalog keys first (interpolations become format specifiers such as `%@` and `%lld`, `\u{00A0}` escapes their character), and check every "no match" by hand before it becomes a finding. Keep these scripts outside the repository and name where they are. Also run `xcrun python3 <skill-dir>/scripts/xcstrings.py lint` on every catalog: it reports invalid or mismatched format specifiers, leading or trailing spaces that differ from the source language, multi-word values equal to the source text (and a source value that seems to be in the wrong language), near-duplicate keys, and Info.plist keys outside an InfoPlist catalog. Judge each against the code before it becomes a finding.

### Check Every Area

Work through every row of the `localization.md` Checks table over tracked sources (`git ls-files`, `git grep`), excluding logs, debug menus compiled out of release, previews, tests, and third-party packages. Stay within localization; report unrelated problems at most as a one-line note.

### Trace Before Classifying

For each hit, establish which users see it (which supported language), on which screen or path, and whether it is reachable in release builds. Classify with the `localization.md` severity table. A single-language product is judged against its own decision, not company defaults; when none is recorded, say so and ask in the plan.

## Phase 2: Plan and Approve

Present the plan as `change-workflow.md` describes. In the summary, name the supported languages and any decision the team must make first, and per fix category what users see now and after. Detail sections:

- `Baseline`: instruction files and rules applied, supported languages with sources, catalogs, tone and terminology.
- `Inventory`: per catalog or table and language: keys, missing, `needs_review`, `new`, stale.
- `Fixes`: numbered categories, each with every item (`file:line`, language, what users see now and after), so the developer can approve item by item. An item is one fix; when it covers several places, list each:
  1. Lookups that miss: wrong bundle, missing `bundle: .module`, keys that differ from the catalog (spaces, non-breaking spaces, punctuation).
  2. Wrong values: text in the wrong language, typos, placeholder or test copy, stray characters.
  3. Missing translations: per language, the keys and the proposed translation.
  4. Text outside localization: user-facing literals moved into the module's catalog.
  5. Plurals and sentences: plural variations, and concatenated fragments replaced by one format string.
  6. Formatting: fixed date, number, and unit formats replaced with locale-aware APIs.
  7. Catalog hygiene: stale and unused keys, duplicate keys, empty entries.
- `Questions`: decisions only the team can make (for example single-language, or terminology).
- `Not changed`, `Verification`, and `Branch` (for example `chore/fix-localization`) as in `change-workflow.md`; `Not changed` includes server-delivered text, layout, and product decisions.

Agent-written translations follow the project's tone and terminology and are marked `needs_review`, so a translator or native speaker checks them before release. When the developer stops here, or asked only for an audit, return the plan as the audit report followed by the machine-mode output of aimate's `code-review` skill (the YAML in its Output Interface; load `aimate:code-review`, or `code-review` where hosts use bare names, and read that section; `category: documentation` for wrong or missing text, `maintainability` for hygiene; "whole-project localization audit" in `summary.scope`).

## Phase 3: Fix (after approval)

Follow Execute in `change-workflow.md`, with these rules. This skill does not compare builds before and after.

1. Edit String Catalogs only through [`scripts/xcstrings.py`](scripts/xcstrings.py) (`xcrun python3 <skill-dir>/scripts/xcstrings.py set|delete|rename-key|check`), so files keep Xcode's exact format and diffs stay small. Run `check` on every catalog before editing; if one does not round-trip, report it and edit it by hand in Xcode format with the smallest change.
2. Before writing a value, check it against these rules:
   - write the translation on the exact key the code looks up (`git grep` it, including apostrophes and spaces), not on a near-duplicate;
   - never replace a value that is correct in its language with source-language text;
   - keep the separating spaces and punctuation of joined fragments the same as the source language's;
   - keep format specifiers of the same type and position as the source value;
   - put Info.plist keys (usage descriptions, app name) in the `InfoPlist` catalog of the target that owns the Info.plist; create a missing catalog with `xcstrings.py create`, and add it to the target as a project-file change the plan names;
   - leave the state of values you do not change as it is.
3. A value moved unchanged into the language it is written in (Dutch text in the `en` slot, copied to `nl`) keeps `translated`, as do values the developer supplied or confirmed. Translations written by the agent get state `needs_review` in String Catalogs; in `.strings` files add a `/* needs review */` comment above the line.
4. When moving text into a catalog or fixing a lookup in package code, pass `bundle: .module` (or the module's own resource accessor) and add the key to that module's catalog with every supported language.
5. When the project generates code from strings (SwiftGen `L10n`), run its documented generation command after editing the tables, and report if it cannot run.
6. In the check of every approved item, confirm for each literal in category 4 that it is gone from the source (`git grep`), the lookup resolves in the right bundle, and the key exists in the catalog for every supported language. Text built at runtime or passed through a `String` parameter that skips localization is a typical reason an item is not done.
7. Before the final build, with that check, run `xcstrings.py check` on every catalog you changed, and `xcstrings.py lint --base <base commit>` on them: fix every finding your changes caused (a value changed into source-language text, a lost separator, an invalid specifier, a translation on an unused key), and report the rest.

## Report

End with the sections of `change-workflow.md`, plus:

- `Needs review`: every translation written by the agent, per language, for a translator.
- In `Verification`: the catalog checks, the `lint --base` result, and what was not verified (layout, truncation, VoiceOver); suggest checking each language on a simulator in Xcode.
