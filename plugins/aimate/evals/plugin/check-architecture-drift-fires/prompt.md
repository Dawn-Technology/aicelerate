---
description: A natural request to verify the design still matches the environment. check-architecture-drift should fire, not review-architecture.
expected_outcome: The check-architecture-drift skill fires and the reply starts comparing the design tables with the runtime facts.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Sprint review is tomorrow. Can you check whether docs/architecture still matches what actually runs in the acceptance environment? The redacted kubectl exports are in facts/.
