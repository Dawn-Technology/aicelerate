# Readiness Rubric and Finding Format

Used by [`prepare-ticket`](../SKILL.md). Score the draft once, after [Challenge](../SKILL.md#5-challenge). Use the same checks to say whether the original ticket was ready.

---

## Readiness Checks

| # | Check | Passes when |
| --- | --- | --- |
| 1 | **Intent** | It says why this is wanted, not only what to do, and what is true afterwards, with a way to check that from outside |
| 2 | **Scope and size** | One outcome that can be delivered and accepted on its own, with explicit boundaries. No discovery is needed first, and any necessary split has been made, not only proposed |
| 3 | **Facts, dependencies, and sources** | The full ticket and every comment were read. Every fact the draft relies on has evidence. Every prerequisite is available, or has a settled contract to build against. The implementer can open every required source, and it agrees with the decisions made |
| 4 | **Decisions** | No decision is an [open point](handoff.md#open-points) |
| 5 | **Criteria and rules** | Every requirement has testable criteria for the main case and for the edge cases and failures that matter. Nothing the ticket asked for is missing. Required contracts, compatibility promises, and limits are explicit. Challenge found no remaining counterexample |
| 6 | **Definition of done** | It says what to demonstrate, what must keep working, and any documentation, existing-data, or rollout condition. Test commands need not be named. Work only a person can do is a manual step, not a criterion |

Part of a check that concerns something the work does not touch, such as dependencies when there are none, passes.

These cases are easy to get wrong:

- **A corrected claim does not block.** Once the draft no longer relies on it and the scope is settled, it is history.
- **Explaining why a fact is unknown does not establish it.** A person can change the scope so that the fact no longer matters. They cannot vote it true.
- **Naming a dependency does not satisfy it.** An unavailable capability blocks even when its ticket and owner are known. An unfinished one does not, if its contract is settled and the work can be built and verified against it.
- **A bad title never blocks.** Rewrite it from the opening.
- **Length never blocks.** A complete ticket that is too long is ready, and the report says it is long.
- **Missing permission to save never blocks.** It leaves a ready draft unsaved.

---

## Result Rules

- **Ready to build** — every check passes.
- **Blocked on {gap}** — any check fails. Name the gap that decides it, what would close it, and its owner. List every one under *Still open, do not build yet*.
- **Already done** — the outcome already exists, so the checks do not apply.
- **Answered** — the ticket is a question and the description answers it, so there is nothing to build and the checks do not apply. A question that lacks a needed fact is blocked on that fact. A choice still to be made does not block it: report Answered and name the choice.

Say separately whether the original ticket was ready, with the main reason if it was not. The result describes the draft; an unsaved draft does not make the ticket ready.

---

## Finding Format

For the report's *What you should know* and for a feedback comment. Two short paragraphs, in the skill's [voice](../SKILL.md#voice), without ids, severity labels, or category names:

```text
**{The problem, as a short claim.}** {The evidence, with its path or source, or why there is none.}
→ {The one action, imperative.} {*Owner*, only when it is not the person reading.}
```

> **The refund exclusion claim is wrong.** The description says refunds are already out of the payout total; `src/Payout.php:88` adds them back after the filter runs.
> → Correct the claim, then confirm that the intended change stays the same. *Ticket author.*

> **Nothing says what a customer sees when the payment provider stops answering.** Elsewhere in payments the charge is retried twice and the customer hears the outcome later (`src/Payments/Charge.php:61`); this ticket is silent.
> → Decide: keep the charge alive and tell them once we know, or fail it in front of them and let them start again? Recommend keeping it alive, since the rest of payments already promises that. Changing this later changes what customers see.

A blocking decision follows [How to ask](../SKILL.md#how-to-ask). For missing evidence or a prerequisite, say what must be obtained; do not invent options for a fact.

In a feedback comment, group findings under these headings, most important first. The report needs no groups, and leaves out blocking findings because the description already lists them.

| Group | Means |
| --- | --- |
| **Still open, do not build yet** | Nobody should start until this is settled. [Keep this heading word for word](handoff.md#a-blocked-ticket), or its Dutch version |
| **Filled in for you** | The new description closes a gap in the original. Say what closed it. Nothing to do unless the reader disagrees |
| **Worth a look** | Small and optional |

When the description is saved in the same run, the comment points to it instead of repeating its open points. When it is not saved, the comment is the only place they are written down, so list every one.
