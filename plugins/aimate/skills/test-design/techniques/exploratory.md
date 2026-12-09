---
id: exploratory
title: Exploratory charters
origin: charter
status: stable
cost: medium
ask:
  - id: flow
    q: Does the source describe a feature or flow that a person or a system goes through?
applies:
  specified: [flow]
  mentioned: []
---

# Exploratory charters

Gherkin scenarios check what was specified. Many bugs live in what nobody specified: timing, concurrency, interruptions, odd data, environments. Alongside the scenarios, propose a short set of exploratory **charters** for the feature, based on the heuristics in `../references/exploratory-heuristics.md`. Read that file whenever you write charters.

- Write each charter in the form: **Explore** <area or flow> **with** <resources, data, conditions or persona> **to discover** <the risk or information you're looking for>.
- Pick the 4–8 heuristics with the highest risk for this feature, not all of them. Say briefly why each one matters here.
- Charters cover risks the source doesn't mention at all, and deeper exploration of `@to-confirm` areas. Name the open question in the charter so exploring it leads to an answer.
- Give each charter an id (`PR-X01`…), a suggested timebox (30, 60 or 90 minutes) and the persona(s) to use.
- Charters are not Gherkin. Put them after the feature file under `# Exploratory charters:` as comments, or in the reply or overview as a separate list, depending on where the scenarios are going.
- When exploration finds a bug or an unspecified behaviour, turn it into a new scenario (tagged with its coverage type, plus `@regression` once fixed) or an open question, so the finding doesn't depend on someone remembering it.
