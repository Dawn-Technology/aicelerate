# From ticket to tests: who does what

Status: proposal, for discussion on the pull request that adds this file. Last checked against the open pull requests on 2026-12-30.

Several skills turn a ticket into tests, some on main and some in open pull requests. Each is useful, but their descriptions overlap. This note fixes the division of labour so each PR can be shaped against it.

Three of the proposed skills are no longer planned for `aimate`. `plan-tests` (#96), `gherkin` (#99) and `test-design` (#100) were closed without merging, because a separate testing plugin is coming that brings the testing skills together in one place, next to `aimate`. The layers they covered still exist in the flow below; they are just not filled by this plugin.

## Layers

| Layer | Owner | Holds | Where |
|---|---|---|---|
| Criteria | `prepare-ticket` | making the criteria testable, as it does today | on main |
| Plan | the separate testing plugin | criteria register, trace both ways, layer per case, exit criteria | outside `aimate` (was #96) |
| Test design | the separate testing plugin | which techniques apply to a source, and the cases they produce | outside `aimate` (was #100) |
| Writing | the separate testing plugin | how a scenario is written: style, tags syntax, test data tables, files | outside `aimate` (was #99) |
| Rendering | `write-test-scenarios` | a manual test document for a ticket | #43 |
| Placement | `write-test-cases` | cases into an existing scenario library, IDs, priority tags | #92 |
| Export | inside `write-test-cases` today | a test-management import file | #92 |
| Evidence | `test-pr-guide/references/evidence-rules.md` | pass, fail, not tested; evidence per result | #97 |
| Execution | `test-pr-guide`, `test-pr-e2e`, platform runners such as `test-ios` | running the cases and reporting | on main |

The flow: criteria → plan → test design → writing, rendering or placement → execution and evidence.

The plan, test design and writing layers are optional: with only `aimate` installed, the flow goes from the criteria straight to rendering, placement or execution.

No layer redoes the work of the one before it. Whatever plans or renders tests takes its criteria and its scope from `prepare-ticket` when that skill prepared the ticket, and traces only what is missing; it does not re-check whether the criteria are testable or search again for what the change touches.

## Where each open PR fits

None of the open PRs has to change for this to work. Each already does one of these jobs; the note shows which, so the pieces can be read together.

- **#43 `write-test-scenarios`:** the rendering layer for a person. It reads the ticket through the tracker route, derives manual scenarios per criterion, flags what is unclear instead of inventing it, and writes a manual test document. Its own derivation (happy, edge, negative, regression) does the design step, so it works without any other skill.
- **#92 `write-test-cases`:** the placement layer. Its strength is searching the existing scenario library first, adding only what is new, and keeping IDs stable. Its Tuskr CSV is the export layer; it can stay in the same skill, and a separate export skill is an option later, not a precondition.
- **#97:** the evidence layer. It changes `test-pr-guide` and `test-pr-e2e`, and does not depend on the closed PRs.
- **#78:** a security audit. Security cases are its job, not that of a renderer or placer.

Already on main: the iOS runners (`test-ios`, #85), which load the base skills and add the platform on top; the accessibility audit (`wcag-audit`, #32); and the narrower `test-pr-e2e` description (#56).

Where two descriptions still claim the same request after merge (for example "test cases for a ticket" in #43 and #92), the routing matrix below will show it, and the maintainers can narrow a description then, with evidence.

## Where the skills still overlap, and where each overlap lives

None of this asks an author to change anything now; it says where the shared part lives once the pieces are in.

| Overlap | Where it shows | Lives in |
|---|---|---|
| Test cases for a ticket | #43 and #92 both answer to it | #43 for a document a person follows, #92 for cases that go into a scenario library. |
| Finding what is already covered | #43 reads existing code tests; #92 searches existing scenarios | Each its own: code tests for #43, the scenario library for #92. |
| Whether the criteria are testable | #43 flags vague criteria | `prepare-ticket`. Renderers take its criteria as given and send back what is unclear. |
| What the change touches | `prepare-ticket`'s own trace, and any skill that sets a test scope | `prepare-ticket`. Other skills trace only what is missing. |
| Tag and ID syntax | #92 teaches `@<PREFIX>-<NN>` | #92, for the library it writes to. |
| What a result may claim | `test-pr-guide`, `test-pr-e2e`, `test-ios` each report results | `test-pr-guide/references/evidence-rules.md` (#97). The `test-pr-e2e` skipped scenario is reported as not tested. |
| Security and accessibility cases | #78 and `wcag-audit` are audits; scenarios could also cover them | The audits. |

A Definition of Ready was proposed for `prepare-ticket` (#95) and withdrawn: the skill already traces dependents and already checks the ingredients, and a with-and-without comparison on six tickets found no difference.

## Checks that go with it

A routing matrix in `tests/triggers` (`matrix.json`, added in this PR): crossed prompts across the skills above, reported as OK, NEAR-TIE, WRONG or SKIPPED. A skill that is not in the plugin is ignored, so it works before and after any skill lands. It is advisory in CI and does not block a PR; `--strict` makes a wrong first answer fail.

The matrix still holds prompts for `plan-tests`, `gherkin` and `test-design`. Those with no other acceptable skill stay SKIPPED, because the skills will not be part of this plugin.

## Order

1. This note, with the routing matrix.
2. #97, #43 and #92, in any order, as their authors have them.

Version numbers are taken at merge time.
