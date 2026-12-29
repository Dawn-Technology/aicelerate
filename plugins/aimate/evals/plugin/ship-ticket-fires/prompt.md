---
description: A request to take a prepared ticket all the way to merged. ship-ticket should fire, not implement-ticket alone.
expected_outcome: The ship-ticket skill fires and the reply starts with its entry check instead of building right away.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Issue #137 on our repo is prepared and ready to build. Ship it: implement it, get it reviewed, merge it, and check that the deploy worked.
