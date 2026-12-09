---
id: timing
title: Time, expiry and repetition
origin: derived
status: stable
cost: low
ask:
  - id: time-rule
    q: Does the source state behaviour tied to time (expiry, validity period, schedule, session length, order of events)?
  - id: time-named
    q: Does the source name a time-dependent element (link, token, session, schedule) without stating when it stops or starts?
applies:
  specified: [time-rule]
  mentioned: [time-named]
---

# Timing

Covers behaviour just before and just after a stated time: a link or code used on either side of its expiry, an action at the edge of a period, a session that ends in the middle of a flow.

- Use relative times in cases (`<now>`, `<now + 24h>`), never fixed dates.
- Tag `@timing`. Where a time is mentioned but not given, the case is `@to-confirm` with `<TBD>`.
- Open-ended timing and concurrency risks the source does not mention belong to [exploratory](exploratory.md), not here.
- **Basis:** the sentence stating the time rule.
