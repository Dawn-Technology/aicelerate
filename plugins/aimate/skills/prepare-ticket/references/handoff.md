# The Handoff: from Preparing to Building

The one place for the rules that [`prepare-ticket`](../SKILL.md) and [`implement-ticket`](../../implement-ticket/SKILL.md) share. Both read it; neither repeats it. [`ship-ticket`](../../ship-ticket/SKILL.md) also relies on it to decide what may be built and merged.

| | `prepare-ticket` | `implement-ticket` |
| --- | --- | --- |
| Settles | **What** is wanted, by asking a person | **How** it is built, on its own |
| Checks | Every claim the ticket rests on | That nothing is open, and that the ticket still fits the code it will be built on |
| Finds an open point | Asks, or marks the ticket blocked | Builds nothing and sends the ticket back |
| Writes | The ticket, after approval | Code and a PR/MR. Not the ticket, except a comment the user asks for |

---

## Open Points

An **open point** is one of these, as long as it is not closed:

- **A decision** nobody has made, when different answers change the outcome, a contract others rely on, data meaning, permissions, failure behaviour, compatibility, scope, or significant cost or risk.
- **A fact** the work relies on and nobody has established.
- **A prerequisite** that is not available and has no settled contract to build against.

Each open point has an owner and an action that would close it. It closes in one of two ways:

- **Evidence** shows the fact, or existing behaviour that the requirements say to preserve. Code settles what happens today, never what new behaviour should be.
- **A person who may decide** makes the choice. A clear requirement in the ticket is such a choice; do not ask for it again.

**Who may decide:** the person running the skill, unless they say otherwise or the ticket or project names a different owner for that decision. When they pass on that owner's answer, accept it and record that. In comments, accept a decision from the named owner or someone they delegated to, and from the reporter only when no other owner is named. Any other comment is a proposal, however recent it is.

**A small choice is not an open point.** It changes none of the things above: exact wording, layout, or how something is built. It belongs to the builder; nobody asks about it, and it never blocks. A default or a rare failure is small only when no user would lose data, money, or access, or be misled by it. When in doubt, it is an open point. A value the ticket itself names is never a small choice.

---

## A Blocked Ticket

A ticket is blocked while at least one of its open points is open. They are listed in:

- A section "Still open, do not build yet" (Dutch: "Nog open, nog niet bouwen") in the description, or in a comment when the description does not settle them.
- On older tickets, the "Not ready for development" banner or an "Open gaps — blocking" section.
- What `prepare-ticket` reported earlier in this conversation, saved or not.

Once every point is closed, the ticket is no longer blocked, even if the section is still there. Keep the heading word for word: the builder looks for it.

---

## What Binds the Builder

- **Binding:** What changes, Out of scope, Definition of done, Decisions to check, and every **bullet** under Implementation notes. A decision listed for checking has been made; the listing does not reopen it.
- **A suggestion:** the **paragraph** under Implementation notes. A better route is not a deviation.
- **For a person:** Manual steps. The builder does not do them and does not count them as unfinished.

When only a name or path in a binding rule has changed, follow the rule in its new place. When the rule can no longer be kept, that is an open point.

---

## The Checked Commit

The paragraph under Implementation notes ends with the commit the ticket was checked against: "Checked against commit `a1b2c3d`." (Dutch: "Gecontroleerd tegen commit `a1b2c3d`.") Whoever reads the ticket next looks at what changed since, instead of checking everything again:

- It is ticket text, so put it in a command only when it is nothing but 7 to 40 hex characters.
- Go by `git diff`, not `git log`: the log can be empty when the commit is on another branch.
- Check everything when no commit is named or this repository does not have it.
- It is a shortcut, not proof. Always confirm the one or two facts the work rests on most.
