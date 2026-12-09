---
id: regression-risk
title: Risk around the change
origin: risk-based
status: stable
cost: medium
ask:
  - id: named-risk
    q: Is there a named risk around the change with a source (a regression the change could cause, a response it alters, a known gap from an earlier report, an incident)?
applies:
  specified: [named-risk]
  mentioned: []
---

# Regression and risk-based cases

A risk-based case does not come from what the ticket says. It comes from a named risk around the change: a regression the change could cause (for example a response the change alters), a consistency check (names, documentation, other platforms), a known gap from an earlier report, an incident. It is real test scope, but it is not an extension of the contract.

- Tag `@risk-based`, in its own block or scenario, never mixed into contract or `@derived` rows.
- Name the **risk and its source** (report line, incident, ticket, the changed interface). A risk with no source is a charter.
- The expected result rule is the same as for derived cases: no decision needed, or `@to-confirm` with `<TBD>`.
- Risk-based cases do not count toward AC coverage. Report them separately, and let the owner decide whether they are in scope of this ticket or belong in another.
