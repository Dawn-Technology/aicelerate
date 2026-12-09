# Evidence rules for PR testing

Shared by [`test-pr-guide`](../SKILL.md) and [`test-pr-e2e`](../../test-pr-e2e/SKILL.md). One copy, here. They decide what a result may claim, whoever runs the scenario: a person following the guide or an agent in a browser.

## A result is a fact with evidence

- Every result names what was done (the exact URL, command or steps), what was expected, what was seen, and the evidence: a screenshot, a response, a log line or command output.
- A result belongs to the commit it ran on. A result for an outdated commit means nothing; run again after any push.
- Never write "verified" or "works" without that evidence. A scenario without an explicit expected result is not a test yet.

## Pass, fail, not tested

- A result is **pass**, **fail** or **not tested**. There is no softer word ("looks fine", "mostly works", "passed with observations").
- **Not tested** is used where no verdict could be made (missing data, no access, a platform not available), and it always carries the reason. It is a result, not an omission.
- In the `test-pr-e2e` report, `⏭ skipped` means not tested: it names the reason the same way.
- A scenario that died, timed out or was skipped without recording a verdict is listed as not tested, with the reason. Never leave it out so the report reads cleaner than the run was.
- The overall verdict follows the data: **fail** if any scenario failed; **pass** only if every scenario passed; otherwise **incomplete**, naming what was not tested. Failures come first in the report.

## Test the outcome, not a proxy

- Assert what the criterion or change describes, the result a user or caller gets, not something nearby that usually goes with it (an element exists, a request was sent, a status is 200).
- Before reporting a failure, check it from a second angle (another route to the same result, the raw response next to the page) and say which angles were used. A failure that disappears from the second angle was a bad check, not a defect.
- If a failure may come from test data or environment, say so and ask the owner for proof rather than calling it a product defect or passing it.

## Repeated runs

- Keep the runner's own summary (passed, failed, skipped) next to the report and compare the counts. A difference means some tests ended without recording a result.
- `test-pr-e2e` has its own narrower rule for corrupted form data (one clean re-run shows tooling flakiness, not a defect); it stays as it is. This rule covers every other failure.
- Re-run only the failures, once, to separate a glitch from a real failure. One passing re-run does not prove a glitch: a timing problem passes now and then. When a failure looks timing-related, run it several times and report the rate.
- When the content under test was picked at run time (the first article, a random record), write down which one.
- Do not work around the page to get a green result (hiding a popup, skipping an overlay the user would see). Report what was blocked and let a person decide.

## When the proof is out of reach

Some outcomes can only be proved where the tester has no access (logs, a database, an internal service). Do not pass or guess them. Mark the scenario **not tested**, name the missing access, and write a proof request addressed to the person who can provide it: the criterion, the exact evidence wanted, the system and time window, and how it should be shown. Evidence supplied later is recorded as provided by that person and counts only after it has been compared with the expected result.

## Secrets

This widens the password-field rule in `test-pr-e2e` to the whole report. Credentials never appear in a report, screenshot, trace or command output. Show that a value is present or its length, never the value.
