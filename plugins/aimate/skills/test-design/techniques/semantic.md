---
id: semantic
title: Business rules on data
origin: derived
status: stable
cost: low
ask:
  - id: rule
    q: Does the source state a business rule that relates data (fields to each other, a value to stored data, a quantity to a limit)?
  - id: rule-named
    q: Does the source name a relationship between data without stating the rule?
applies:
  specified: [rule]
  mentioned: [rule-named]
---

# Semantic

Covers input that is well formed but makes no sense or breaks a business rule: end date before start date, birth date in the future, quantity above stock, conflicting field combinations, a correctly formatted value that does not exist.

- Every specified rule that relates fields or data gets its semantic cases, each rule tested independently so one failing rule fails one case.
- Use the [element hints](../references/element-hints.md) for relations that are mentioned but not specified, as `@to-confirm` suggestions.
- Named `Examples:` block tagged `@semantic`; change one thing per row.
- **Basis:** the sentence stating the rule. **Expected result:** refused, with the specified message when there is one.
