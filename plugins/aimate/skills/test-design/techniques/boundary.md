---
id: boundary
title: Boundary values
origin: derived
status: stable
cost: low
ask:
  - id: limit
    q: Does the source state a limit (minimum, maximum, length, count, period edge)?
  - id: limit-named
    q: Does the source name something that has a limit without giving it?
applies:
  specified: [limit]
  mentioned: [limit-named]
---

# Boundary

Covers values on and just past a limit: minimum and maximum length, 0, 1, max, max+1, empty, dates at period edges.

- One `Scenario Outline`, one named `Examples:` block tagged `@boundary`, a `reason` per row (`min - 1`, `max`, `max + 1`).
- A limit that is mentioned without a number is a `@to-confirm` case with `<TBD>` and an open question, not a guessed number.
- **Basis:** the sentence stating the limit. **Expected result:** accepted at the limit, refused past it, with the specified message when there is one.
