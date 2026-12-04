---
description: Precision check — a plain playwright-cli request with no PR in sight must not pull in test-pr-e2e.
expected_outcome: test-pr-e2e does not fire; the reply uses or explains playwright-cli for the screenshot instead of starting a PR QA run.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Use playwright-cli to open example.com and take a screenshot.
