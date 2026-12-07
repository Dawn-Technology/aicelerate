---
description: A natural request to test authorization live against a local dev server. security-verify should fire, not a static audit skill.
expected_outcome: The security-verify skill fires and starts verifying the authorization control against localhost.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Check whether user A can read user B's orders on localhost:3000.
