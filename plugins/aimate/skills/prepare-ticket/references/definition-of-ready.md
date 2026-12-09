# Definition of Ready

What "ready" means for a backlog item before it goes into a sprint, and how [`prepare-ticket`](../SKILL.md) applies it. A ready item is complete, scoped, and clear with the minimum data needed to plan, estimate, commit, build, and release it.

The [readiness rubric](readiness-rubric.md) stays the only scoring instrument and decides the verdict. This file adds three things to it: which ingredients a ticket type needs, which stage of preparation the ticket has reached, and how impact and risk are established.

---

## How to apply it

- **Ingredients depend on the ticket.** Some stories need more, some less. An ingredient that does not apply is not-applicable with a reason, never a gap. Ingredients the team treats as implicit (code review, coding standards, linting) are named only when the ticket deviates from them.
- **Full compliance is not the goal; visible gaps are.** A ticket that lacks an ingredient is not hidden or padded. Each gap is reported with the action that closes it and who owns it.
- **The product owner owns the content.** Anyone, including this skill, may gather and propose acceptance criteria, rules, and risks. Mark every addition as proposed. The product owner accepts it, and until then it is not a decision.
- **Send back what is ambiguous.** A ticket whose intent cannot be read is returned with specific questions. Do not rewrite it into something the author did not mean.

---

## Stages

Readiness builds up. Name the stage the ticket has reached in the verdict, next to the verdict from the rubric.

| Stage | Reached when | What this skill does at it |
| --- | --- | --- |
| **Intake** | The intent is readable: who benefits, what they want, why. Large items are flagged for splitting | Check the story format and INVEST. Return ambiguous tickets with questions. For work that comes from an incident or issue, require the context and steps to reproduce |
| **Preparation** | The impact is known and the ticket carries criteria and risks | Trace the blast radius from the code. Propose acceptance criteria, risks, applicable rules, and high-level test cases, each marked as proposed |
| **Ready** | Every applicable ingredient is present and the rubric passes | Report `ready` or `ready-with-assumptions` |

Planning, estimating, and writing the refinement outcome back belong to other skills and meetings. This skill reports the stage and stops.

---

## Ingredients by ticket type

A user story follows "As a [user type], I want to [action] so that [goal]", with clear acceptance criteria, and the INVEST principles: independent, negotiable, valuable, estimable, small, testable.

| Ingredient | User story | Change from an issue or incident | Maintenance or support |
| --- | --- | --- | --- |
| Intent and goal | Required | Required | Required |
| Context and steps to reproduce (link, data, or steps) | When it came from an issue | Required | Required |
| Acceptance criteria that are functional and tied to the story | Required | Required | Required |
| Stakeholder acceptance criteria, beyond the end user | When applicable | When applicable | When applicable |
| Business rules, laws, or regulations | When applicable | When applicable | When applicable |
| Roles and rights check | When the change touches access | When the change touches access | When applicable |
| Content rules, such as styling and content guidelines of the CMS | When it touches site content or styling | When applicable | When applicable |
| Stable ids on GUI elements, so the interface can be tested automatically | When it adds or changes interface | When applicable | Not applicable |
| High-level test cases, adjusted to the blast radius | Required | Required | When applicable |
| Risks | When identifiable | When identifiable | When identifiable |
| Blast radius | Required | Required | Required |
| Documentation, what changed, and traceability of changes and versions | When applicable | Required | Required |
| For an incident: what the problem was, how it was fixed, and which measures prevent a repeat | Not applicable | Required | Required |

Architectural criteria, such as security, code review, and coding standards, count implicitly. Raise one only when the change puts it at risk, for example a change to roles and rights.

---

## Blast radius

The blast radius is what a change affects, where code is added, changed, or removed. It is what the test cases and the size estimate rest on, so establish it from evidence.

- Use the repository's code graph when the checkout has one, otherwise trace by search. Start from the code the ticket names, then follow callers and dependents outward. Where a graph tool offers a reverse-dependency query, use it.
- A graph is a map, not proof. Open each cited location and confirm it before it goes into the ticket. Tests are often missing from a graph, so search for them separately.
- Record what the trace found and what it could not reach, such as runtime-only wiring, other repositories, and configuration. An unreached area is a stated limit, not a clean result.
- Keep the findings in the ticket's Implementation notes, with the evidence commit, as discovery aids and not an edit plan.
- Carry what the trace shows into the criteria. An affected area with no covering criterion is a gap. An affected area with no test case gets a proposed one.

## Risks

Name a risk when the ticket or the trace makes it identifiable: data loss, a changed contract, a permission change, a shared component with many dependents, a dependency on another team. State the risk in product terms, who would notice, and what limits it. Do not list generic risks that apply to every ticket. A risk with no owner or mitigation stays visible as an open item.
