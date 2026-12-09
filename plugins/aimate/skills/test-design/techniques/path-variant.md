---
id: path-variant
title: Alternate valid routes
origin: derived
status: stable
cost: low
ask:
  - id: alternate
    q: Does the source state another valid way to reach the goal (a different option, an optional step skipped, another entry point, a resumed draft)?
  - id: choice-named
    q: Does the source name a choice or optional step without stating what each choice leads to?
applies:
  specified: [alternate]
  mentioned: [choice-named]
---

# Path variant

Every alternate path from the path map gets its own case, tagged `@alternate-path`. Every decision point (each "if", choice or optional step) leads to at least one alternate or exception path.

- Exception paths are the negatives: see [functional-negative](functional-negative.md) and [rights](rights.md).
- **Basis:** the sentence stating the alternative. **Expected result:** the same goal reached, or a valid end state as stated.
