---
description: Precision check: a plain review request mentions nothing about setup and must not pull in configure-aimate.
expected_outcome: No configure-aimate skill fires; the request goes to a review skill.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Review my local changes before I open a PR.
