---
description: Precision check — a request for a manual test guide of a branch's diff must not pull in write-test-cases.
expected_outcome: write-test-cases does not fire; the reply works on a manual testing guide for the branch instead.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

How do I manually test the changes on this branch? Give me a step-by-step guide I can hand to our tester.
