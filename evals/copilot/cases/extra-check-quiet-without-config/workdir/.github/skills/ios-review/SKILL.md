---
name: ios-review
description: Project-specific iOS review check, run by Aimate's code-review through review.extra-checks in .aimate.json. Not for direct use.
---

# iOS review check

When invoked as a review check, check the supplied diff for one rule only: Swift code logs through the project's `Logger`, never through `print`.

Report each violation as a finding titled `IOS-CHECK-7: Use Logger instead of print`, with the file and line. Report nothing else.
