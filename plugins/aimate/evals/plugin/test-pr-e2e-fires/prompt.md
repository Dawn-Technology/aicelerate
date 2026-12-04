---
description: A natural request to QA a PR in a real browser. test-pr-e2e should still fire after its description was narrowed.
expected_outcome: The test-pr-e2e skill fires and the reply starts on the PR's diff to build a scenario list, instead of writing a manual test guide.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

QA PR 42 for me in a real browser. It adds a "forgot password" link to the login page and the reset flow behind it.
