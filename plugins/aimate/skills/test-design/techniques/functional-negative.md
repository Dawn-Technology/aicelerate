---
id: functional-negative
title: What the system must refuse
origin: derived
status: stable
cost: low
ask:
  - id: refusal
    q: Does the source state something the system must refuse or prevent because of the situation or input (wrong credentials, a cancelled flow, an action not possible at this point)?
  - id: refusal-named
    q: Does the source name a restriction or an error without stating what the refusal looks like?
applies:
  specified: [refusal]
  mentioned: [refusal-named]
---

# Functional negative

The action is refused because of the situation or input: wrong credentials, invalid or conflicting data, an action not possible in the current state, a cancelled or interrupted flow. Syntactic, semantic, boundary and state checks are specialised functional negatives; use their cards for the data variations and this one for the rest.

Tag `@negative`. Every negative checks three things in its `Then` steps: the action is refused, nothing has changed (no partial save, no side effect such as an email sent), and the actor gets the right feedback (a clear message, a login prompt, or no indication that someone else's data exists).

- **Basis:** the sentence stating what must be refused.
