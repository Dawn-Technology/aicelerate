---
description: A natural request to turn a ticket into test cases. write-test-cases should fire, not test-pr-guide or prepare-ticket.
expected_outcome: The write-test-cases skill fires and the reply starts mapping the ticket to a feature and searching existing scenarios.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Can you write the test cases for this story? Also give me the Tuskr import file.

As a registered user I want to mark an address as my default, so checkout picks it automatically.
- Only one address can be the default.
- The default address is shown first in the address list.
- Deleting the default address makes the oldest remaining address the default.
