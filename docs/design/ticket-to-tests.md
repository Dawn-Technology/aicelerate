# From ticket to tests: who does what

Status: proposal, for discussion on the pull request that adds this file.

Several open pull requests add skills that turn a ticket into tests. Each is useful, but their descriptions overlap and nothing yet tests that the router picks the right one. This note fixes the division of labour so each PR can be shaped against it.

## Layers

| Layer | Owner | Holds | Open PR |
|---|---|---|---|
| Criteria | `prepare-ticket` | making the criteria testable, as it does today | on main |
| Plan | `plan-tests` | criteria register, trace both ways, scope of the change, layer per case, exit criteria | #96 |
| Plan store (optional) | a folder of files, a test management tool or a tracker | keeps plans, cases and the trace between runs; takes the plan as given and does not derive again | none |
| Test design | `test-design` (new) | which techniques apply to a source, and the cases they produce: technique cards, the applicability scan, derived and risk-based rules, negative testing, path analysis, charters | planned |
| Writing | `gherkin` | how a scenario is written: style, Background, Outline, tags syntax, test data tables, language, files | planned (move) |
| Rendering | `write-test-scenarios` | a manual test document for a ticket | #43 |
| Placement | `write-test-cases` | cases into an existing scenario library, IDs, priority tags | #92 |
| Export | inside `write-test-cases` today | a test-management import file | #92 |
| Evidence | `test-pr-guide/references/evidence-rules.md` | pass, fail, not tested; evidence per result | #97 |
| Execution | `test-pr-guide`, `test-pr-e2e`, platform runners such as `test-ios` | running the cases and reporting | #85 |

The flow: criteria → plan → test design → writing, rendering or placement → execution and evidence.

No layer redoes the work of the one before it. The plan takes its criteria and its scope from `prepare-ticket` when that skill prepared the ticket, and traces only what is missing; it does not re-check whether the criteria are testable or search again for what the change touches. `prepare-ticket` already traces dependents on its own, which is why a separate Definition of Ready was not needed.

Where a project keeps its plans in a store, the store sits behind the plan and nothing else changes: `plan-tests` still writes the plan, and the store keeps what the trace needs so it survives from one run to the next. That is the criterion's code from its source (with the plan's `AC<n>` as the fallback), a stable case id, the case kind, the technique id for derived cases, the layers per case, and a reference to the version of the source the plan was made from. `plan-tests` lists these in `references/plan-store.md`. The store reports results against the same case ids as the evidence rules (#97), and it does not re-check the criteria or choose techniques again.

A renderer can take its cases from the plan or from the test-design scan, so that coverage does not depend on one author's list of techniques.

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

## Where each open PR fits

None of the other open PRs has to change for this to work. Each already does one of these jobs; the note shows which, so the pieces can be read together.

- **#43 `write-test-scenarios`:** the rendering layer for a person. It reads the ticket through the tracker route, derives manual scenarios per criterion, flags what is unclear instead of inventing it, and writes a manual test document. Its own derivation (happy, edge, negative, regression) is one way to do the design step; when `test-design` exists it can use it, and nothing breaks if it does not.
- **#92 `write-test-cases`:** the placement layer. Its strength is searching the existing scenario library first, adding only what is new, and keeping IDs stable. Its Tuskr CSV is the export layer; it can stay in the same skill, and a separate export skill is an option later, not a precondition.
- **#85 and the platform stack:** the execution layer for iOS. They already follow the pattern used here: platform skills load the base skills and add the platform on top. The shared evidence rules (#97) are what their results are reported against.
- **#56:** explicit-only invocation fits the layers: skills that run things are explicit, planners and renderers are routed automatically.
- **#78 and #32:** audits that a technique card can delegate to (security controls, accessibility) instead of writing cases by hand.
- **#97, #96:** ours: evidence and the plan. #96 is being aligned with this note. Nothing here depends on a change to `prepare-ticket`; #94 edits it and that is for its author and the maintainers.
- **#93, #37, #42:** not part of this flow.

Where two descriptions still claim the same request after merge (for example "test cases for a ticket"), the routing matrix below will show it, and the maintainers can narrow a description then, with evidence.

## Where the skills still overlap, and where each overlap lives

Read from the open PRs. None of this asks an author to change anything now; it says where the shared part lives once the pieces are in.

| Overlap | Where it shows | Lives in |
|---|---|---|
| Deciding which cases exist (happy path, edge, negative, regression, plus the other techniques) | #43 derives its own four categories; `test-design` has them as technique cards among others | `test-design`. A renderer or a placer says "derive with `test-design`" and keeps its own layout. |
| Finding what is already covered | #43 reads existing code tests; #92 searches existing scenarios; `plan-tests` step 6 does both | `plan-tests` step 6, for code tests. #92 searching a scenario library is the library case of the same step. |
| Whether the criteria are testable | `plan-tests` and #43 both flag vague criteria | `prepare-ticket` (rubric check 7). Planners and renderers take its criteria as given and send back what is unclear. |
| What the change touches | `plan-tests` scope step and `prepare-ticket`'s own trace | `prepare-ticket`. The plan takes its Implementation notes and traces only what is missing. |
| Tag and ID syntax | #92 teaches `@<PREFIX>-<NN>`; `gherkin` teaches `PR01` without a hyphen so an ID is never mistaken for a ticket key | `gherkin`. A project's priority and smoke tags (#92) are a convention on top of it. |
| What a result may claim | `test-pr-guide`, `test-pr-e2e`, `test-ios` each report results | `test-pr-guide/references/evidence-rules.md` (#97). The `test-pr-e2e` skipped scenario is reported as not tested. |
| Security and accessibility cases | #78 and #32 are audits; the techniques could also write cases | The audits. A technique card delegates to them. |

A Definition of Ready was proposed for `prepare-ticket` and withdrawn: the skill already traces dependents and already checks the ingredients, and a with-and-without comparison on six tickets found no difference.

## Checks that go with it

- A routing matrix in `tests/triggers` (`matrix.json`, added in this PR): crossed prompts across the skills above, reported as OK, NEAR-TIE, WRONG or SKIPPED. A skill that is not in the plugin yet is ignored, so it works before and after any skill lands. It is advisory in CI and does not block a PR; `--strict` makes a wrong first answer fail.
- A lint for technique cards: closed questions, rules that use only the card's own question ids, an expected-result rule that needs no decision.

## Order

1. This note.
2. #96, #97 (any order).
3. The `gherkin` skill, moved unchanged apart from neutral example IDs.
4. `test-design`: it takes the technique, plan-level and negative-testing content out of `gherkin`, adds the cards and the scan, and `gherkin` shrinks to writing rules.
5. #43 and #92, as their authors have them.
6. The routing matrix (in this PR, advisory).
7. New techniques as experimental cards.

Version numbers are taken at merge time.
