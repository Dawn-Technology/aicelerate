---
name: "gherkin"
description: Organisation-wide rules for writing Gherkin (.feature files, BDD scenarios, acceptance criteria in Given/When/Then), independent of any tool. Use this skill whenever writing, reviewing, converting or improving Gherkin scenarios or test cases — for Cucumber, Behave, SpecFlow/Reqnroll, Playwright-BDD, Tuskr, Xray, Jira or any other tool — including turning user stories, Jira tickets, requirements or acceptance criteria into scenarios, deriving test cases and test data tables from scenarios, actors, roles, rights and authorization tests, exploratory test charters, test plans and traceability from acceptance criteria or from existing Gherkin (derived cases, coverage summary), and path, syntactic, semantic or boundary test design, even if the user doesn't say "Gherkin" or "BDD". Tool-specific skills (exports, imports, field mappings) build on top of this one and must not override its scenario rules.
---

# Gherkin

These rules decide *what* scenarios to write and *how* to write them. They apply regardless of where the scenarios end up. If a tool-specific skill (for example an export to a test-management tool) is also in play, follow this skill for the scenarios and the other skill only for format, fields and export.

## Workflow

0. Pick the **direction** (see Two directions). Both end in the same test case rows and the same plan.
1. Read the source (story, ticket, requirement, existing feature). List the business rules and acceptance criteria it states or implies.
2. Write the **core scenarios** (always): the paths and their negatives.
3. Add **conditional scenarios** for what the source mentions. Three levels:
   - **Specified** (the source defines the format, limit, rule, role or behaviour) → a normal scenario.
   - **Mentioned but not specified** (the source names a field, limit, role, state or dependency but not the expected behaviour) → a **suggested scenario** based on `references/element-hints.md`, tagged `@to-confirm`, with `<TBD>` for anything that would be guessed, and listed as an open question. This gives the team concrete pointers without pretending they were requirements.
   - **Not mentioned at all** → no new requirement and no `@to-confirm`; at most an **exploratory charter**. The exception is **derived** cases (see Derived cases): variations the path and negative analysis produces from behaviour that *is* specified.
4. Read `references/element-hints.md` whenever the source mentions inputs, amounts, dates, files, roles, statuses, notifications or external systems.
5. Check against the review checklist at the end.

Keep the feature file clean: a reader should see the specified behaviour, not a catalogue of every conceivable check. A small feature can rightly have only a handful of scenarios.

## Two directions

- **Forward (ticket to Gherkin):** the source has acceptance criteria (AC) but no scenarios. Write the scenarios with the rules below, then distil test cases and the plan.
- **Backward (Gherkin to plan):** the source already holds Gherkin. **The Gherkin is the contract.** Do not rewrite it, rename it or reorder it. Number the scenarios as given, extend with derived cases, then distil test cases and the plan. If an AC and a scenario disagree, raise it as an open question; don't pick a side silently.
- **Mixed (common):** AC bullets plus some scenarios. Treat the scenarios as the contract, write scenarios only for AC that have none (forward), and extend (backward).

Either way, normalize first: split compound AC ("and", "or", lists) into single testable statements, and flag vague terms ("fast", "user-friendly") as questions instead of inventing a threshold.

## Derived cases

A derived case extends the contract with a variation the source doesn't spell out but that follows from what it specifies: the negatives, boundaries, role and state variants and alternate paths found by path analysis and the coverage rules below.

- Tag every derived scenario, or its `Examples:` block, `@derived`. A reader must always be able to tell contract (no `@derived` tag) from extension. Never mix derived rows into a contract `Examples:` block; give them their own named block.
- Derived is not `@to-confirm`. `@to-confirm` marks behaviour the source mentions but leaves undefined (expected result is `<TBD>`). `@derived` marks a case whose expected result follows from a stated rule. A case can carry both when the derivation is itself uncertain.
- **Basis.** A derived case quotes its basis: the sentence or rule in the source it follows from (AC text, a scenario, implementation notes, a linked ticket, observed behaviour). A bare reference to an AC is not enough. If you can't quote a basis, the case is not derived: it is an invention, so remove it, make it a risk-based case or make it a charter.
- **Expected result without a decision.** The expected result must follow from the basis alone. Test: would two testers write the same expected result? If not, the case is `@to-confirm` with `<TBD>` and an open question, not `@derived`.
- **Technique.** Name how it was derived, from this list: boundary, state, rights, timing, error handling, path variant. A case that fits none is probably not derived.
- **Owner check.** The owner confirms the derived list before it counts as plan scope. A failing derived case is reported as a defect when its basis is contract text and the expected result follows from it literally; otherwise as a scope question for the owner.
- Derived cases are added by default, and reported separately from contract cases (counts and traceability).


## Risk-based cases

A risk-based case does not come from what the ticket says. It comes from a named risk around the change: a regression the change could cause (for example a response the change alters), a consistency check (names, documentation, other platforms), a known gap from an earlier report, an incident. It is real test scope, but it is not an extension of the contract.

- Tag `@risk-based`, in its own block or scenario, never mixed into contract or `@derived` rows.
- Name the **risk and its source** (report line, incident, ticket, the changed interface). A risk with no source is a charter.
- The expected result rule is the same as for derived cases: no decision needed, or `@to-confirm` with `<TBD>`.
- Risk-based cases do not count toward AC coverage. Report them separately, and let the owner decide whether they are in scope of this ticket or belong in another.

## Path analysis

Before choosing scenarios, map the flow of the feature into paths:

- **Main path:** the most common way to reach the goal.
- **Alternate paths:** other valid ways that still reach the goal or a valid end state (a different option chosen, an optional step skipped, a different entry point, a saved draft resumed, a different payment method). Each alternate path gets its own scenario.
- **Exception paths:** where the flow stops or diverts because something is wrong (invalid input, refused action, failure). These become negative, syntactic, semantic, authorization, state or error-handling scenarios.

List the paths briefly before the scenarios (as a comment at the top of the feature or in your reply), so a reviewer can see that every path is covered. Every decision point in the flow (each "if", choice or optional step) should lead to at least one alternate or exception path.

## Scenario coverage

Coverage depends on what's there. Scenarios cover the behaviour the source specifies; the types below are a checklist for spotting what applies, not a quota to fill.

### Core (every feature)

| Type | Covers | Tag |
|---|---|---|
| Happy path | The main path succeeds | `@happy-path` |
| Alternate path | Other valid routes through the flow, if the flow has them | `@alternate-path` |
| Negative | What the system must refuse, on two axes: **functional** (wrong credentials, cancelled flow, action not possible at this point) and **rights** (an actor without the authority). See negative testing | `@negative` |

### Conditional (when the source mentions it)

Add these when the source specifies or mentions the thing they test. Specified → normal scenario. Mentioned but not specified → suggested `@to-confirm` scenario using the hints for that element type, with `<TBD>` expected results where the source is silent. Not mentioned → leave out, or a charter.

| Type | Add when the source specifies… | Tag |
|---|---|---|
| Syntactic | a format for an input. Covers the *form* of the input: required/empty, data type, format (email, postcode, IBAN, date), allowed characters, whitespace, case, leading zeros, encoding/special characters | `@syntactic` |
| Semantic | a business rule about data. Covers input that is well-formed but makes no sense or breaks a business rule: end date before start date, birth date in the future, quantity above stock, combinations of fields that conflict, a correctly formatted value that doesn't exist | `@semantic` |
| Boundary | a limit. Covers values on and just past it: min/max length, 0, 1, max, max+1, empty, dates at period edges | `@boundary` |
| Authorization | roles or rights. Covers who may do what: each role allowed or denied, logged-out users, access to someone else's data (see actors and rights) | `@authorization` |
| State | behaviour that depends on existing data: duplicates, empty lists, expired/archived/locked items, already-done actions | `@state` |
| Error handling | what happens when a dependency fails. Covers: a dependency fails, times out or returns bad data; the user sees a sensible result and nothing is half-saved | `@error-handling` |

Telling syntactic and semantic apart: if a validator could reject the value without knowing anything else about the system or the other fields, it's syntactic. If you need business rules, other fields or stored data to know it's wrong, it's semantic. Length limits go under boundary.

## Negative testing: functionality and rights

A negative test case is not only a wrong path through the functionality; it is also the right path performed by the wrong actor. Consider negatives on both axes for every main and alternate path, and write them where the source says something must be refused:

- **Functional negatives (what):** the action is refused because of the situation or input — wrong credentials, invalid or conflicting data, an action not possible in the current state, a cancelled or interrupted flow. Syntactic, semantic, boundary and state checks are specialised functional negatives.
- **Rights negatives (who):** the action and data are perfectly valid, but the actor lacks the authority — a role that isn't allowed, a visitor who isn't logged in, another user's data, a blocked user or one whose rights were revoked.

For each path, ask both questions: "what could be wrong here?" and "who must not be able to do this?". If the answer is specified, it's a scenario; if the source mentions it but doesn't specify it, it's a `@to-confirm` scenario; if it isn't mentioned at all, it's at most a charter. Two rights negatives are basic enough to always include when the feature has logged-in users or personal data: a visitor who isn't logged in, and another user's data.

Tag rights negatives with both `@negative` and `@authorization`, so a run of all negatives includes them and a run of all authorization tests includes the allowed cases too. In an authorization outline, put the allowed and refused rows in separate `Examples` blocks and tag the refused block `@negative`.

Every negative test, on either axis, checks three things in its `Then` steps: the action is refused, nothing has changed (no partial save, no side effects such as emails sent), and the actor gets the right feedback (a clear message, a login prompt, or no indication that someone else's data exists).

For syntactic and semantic checks, go field by field through what is specified: every specified format gets its syntactic checks, and every specified rule that relates fields or data gets its semantic checks. Fields that are mentioned without a format get `@to-confirm` syntactic suggestions from the element hints.

Guidelines:
- Boundaries and input variations go in one `Scenario Outline` with an `Examples` table, not in many near-identical scenarios.
- Test each business rule independently; one failing rule should fail one scenario.
- Cover every acceptance criterion in the source at least once. If an acceptance criterion produces no scenario, say why.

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

**Third person, consistent actors.** Use the personas from the actors and rights section and keep them consistent across the feature. No "I" unless the existing feature files already use first person — then match them.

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

## Actors and rights

Scenarios use a fixed set of example personas, each with one role, so readers instantly know what someone may do. If the project or the existing feature files define their own roles or personas, use those instead and keep the same idea: one persona per role, used consistently.

Default personas:

| Persona | Role | Rights (default) |
|---|---|---|
| a visitor | Not logged in | Public pages only; may log in, register and request a password reset |
| Anna | Customer (regular user) | Read and change her **own** data only |
| Bram | Customer (second user) | Same rights as Anna; used to test access to **someone else's** data |
| Chris | Employee / support | Read customers' data; change it only where the feature allows; no settings or user management |
| Dana | Manager / approver | Everything Chris can, plus approve, reject and see reports for their team |
| Eva | Administrator | Manage users, roles and settings; may be denied business actions if the feature separates admin from business rights |

Use emails like `anna@example.com` and `bram@example.com`. Put the persona and role in the `Given` (`Given Chris is logged in as an employee`), never implicit.

**Rights matrix.** For a feature with restricted actions, first write down which roles may perform each action (from the requirement). This matrix becomes the authorization `Examples` table. If the source names roles or restricted actions but not who may do what, write a suggested `@to-confirm` matrix using the default rights of the personas, mark each cell that is assumed, and list it as an open question.

**Simple authorization tests.** For every restricted action with specified rights, cover:

1. Each role that is allowed → the action succeeds.
2. Each role that is not allowed → the action is refused, nothing changes, and the user sees a clear message (or the option isn't offered at all, as the requirement says).
3. A visitor (not logged in) → redirected to log in or refused.
4. Bram trying Anna's data → refused, and preferably without revealing that the data exists.

Rights changed or account blocked during a session is usually unspecified; leave it to the rights-in-practice charter unless the source defines it.

Write these as one `Scenario Outline` per action with a role column:

```gherkin
@authorization
Scenario Outline: Only authorised roles can refund an order
  Given <persona> is logged in as <role>
  And Anna has a paid order "ORD1001"
  When <persona> refunds order "ORD1001"
  Then the refund is <result>

  Examples: allowed
    | id    | persona | role      | result | reason       |
    | RF01 | Dana    | a manager | done   | allowed role |

  @negative
  Examples: refused
    | id    | persona   | role              | result  | reason                       |
    | RF02 | Chris     | an employee       | refused | not allowed                  |
    | RF03 | Anna      | a customer        | refused | customer can't refund        |
    | RF04 | Eva       | an administrator  | refused | admin has no business rights |
```

Test the right itself, not only the button: a refused role should also be refused when the action is attempted another way (a direct link, an API call), if the requirement covers that. Mention it as a `@manual` or open question when it can't be expressed in the scenario.

## Exploratory testing

Gherkin scenarios check what was specified. Many bugs live in what nobody specified: timing, concurrency, interruptions, odd data, environments. Alongside the scenarios, propose a short set of exploratory **charters** for the feature, based on the heuristics in `references/exploratory-heuristics.md`. Read that file whenever you write charters.

- Write each charter in the form: **Explore** <area or flow> **with** <resources, data, conditions or persona> **to discover** <the risk or information you're looking for>.
- Pick the 4–8 heuristics with the highest risk for this feature, not all of them. Say briefly why each one matters here.
- Charters cover risks the source doesn't mention at all, and deeper exploration of `@to-confirm` areas. Name the open question in the charter so exploring it leads to an answer.
- Give each charter an id (`PR-X01`…), a suggested timebox (30, 60 or 90 minutes) and the persona(s) to use.
- Charters are not Gherkin. Put them after the feature file under `# Exploratory charters:` as comments, or in the reply or overview as a separate list, depending on where the scenarios are going.
- When exploration finds a bug or an unspecified behaviour, turn it into a new scenario (tagged with its coverage type, plus `@regression` once fixed) or an open question, so the finding doesn't depend on someone remembering it.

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

## Plan level

Scenarios and test cases say *what* to check. The test plan says *how much, with what, and what is left*. Produce it after the cases, for both directions. It is tool- and repo-independent: if the project has its own plan template, use that for layout and keep the content below.

**1. Traceability matrix (one row per test case).** Columns:

| Column | Content |
|---|---|
| id | The test case id (`PR01`) |
| ref / basis | The AC number or contract scenario it comes from (`AC2`, `S3`). For derived cases also the quoted basis, for risk-based cases the risk and its source |
| origin | `contract`, `derived` or `risk-based` |
| technique | Derived cases only: boundary, state, rights, timing, error handling or path variant |
| title / coverage type | Scenario title and coverage tag |
| type | Test level: E2E, API/integration, unit, component or manual. Choose per case, not per feature: not every Gherkin line deserves E2E |
| existing coverage | Link to an existing automated test or case that already covers it, or `none` |
| evidence | Filled at execution: result and where the proof lives |

**2. Coverage summary.** State plainly:
- AC covered / total, and each uncovered AC with the reason (not testable as written, open question, out of scope).
- Contract scenarios with no AC (an undocumented rule or scope creep: ask).
- Derived cases: count by technique, listed apart from contract cases.
- Risk-based cases: listed apart, with their risk source; not counted as AC coverage.
- Cases blocked on open questions (`@to-confirm`, `<TBD>`).
- Cases that duplicate existing coverage and are skipped or linked.

**3. Impact and risk.** Note what else the change touches and how risky each area is. How the impact is found depends on the project (code graph, dependency tool, team knowledge); this skill only requires that the source of the impact scope is named.

**4. Strategy and exit criteria.** Per area: the test type chosen and why. Exit criteria: all contract cases pass, derived cases pass or are triaged, no open question left that blocks a case, no unexplained flaky retry.

**5. Open questions** gathered from all steps (vague AC, AC and scenario conflicts, `<TBD>`s, unspecified rights), each with who should answer.

## Tags

Put tags on the line above `Feature`, `Scenario`, `Scenario Outline` or `Examples`. Lowercase, kebab-case.

- **Coverage type** (required on every scenario): one of the tags in the coverage table.
- **Suite** (optional): `@smoke` for the few critical happy paths, `@regression` for the full set.
- **Traceability**: the ticket key in the form `@<ticket-key>` (the project's actual key) on the feature or scenario it comes from, when known.
- **Status**: `@wip` for unfinished scenarios, `@manual` for scenarios that won't be automated.
- **Origin**: `@derived` on every case that extends the contract (see Derived cases), `@risk-based` on every case that comes from a named risk (see Risk-based cases). Contract cases carry no origin tag.
- **Confirmation**: `@to-confirm` for suggested scenarios whose expected behaviour isn't specified yet. Remove the tag once the team confirms the scenario, or delete the scenario if it's rejected.
- Feature-level tags apply to all scenarios; don't repeat them on each scenario.
- Don't invent extra tag categories; if a project already uses its own tags, follow those.

## Language

- Default: English keywords and English step text.
- If the project, the existing feature files or the user uses Dutch, write in Dutch with `# language: nl` as the very first line, and use the Dutch keywords throughout (`Functionaliteit`, `Achtergrond`, `Scenario`, `Abstract Scenario`, `Voorbeelden`, `Gegeven`, `Als`, `Dan`, `En`, `Maar`).
- Never mix languages within one feature file. Keep domain terms the business uses as-is, even in the other language.

## Files and structure

- One feature per file, named after the feature in kebab-case: `password-reset.feature`.
- Group files by domain/area in folders, not by coverage type.
- Order scenarios: happy path first, then alternate paths, negative, syntactic, semantic, boundary, authorization, state, error handling.
- `Rule:` blocks (Gherkin 6+) are optional. Don't add them by default; scenarios describe behaviour. Use them only when the user asks for them or the project's existing feature files already use them.

## Review checklist

Before delivering, check:
- [ ] The direction is stated. In backward mode the contract Gherkin is unchanged.
- [ ] Every derived case is tagged `@derived`, sits in its own block, quotes its basis, names its technique and has an expected result that needs no decision (otherwise it is `@to-confirm`).
- [ ] Every risk-based case is tagged `@risk-based`, sits in its own block and names its risk and the source of that risk.
- [ ] The traceability matrix has one row per test case with ref, origin, type and existing coverage, and the coverage summary reports uncovered AC and the contract/derived split.
- [ ] The paths are listed, and every decision point has an alternate or exception scenario.
- [ ] Every acceptance criterion is covered, and the happy path exists.
- [ ] Specified behaviour has normal scenarios; mentioned-but-unspecified behaviour is `@to-confirm` with `<TBD>` and an open question; nothing is presented as a requirement that wasn't one.
- [ ] Every path was checked on both negative axes, functional (what) and rights (who); each negative checks refusal, no change, and feedback.
- [ ] Where roles are specified, each restricted action has a rights matrix and allowed / denied scenarios.
- [ ] Every Examples table has `id`, input, expected and `reason` columns, and each row changes one thing.
- [ ] Each scenario has exactly one `When` and observable `Then`s.
- [ ] No UI mechanics (clicks, ids, CSS selectors, URLs) in steps.
- [ ] Background holds only shared `Given`s, ≤ ~4 steps.
- [ ] Repeated data variations are an Outline, not copies.
- [ ] One language per file, with `# language:` when not English.
- [ ] 4–8 exploratory charters target this feature's biggest unspecified risks.
- [ ] Open questions / `<TBD>` placeholders are listed after the feature.

See `references/example.feature` for a complete example.
