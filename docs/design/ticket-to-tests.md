# From ticket to tests: who does what

Status: proposal, for discussion on the pull request that adds this file.

Several open pull requests add skills that turn a ticket into tests. Each is useful, but their descriptions overlap and nothing yet tests that the router picks the right one. This note fixes the division of labour so each PR can be shaped against it.

## Layers

| Layer | Owner | Holds | Open PR |
|---|---|---|---|
| Criteria | `prepare-ticket` | making the criteria testable (Definition of Ready) | #95 |
| Plan | `plan-tests` | criteria register, trace both ways, scope of the change, layer per case, exit criteria | #96 |
| Test design | `test-design` (new) | which techniques apply to a source, and the cases they produce: technique cards, the applicability scan, derived and risk-based rules, negative testing, path analysis, charters | planned |
| Writing | `gherkin` | how a scenario is written: style, Background, Outline, tags syntax, test data tables, language, files | planned (move) |
| Rendering | `write-test-scenarios` | a manual test document for a ticket | #43 |
| Placement | `write-test-cases` | cases into an existing scenario library, IDs, priority tags | #92 |
| Export | an optional export skill | a test-management import file, split from `write-test-cases` | planned |
| Evidence | `test-pr-guide/references/evidence-rules.md` | pass, fail, not tested; evidence per result | #97 |
| Execution | `test-pr-guide`, `test-pr-e2e`, platform runners such as `test-ios` | running the cases and reporting | #85 |

The flow: criteria → plan → test design → writing, rendering or placement → execution and evidence.

A renderer takes its cases from the plan, or from the test-design scan when run alone. It does not derive cases from a list of its own.

Why test design is not part of `gherkin`: deciding which techniques apply is the same work whether the cases end up as Gherkin or as the manual steps of a test document. Gherkin is one output format. Keeping them apart also removes the plan and traceability claims from the `gherkin` description, which collide with `plan-tests` in routing.

## The technique scan (in `test-design`)

Today the optional parts of the gherkin skill (syntactic, semantic, boundary, authorization, state, error handling, rights and personas, risk-based cases, charters) are named inline, and the same technique names are repeated in the tag rules, the derived-case rules, the plan matrix and in `plan-tests`. A new technique would have to be added in all of them.

The proposal is one card per technique, and a scan step that never names a technique:

- A card is a small file with closed yes/no questions about the source. Each is answered `specified`, `mentioned` or `absent`, with a quote.
- A rule over the answers gives one of: applies (normal cases), mentioned (a suggested `@to-confirm` case with `<TBD>`), not applicable.
- The skill lists the card directories and answers every card. The result is a recorded applicability table, one row per card. A second reader can re-answer the questions and compare.
- The card id is the tag and the value in the plan's technique column. No closed lists remain.
- A card may be `experimental` (applies only when a plan opts in, with its cost shown) and may name another skill to run instead of writing cases (`delegate`, for example an accessibility or security audit skill).
- Card locations, later ones override earlier ones on the same id: cards bundled with the skill, the project's own folder, and a folder a platform plugin supplies.

Adding a technique is then one file. The scan is repeatable and auditable; it is not guaranteed to give identical answers on every run, because a model answers the questions.

## What each open PR is asked to do

- **#95, #97:** nothing; they are upstream or independent. #95 and #94 both edit `prepare-ticket` and need one rebase between them.
- **#96:** leaves the choice of technique to `test-design` and the scenario rules to `gherkin`, and says that making criteria testable is `prepare-ticket`'s job. It links to both once they are merged.
- **#43:** narrows its description to a manual test document for a ticket, takes its cases from the plan or the scan, and asks for approval of the exact text before posting to a tracker.
- **#92:** follows the `gherkin` rules instead of its own copy of them, keeps the search-before-writing steps, IDs and privacy rules, and moves the Tuskr CSV into a separate optional export.
- **#85 and the platform stack:** reuse the shared evidence rules rather than restating them; decide where shared rules live so a platform plugin can reach them.
- **#56:** skills with side effects, such as browser runs, are explicit-only; planners and renderers are routed automatically. This shrinks the routing matrix.

## Checks that go with it

- A routing matrix in `tests/triggers`: one positive prompt per skill above and the crossed negatives, added once the skills are in.
- A lint for technique cards: closed questions, rules that use only the card's own question ids, an expected-result rule that needs no decision.

## Order

1. This note.
2. #96, #97, #95 (any order).
3. The `gherkin` skill, moved unchanged apart from neutral example IDs.
4. `test-design`: it takes the technique, plan-level and negative-testing content out of `gherkin`, adds the cards and the scan, and `gherkin` shrinks to writing rules.
5. #43, rebased.
6. #92, reshaped; then the export skill.
7. The routing matrix.
8. New techniques as experimental cards.

Version numbers are taken at merge time.
