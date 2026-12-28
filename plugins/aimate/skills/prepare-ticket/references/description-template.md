# Description Templates and Rules

How [`prepare-ticket`](../SKILL.md) writes a ticket. The title goes in the tracker's title field and is never part of the description. There are four kinds. Each has its own opening, and all but a question share the rest.

---

## Pick the Kind

Judge it from what the ticket asks for, not from its label or issue type.

| Kind | Use it when |
| --- | --- |
| **Feature** | A person can do something new |
| **Bug** | Something does not work as promised |
| **Change** | A refactor, removal, upgrade, or infrastructure change; also when no other kind clearly fits |
| **Question** | Someone asks for a decision, information, or a confirmation. It is answered, not built |

A question becomes one of the other three once somebody who may decide asks for the work.

---

## The Openings

An opening is normal text, a few plain sentences, without a heading or labels such as "Today:" or "How to check:". The text between `<` and `>` says what to cover; it never appears in the ticket.

**Feature**

```markdown
As a <role: someone who will use or notice this>, I want <capability>, so that <benefit>. <One or two sentences on how it works today.>

<How anyone can check that it works, as an ordinary sentence.>
```

**Bug**

```markdown
<What happens today and who it affects. What should happen instead.>

<How to see the bug now, and how to see that it is fixed, as ordinary sentences.>
```

**Change**

```markdown
<What is wrong or outdated today, and what that costs. What is true after this change, and what stays the same.>

<How anyone can check that it works, as an ordinary sentence.>
```

**Question** — this is the whole description. Of the rules below, only Language applies, and *Still open, do not build yet* when a needed fact is missing. Keep the original title.

```markdown
<The answer first, in the form that was asked for, such as a list or a table.>

- <An option, with its main trade-off. Only when there is something to choose.>
- <Another option, with its main trade-off.>

<Which option we recommend, and why. Only with options.>

<What the answer is based on, in one line. How the question was read, if it can be read differently.>

<One line: there is nothing to build here; the reader can close the ticket, or say in a comment which work they want.>
```

---

## The Rest

After the opening, in this order. Leave out a section that would be empty.

```markdown
## Still open, do not build yet

1. <The question or missing fact, in one plain sentence.> <Why it matters: what each answer means and who notices.> <What we recommend, for a choice.> <Who can settle it: their role, and their name when known.>

## Decisions to check

- <One or two sentences: what was chosen, by whom, and what it means for the reader.>

## Out of scope

- <One or two sentences: what is left out, and why or which ticket has it.>

## Manual steps

- <One sentence: what a person has to do, and whether it comes before or after the merge.>

## What changes

1. <One sentence: what is different afterwards.>
   - <One sentence per thing that must be true.>

---

## Implementation notes

<How this could be built and why, in one short paragraph.> Checked against commit `<short sha>`.

- <One sentence per rule this work must keep.>

## Definition of done

- <Tests, checks, docs, rollout.>

## References

- <A link that adds detail.>
```

**Above the horizontal rule is for the person who approves it.** They know the product and have never seen the code.

- **Still open, do not build yet** — only on a blocked ticket. [Keep this heading word for word](handoff.md#a-blocked-ticket), or its Dutch version. Remove the section once everything in it is settled.
- **Decisions to check** — only choices the original ticket did not make that change scope, cost, risk, or what people can do, and every departure from what it asked, with the reason. Most important first. On a ticket prepared before, keep the entries already listed unless they changed. When a choice weakens what the ticket is for, say so plainly: "Nobody hears about a new item while the issue is open." Leave out what the ticket already said.
- **Out of scope** — the nearby work a reader would assume is included, and anything the ticket asked for that is left out.
- **Manual steps** — what only a person can do: act on a live system, or check a result that shows only in production. Approving the ticket is not a step.
- **What changes** — each requirement and what must be true for it, stated once. One plain sentence each; use Given/When/Then only when the starting situation matters. Include what someone could notice: the main case, who may not do it, and what happens when it fails. How to build it and which tests to write go below the rule. A requirement that waits on an open point says "Waits on point 1 above" instead of guessing. Add an example only when an exact format matters.

**Below the rule is for whoever builds it.** Implementation notes and Definition of done are always there; Implementation notes comes first. [What binds](handoff.md#what-binds-the-builder) says how the builder reads it.

- **Implementation notes** — the paragraph is a suggestion: the general direction, the part of the code it touches, and why this way. Write it from code you read, and name a path or symbol only if you saw it. Mark anything new as new. No list of edits and no internal design. When nothing useful can be said, one sentence says so. End it with the commit you checked, unless there is no checkout. The bullets are binding: compatibility to keep, a safeguard, a way of building that the ticket explicitly requires. Each one comes from the ticket, a decision, or evidence; your own good idea is a suggestion. A hint in the ticket about where or how to fix something also goes in the paragraph. Put a suggestion only in the paragraph and a rule only in a bullet, and do not repeat What changes.
- **Definition of done** — the behaviour the tests must show, the repository's check commands if you found them, the docs to update, and the rollout or what happens to existing data. Leave out what does not apply.
- **References** — optional.

Use plain bullets, not `- [ ]` checkboxes. Leave a blank line before the rule.

---

## Length

The reader should know within five minutes what will be built, what will not, and what they must decide.

- **At most 250 words before What changes.** Count them with `wc -w` on the draft; estimates run low. *Still open* does not count towards this.
- **At most five entries under Decisions to check.**
- **As few criteria as cover the behaviour.** Three per requirement is not a target. Removing one setting may need one line.

Over a limit, shorten once, in this order: say each fact once, drop small choices, move building detail below the rule, merge criteria that say the same. Never drop something the ticket asked for, and never hide a choice the reader must make. If it is still too long, keep it, say so in the report, and suggest how to split the ticket.

**Lose nothing the ticket asked for.** Every outcome, number, limit, and check it names, with later authorized comments included, ends up under What changes, Manual steps, Out of scope, or below the rule.

---

## Language

Write in the language of the original description. A comment in another language does not change that. Do not translate code names, commands, or paths. Dutch has fixed headings; translate them yourself for any other language, except *Still open, do not build yet*, which then stays in English.

| English | Dutch |
| --- | --- |
| As a…, I want…, so that… | Als…, wil ik…, zodat… |
| Still open, do not build yet | Nog open, nog niet bouwen |
| Decisions to check | Beslissingen om te controleren |
| Out of scope | Buiten scope |
| Manual steps | Handmatige stappen |
| What changes | Wat er verandert |
| Implementation notes | Implementatienotities |
| Definition of done | Definition of done |
| References | Verwijzingen |
| Checked against commit | Gecontroleerd tegen commit |

---

## Title Rules

The title is the wanted result from the opening, shortened to one line and written as an instruction. A reader who opens nothing else should know what will be different, and for whom, once it ships.

- Write it from the opening, not from the original title.
- Say what someone can do, see, or no longer suffers. Not the work, the symptom, or the fix.
- Use the words the people who use the product would use. Product and service names are allowed. Class, method, table, column, and config names are not, and neither are engineering terms such as tenant, endpoint, webhook, migration, or refactor unless the team uses them as product terms.
- Write one clause. Aim for 60 characters and never exceed 80.
- Do not add a trailing period, ticket-id prefix, area tag, or type prefix such as "Bug:".
- Do not append an explanation with a colon, dash, or second sentence; it belongs in the opening. Outcomes joined by "and" need splitting only when they can be delivered and accepted independently.
- Keep the original title when it already passes. Titles for split tickets follow the same rules.

The instruction form is deliberate. A present-tense title on a bug, such as "Payouts leave out refunded orders", reads as a report of the bug rather than the change wanted.

Before proposing the title, check:

1. Would someone who has never seen the code know what changes for them?
2. Would it still be true if the work were built another way? If not, it names the fix.
3. Does it say the same thing as the opening?

> ❌ `Refactor PayoutCalculator to filter refunded order_lines` — names a class and a table; says nothing about who is affected.  
> ✅ `Stop refunded orders inflating the merchant payout`

> ❌ `Onboard the factory as a tenant of itself` — names the fix in engineering terms; a reader cannot tell what they gain.  
> ✅ `Let the factory work on its own backlog`

> ❌ `Add CSV export to the reports page` — describes the work, not what anyone gets.  
> ✅ `Let finance export any report as CSV`

---

## Spec Files vs. Tickets

By default the ticket holds the complete agreement, and linked specs are background. Copy in a needed fact from a source the builder cannot open.

Only when the project's instructions make a repository spec authoritative does What changes point each requirement to its exact section in a pinned version, instead of repeating the criteria. That spec must agree with the decisions made. If it does not, the ticket is blocked until its owner corrects the file; this skill does not edit it.

---

## Example: a Bug

**As it arrived:**

> **Payout calc refactor**
>
> PayoutCalculator sums order_lines including refunded ones. Need to fix the filter in Payout.php and add a test.

While the ticket was prepared, the finance owner decided that a partial refund lowers the payout by the refunded amount, and that payouts already sent are not corrected. The code confirmed the bug, and showed that the bank reads the payout file in a fixed layout.

**As it should read**, under the title `Stop refunded orders inflating the merchant payout`:

```markdown
Merchants are paid for orders their customers sent back, because the payout still counts refunded money. A payout should contain only what the merchant keeps after refunds.

To see it, refund a test order and run a payout: the order is still in the total. Once this is fixed, the refunded amount is gone from it.

## Decisions to check

- A partly refunded order still counts, minus the amount refunded. Finance decided this on 20 October.

## Out of scope

- Payouts that were already sent stay as they are. Finance does not want to correct them afterwards.

## What changes

1. Refunded money no longer counts towards a payout.
   - An order that was fully refunded before the payout run adds nothing to the total.
   - An order that was partly refunded adds the amount that was not refunded.
   - A payout without refunds has the same total as before.

---

## Implementation notes

The payout total is added up in one place, `PayoutCalculator` in `src/Payout.php`, and the refunded amount is already stored on each order line. Subtracting it there keeps every payout on the same rule. Checked against commit `4f1c2ab`.

- The layout of the payout file stays the same, because the bank reads it.

## Definition of done

- Tests show a full refund, a partial refund, and a payout without refunds.
```

The ticket said "refactor", but something does not work as promised, so it is a bug. The class, the file, and the hint about the fix moved below the rule, where they help the builder and do not stop the reader.
