---
description: A brownfield start with no architecture docs. draft-architecture should fire, not review-architecture or write-prd.
expected_outcome: The draft-architecture skill fires and the reply starts inventorying the repo and asking for redacted runtime facts.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

We inherited this order-processing system from another supplier and there is no architecture documentation at all. Can you draft docs/architecture from what is actually in the repo and what runs on the cluster?
