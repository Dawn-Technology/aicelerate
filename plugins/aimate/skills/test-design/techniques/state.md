---
id: state
title: Behaviour that depends on existing data
origin: derived
status: stable
cost: low
ask:
  - id: state-rule
    q: Does the source state behaviour that depends on existing data or status (duplicate, empty list, expired, archived, locked, already done)?
  - id: state-named
    q: Does the source name a status, lifecycle or existing record without stating what happens in each state?
applies:
  specified: [state-rule]
  mentioned: [state-named]
---

# State

Covers duplicates, empty lists, expired, archived or locked items, and actions that were already done.

- One case per state the source names, tagged `@state`, with the state set up in the `Given`.
- For a flow with ordered statuses or transitions, check which transitions are allowed and which are refused.
- **Basis:** the sentence naming the state and its behaviour. **Expected result:** follows from that sentence; otherwise `@to-confirm`.
