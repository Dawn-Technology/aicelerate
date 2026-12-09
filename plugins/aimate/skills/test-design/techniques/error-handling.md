---
id: error-handling
title: A dependency fails
origin: derived
status: stable
cost: low
ask:
  - id: failure-rule
    q: Does the source state what happens when a dependency, service or step fails, times out or returns bad data?
  - id: dependency-named
    q: Does the source name an external system, service, email, payment or integration without stating what happens when it fails?
applies:
  specified: [failure-rule]
  mentioned: [dependency-named]
---

# Error handling

Covers a dependency that fails, times out or returns bad data: the user sees a sensible result and nothing is half saved.

- Tag `@error-handling`. Check the three things of every negative: the action is refused or degraded as specified, nothing is half done, the actor gets the right feedback.
- A dependency that is named but whose failure is not specified gives a `@to-confirm` case with `<TBD>`.
- **Basis:** the sentence naming the dependency or its failure behaviour.
