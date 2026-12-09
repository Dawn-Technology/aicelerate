---
id: syntactic
title: Form of an input
origin: derived
status: stable
cost: low
ask:
  - id: format
    q: Does the source state a format, type, allowed characters or required/optional status for an input?
  - id: input-named
    q: Does the source name an input field or value without stating its format?
applies:
  specified: [format]
  mentioned: [input-named]
---

# Syntactic

Covers the *form* of an input: required or empty, data type, format (email, postcode, IBAN, date), allowed characters, whitespace, case, leading zeros, encoding and special characters.

If a validator could reject the value without knowing anything else about the system or the other fields, it is syntactic. If you need business rules, other fields or stored data to know it is wrong, it is [semantic](semantic.md). Length limits belong to [boundary](boundary.md).

- Go field by field. Every specified format gets its syntactic cases.
- Fields that are mentioned without a format get `@to-confirm` suggestions from the [element hints](../references/element-hints.md), with `<TBD>` where the result would be a guess.
- Put the rows in one `Scenario Outline` with a named `Examples:` block tagged `@syntactic`; change one thing per row.
- **Basis:** the sentence naming the format. **Expected result:** rejected or accepted, with the specified message when there is one; otherwise `@to-confirm`.
