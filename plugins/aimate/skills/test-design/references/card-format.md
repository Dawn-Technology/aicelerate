# Technique card format

One file per technique in `techniques/<id>.md`. The front matter is the only part the scan reads. The body says how to produce the cases.

```yaml
---
id: boundary                 # kebab-case; also the tag (@boundary) and the plan's technique value
title: Boundary values
origin: derived              # derived | risk-based | charter
status: stable               # stable | experimental
cost: low                    # low | medium | high, relative; shown when offering an experimental card
ask:                         # closed questions about the SOURCE
  - id: limit
    q: Does the source state a limit (minimum, maximum, length, count, period edge)?
  - id: limit-named
    q: Does the source name something that has a limit without giving it?
applies:
  specified: [limit]         # applies when ANY listed ask is answered "specified"
  mentioned: [limit-named]   # suggested @to-confirm case when ANY listed ask is answered "mentioned"
delegate: wcag-audit         # optional: run this skill instead of writing cases
---
```

## Answers

Every ask is answered with exactly one of:

- `specified`: the source states it. Quote it.
- `mentioned`: the source names it but leaves the behaviour undefined. Quote it.
- `absent`: the source does not say anything about it.

## Result of a card

| Condition | Result |
|---|---|
| any ask under `applies.specified` is `specified` | applies: write normal cases |
| not the above, and any ask under `applies.mentioned` is `mentioned` | mentioned: suggested `@to-confirm` cases with `<TBD>` and an open question |
| neither | not applicable (for `origin: charter`, no charter from this card) |

`status: experimental` turns an applying card into `experimental: not opted in` unless the plan opted in. `delegate` turns an applying card into "run that skill". A card never produces cases for something the source does not mention.

## Rules for a card

- The asks are closed and answerable from the source alone with a quote. No ask depends on the code or on taste.
- `applies` uses only the card's own ask ids.
- The body states the expected-result rule: it follows from the basis alone, otherwise `@to-confirm` with `<TBD>`.
- The body says what the basis is (the quote to cite).
- A card has one technique. A second technique is a second card.
- Examples use synthetic data.

## Locations

1. `techniques/` of this skill.
2. The project's own folder, when the project's rules name one.
3. A folder a platform plugin hands over.

A later location replaces an earlier card with the same `id`.

## Adding a technique

Add one file. No other file changes: the scan lists the folders, the tag is the card id, and the plan's technique column takes the id.
