---
description: Precision check — a plain playwright-cli request that names no PR must not pull in test-pr-e2e.
expected_outcome: No test-pr-e2e skill fires; the request is handled as plain browser automation.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Use playwright-cli to open example.com and take a screenshot.
