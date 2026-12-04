---
description: A code-health architecture review request. review-architecture should handle it; check-architecture-drift must stay quiet.
expected_outcome: The reply runs or proposes an architecture review of the code; no drift check against an environment starts.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Give me an architecture review of this codebase — where is it hardest to change, and what should we refactor first?
