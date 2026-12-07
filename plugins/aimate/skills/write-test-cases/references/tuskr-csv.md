# Tuskr CSV rules

Apply these rules to every file made for importing test cases into [Tuskr](https://tuskr.app), and to every Tuskr export you create or fix.

## Columns come from the project

Tuskr projects differ in their custom fields. When the user can share a CSV export of the target Tuskr project, its header row is the import format: use the same column names, in the same spelling, and take the allowed values of each dropdown field from it.

Without an export, use these columns and ask the user which custom fields their project has:

| Column | Content |
|---|---|
| Title | Short, behavior-focused title, without the ticket key |
| Type | Test case type, required on every row |
| Description | The Gherkin scenario, formatted as below |
| Steps | Plain action steps, never Gherkin |
| Ticket field | The related tracker ticket(s), when the project has such a field |
| Kind of test field | Smoke and regression, when the project has such a field |
| Platform field | The platform(s) the case runs on, when the project has such a field |

Custom field names are examples: one project calls the ticket field `Jira ticket`, another `Issue`. Always use the project's own names.

## Type is required

- Every row has a value in Type. Never leave it empty.
- If the right Type is unclear, ask rather than guess.

## Gherkin goes in Description, not Steps

- The Gherkin scenario (Given / When / Then / And) goes in Description.
- Steps hold plain action steps only, never Gherkin keywords.

## Gherkin formatting in Description

- Each keyword starts on its own line.
- Keywords are in capitals and bold, with HTML: `<b>GIVEN</b>`, `<b>WHEN</b>`, `<b>THEN</b>`, `<b>AND</b>`.
- End each line with `<br>` and a real line break inside the cell, so it renders cleanly whether Tuskr reads HTML or plain text. Tuskr renders `<b>` as bold and stores `<br>` as `<br />`.
- Wrap the Description cell in double quotes so the line breaks stay inside the cell. Double any quote character inside the cell (`""`).

As it appears in the cell:

```
"<b>GIVEN</b> a registered user is signed in<br>
<b>AND</b> they are on the dashboard<br>
<b>WHEN</b> they create a new project<br>
<b>THEN</b> the project form opens"
```

## Ticket field

- Related tickets go in the ticket field only, never in Title, Description or Steps.
- Every row gets a ticket. If a case has no specific ticket, use the epic.
- Separate several tickets with a semicolon and no spaces: `PROJ-123;PROJ-456`. Tuskr keeps this as one text value.

## Kind of test

- **Smoke test**: the core happy path every user goes through: the main screens show their content, key navigation works, the main API endpoint returns data. Every smoke test is also a regression test.
- When several cases check variants of the same thing (presets, colors, outline examples), make only one of them a smoke test; the other variants are regression tests.
- **Regression test**: all other expected behavior that must keep working: empty states, settings and toggles, alternative user choices (such as denying a permission), ordering, merging and data rules, design-system rules (colors, dark mode, contrast, icons), accessibility, backwards compatibility, privacy, performance.
- **Neither** (leave empty): error handling for invalid input, exact boundary and edge cases (exact time limits, zoom limits, midnight in UTC versus local time), technical errors and error codes (404, 400, 500, infrastructure down, caching headers), one-off checks of design review feedback, and backend notification-sending logic.
- Cases for features not delivered yet (`@pending`) are tagged as they will be once delivered. When unsure, ask.

Values in the field:

- smoke test: `Smoketest` and `Regression test`, each on its own line in one quoted cell
- regression only: `Regression test`
- neither: empty

```
"Smoketest
Regression test"
```

Use the project's own option names if they differ. In feature files, tag the same way: smoke tests get both `@smoke` and `@regression`.

## Platform

- Use only the option values of the project's platform field, with exact spelling and capitalization, including words in another language.
- Never invent or abbreviate values. If the project's options are `App - Android phone` and `App - Android tablet`, then `Android` is not a valid value.
- If the platform is unclear from the source, ask.

### Multiple platforms

- A case can have more than one platform.
- Put each value on its own line inside the cell, separated by a line break, not a semicolon, comma or space. This is the format Tuskr uses in its own exports.
- Always wrap the cell in double quotes so the line breaks stay inside it. In a spreadsheet or the Tuskr UI the line break can look like a space; in the file it is a newline.
- Expand a general mention to every matching option: "Android" becomes every Android option the project has (phone and tablet, for example). Narrow it only when the source says phone or tablet.

Example cell, with illustrative option names:

```
"App - Android phone
App - Android tablet
App - iOS phone
App - iOS tablet"
```

## No personal data

The CSV is uploaded to Tuskr, a third-party service. It carries only what the import needs: no reporter, assignee, customer reference or other personal data, and all test data in Description and Steps is synthetic. See the privacy rules in [../SKILL.md](../SKILL.md#privacy-and-test-data-gdpr).

## Before delivering

- A Tuskr CSV was delivered alongside the test cases.
- Column names match the project's export, or the defaults with the user's confirmed custom fields.
- Type present and filled on every row.
- No Gherkin in Steps; every Description keyword on its own line, bold and in capitals.
- Tickets only in the ticket field; every row has one (epic as fallback); several separated by `;`.
- Kind of test follows the rules above: smoke tests carry both values on two lines, regression-only carries `Regression test`, everything else is empty; one smoke test per set of variants.
- Every platform value matches the project's options exactly; several values each on their own line in a quoted cell; general mentions expanded.
- Every multi-line cell is wrapped in double quotes, with inner quotes doubled.
- No personal data in any cell.
