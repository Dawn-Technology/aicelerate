---
name: gherkin
description: "Organisation-wide rules for how to write Gherkin (.feature files, BDD scenarios in Given/When/Then), independent of any tool: declarative steps, one behaviour per scenario, Background, Scenario Outline with test data tables, tags syntax, language and file structure. Use when writing, reviewing, converting or improving Gherkin for Cucumber, Behave, SpecFlow/Reqnroll, Playwright-BDD, Tuskr, Xray, Jira or any other tool, including putting user stories or acceptance criteria you already have into Given/When/Then wording, and checking that every acceptance criterion is covered by a scenario, even if the user doesn't say 'BDD'. It decides how steps are written, not what to test (test-design) and not the plan (plan-tests); whether a ticket is ready is prepare-ticket. Tool-specific skills (exports, imports, field mappings) build on top of this one and must not override its scenario rules."
---

# Gherkin

These rules decide *how* scenarios are written. They apply regardless of where the scenarios end up. Which scenarios to write, and why, is decided by the `test-design` skill (technique scan, derived and risk-based cases, negatives, charters); the plan, trace and exit criteria are `plan-tests`. If a tool-specific skill (for example an export to a test-management tool) is also in play, follow this skill for the scenarios and the other skill only for format, fields and export.

Keep the feature file clean: a reader should see the specified behaviour, not a catalogue of every conceivable check. A small feature can rightly have only a handful of scenarios.

## Workflow

1. Take the cases to write from `test-design` (its applicability table and case list), or from the source directly when the user only asks for wording.
2. Write them with the rules below. When the source already holds Gherkin, that Gherkin is the contract: do not rewrite, rename or reorder it.
3. Put the paths on top of the feature as a comment, so a reviewer can see that every path is covered.
4. Check against the review checklist at the end.

## Writing style

**Declarative, not imperative.** Describe behaviour and intent, not UI mechanics.

```gherkin
# Good
When she submits the order
# Bad
When she clicks the button with id "submit-btn"
```

**One behaviour per scenario.** One `When` (one action). If you need a second `When`, it's probably a second scenario.

**Step roles:**
- `Given` — the state before the action (past/present tense, no actions the user is being tested on).
- `When` — the single action under test.
- `Then` — observable outcome from the user's or system's perspective, never internal implementation (no database rows, no function calls).
- `And` / `But` — continue the previous step type. Don't start a scenario with them.

**Third person, consistent actors.** Use one persona per role (see Actors) and keep them consistent across the feature. No "I" unless the existing feature files already use first person — then match them.

**Concrete but meaningful data.** Use realistic example values that show the rule (`"Abc12"` for a too-short password), not `"test"` or `"foo"`.

**Scenario titles** describe the outcome or rule, not the steps: `Login is refused with a wrong password`, not `Enter wrong password and click login`.

**Length:** aim for 3–7 steps per scenario. Longer usually means it's testing more than one thing or contains UI detail.

**Feature header:** each feature starts with a short description of the value, optionally as a user story:

```gherkin
Feature: Password reset
  As a registered user
  I want to reset a forgotten password
  So that I can access my account again
```

**Actors.** Use one persona per role and keep it consistent across the feature. The default personas and the rights matrix are in the `rights` card of `test-design`; if the project or the existing feature files define their own, use those.

## Background

Use `Background` only for `Given` steps that are true for **every** scenario in the file and that the reader needs to know to understand them.

- Maximum ~4 steps. If it grows, the feature file is probably too broad — split it.
- Never put `When` or `Then` in a Background.
- If only some scenarios need a precondition, put it in those scenarios instead.
- Don't hide important context in Background; a reader of a single scenario should not be surprised.

## Scenario Outline

Use a `Scenario Outline` when the same behaviour is checked with different data (boundaries, input validation, role matrices).

- Name the placeholders after the business concept (`<password>`, `<role>`), not `<value1>`.
- Include an `<expected>`/`<result>` column so every row reads as a complete example, plus the `id` and `reason` columns described under test data tables.
- Keep tables readable: max ~8 columns, align the pipes.
- Use multiple named `Examples:` blocks to separate groups (e.g. `Examples: valid lengths` and `Examples: invalid lengths`).
- Don't use an outline to combine different behaviours just because the steps look alike.

```gherkin
Scenario Outline: Password length is validated
  When the user sets the password "<password>"
  Then the password is <result>

  Examples: too short
    | id    | password | result   | reason  |
    | PW01 | Abc12    | rejected | min - 1 |

  Examples: long enough
    | id    | password | result   | reason  |
    | PW02 | Abc123   | accepted | min     |
```

## Test data tables and test cases

Test cases are distilled from the scenarios: **each scenario, and each row of an `Examples` table, is one test case.** Give every test case concrete test data in a table, so it can be executed or automated without guessing values.

- Any scenario that takes input or depends on data is written as a `Scenario Outline` with an `Examples` table, even if it starts with a single row, so more data can be added later.
- Every `Examples` table has:
  - an `id` column with a short unique test case id per row (`PR01`, `PR02`…; a prefix from the feature, written without a hyphen so it is not mistaken for a ticket key),
  - one column per input that varies,
  - one or more expected-result columns (`result`, `message`),
  - a `reason` column saying in a few words why the row exists (`missing @`, `end before start`, `max+1`).
- Group rows by coverage type in separate named `Examples:` blocks, each tagged with its coverage tag, so syntactic, semantic and boundary data are easy to tell apart.
- Use realistic, valid-looking data for everything except the one thing the row is testing; change one thing per row, so a failure points to one cause.
- Put the exact expected message in the table when the requirement specifies it; otherwise describe the outcome (`rejected`, `accepted`) and list the missing message as an open question.
- Never use real personal data. Use `example.com` emails, test IBANs/card numbers and made-up names.

```gherkin
@syntactic
Examples: email format
  | id    | email            | result   | reason                 |
  | EM04 | anna.example.com | rejected | missing @              |
  | EM05 | anna@            | rejected | missing domain         |
  | EM06 | ANNA@EXAMPLE.COM | accepted | case is not significant |
```

When asked for a test case overview outside the feature file (for a test-management tool, a spreadsheet or a report), produce one row per test case with at least: id, scenario title, coverage type, preconditions (from `Given`), action (`When`), test data (the row's values) and expected result (`Then`). Tool-specific skills decide the exact export format.

## Tags

Put tags on the line above `Feature`, `Scenario`, `Scenario Outline` or `Examples`. Lowercase, kebab-case.

- **Coverage** (required on every scenario): the id of the `test-design` card that produced the case (`@boundary`, `@rights`, `@happy-path`...). Do not invent a tag for a technique that has no card; add the card.
- **Origin:** `@derived` on a case that extends the contract, `@risk-based` on a case from a named risk. Contract cases carry no origin tag. `@to-confirm` marks a suggested scenario whose expected behaviour is not specified yet: remove it once the team confirms the scenario, or delete the scenario if it is rejected.
- **Suite** (optional): `@smoke` for the few critical happy paths, `@regression` for the full set.
- **Traceability:** the ticket key in the form `@<ticket-key>` (the project's actual key) on the feature or scenario it comes from, when known.
- **Status:** `@wip` for unfinished scenarios, `@manual` for scenarios that won't be automated.
- Feature-level tags apply to all scenarios; don't repeat them on each scenario.
- If a project already uses its own tags, follow those.

## Language

- Default: English keywords and English step text.
- If the project, the existing feature files or the user uses Dutch, write in Dutch with `# language: nl` as the very first line, and use the Dutch keywords throughout (`Functionaliteit`, `Achtergrond`, `Scenario`, `Abstract Scenario`, `Voorbeelden`, `Gegeven`, `Als`, `Dan`, `En`, `Maar`).
- Never mix languages within one feature file. Keep domain terms the business uses as-is, even in the other language.

## Files and structure

- One feature per file, named after the feature in kebab-case: `password-reset.feature`.
- Group files by domain/area in folders, not by coverage type.
- Order scenarios: happy path first, then alternate paths, then negatives, then the technique groups in the order the applicability table lists them.
- `Rule:` blocks (Gherkin 6+) are optional. Don't add them by default; scenarios describe behaviour. Use them only when the user asks for them or the project's existing feature files already use them.

## Review checklist

Before delivering, check:
- [ ] Every acceptance criterion you were given has at least one scenario, or the reason it has none is stated.
- [ ] Each scenario has exactly one `When` and observable `Then`s.
- [ ] No UI mechanics (clicks, ids, CSS selectors, URLs) in steps.
- [ ] Background holds only shared `Given`s, at most about 4 steps, and no `When` or `Then`.
- [ ] Repeated data variations are an Outline, not copies.
- [ ] Every Examples table has `id`, input, expected and `reason` columns, and each row changes one thing.
- [ ] Persona and role are in the `Given`, consistent across the feature.
- [ ] Tags follow the rules above; derived and risk-based cases sit in their own named blocks.
- [ ] One language per file, with `# language:` when not English.
- [ ] Open questions and `<TBD>` placeholders are listed after the feature.

See [references/example.feature](references/example.feature) for a complete example.
