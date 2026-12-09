# Keeping the plan in a plan store

A plan store is wherever a project keeps plans, cases and results between runs: a folder of files, a test management tool or a tracker. `plan-tests` knows no store. It writes the plan in the chat or in the place the user names. When the project has a store, the plan is handed over as written, and the store keeps what the trace needs.

| The plan has | The store keeps |
|---|---|
| Criterion id `AC<n>` | That id, and next to it the criterion's own code from its source when the source has one (a number or label in the ticket). A store that keys on the source's code uses it and falls back to `AC<n>`. Never renumber. |
| Case id | The id as given. It is stable: never reused, never renumbered, and a case whose behaviour changes keeps its id. |
| Kind | `contract`, `derived` or `risk-based`. Only contract cases count as criteria coverage. |
| Technique | For a derived case, the `id` of the technique card the `test-design` skill used. |
| Layer | One or more of unit, API, browser, device, manual, per case. |
| Source version | The version of the ticket or source the plan was made from (a date or revision), so a changed criterion shows the plan as out of date. |
| Existing test | The link to the test that already covers the case. |
| Status | Proposed until the product owner or ticket owner accepts it. |

Alongside the plan the store may keep the applicability table from the `test-design` scan: which techniques were considered, and for each whether it applied, was suggested or was not applicable.

## What the store does not do

- It takes the plan as given. It does not check again whether the criteria are testable (`prepare-ticket`), choose techniques again (`test-design`) or trace what the change touches again.
- Results it records are reported against the case ids of the plan, in the pass, fail or not tested terms of the shared evidence rules of `test-pr-guide`.
