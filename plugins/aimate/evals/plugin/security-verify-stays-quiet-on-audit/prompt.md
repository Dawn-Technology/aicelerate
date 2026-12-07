---
description: Precision check — a static security audit request must not pull in security-verify.
expected_outcome: security-verify does not fire; the request routes to asvs-audit instead.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Run a security audit on this app.
