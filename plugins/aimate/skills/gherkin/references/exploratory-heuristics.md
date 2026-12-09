# Exploratory heuristics

What often goes wrong and is rarely captured in Gherkin. Use this list to choose charters; for each feature pick the 4–8 areas with the most risk.

## Contents
1. Timing and sessions
2. Concurrency and repetition
3. Interrupted and non-linear flows
4. Data: odd, large and real-world
5. Dates, times and locale
6. Money and numbers
7. Rights in practice
8. Integrations and failures
9. Environment and devices
10. Accessibility and usability
11. Communication and side effects
12. Data lifecycle and history
13. Performance and volume

## 1. Timing and sessions
- Session expires in the middle of a form or multi-step flow: is input lost, is the action half-done, does the user end up back where they were after logging in?
- Logged in on two devices or browsers; log out or change password on one.
- Tokens, links and codes used just before and just after they expire.
- Actions scheduled at a specific time (midnight jobs, end of month).

## 2. Concurrency and repetition
- Double-click or double submit; pressing Enter and clicking at the same time.
- Two users change the same record at the same moment (last write wins? warning?).
- The same action in two tabs; the same link opened twice.
- Retrying after a timeout: does the action happen twice (duplicate order, double payment, two emails)?

## 3. Interrupted and non-linear flows
- Browser back, forward and refresh at every step, especially after submit.
- Opening a step's URL directly, bookmarking a mid-flow page, sharing a link with someone else.
- Cancelling halfway; closing the tab; resuming a saved draft after the underlying data changed.
- Steps done in an unexpected order or skipped.

## 4. Data: odd, large and real-world
- Names and addresses with diacritics, apostrophes and hyphens (`Zoë`, `O'Brien`, `van der Berg-de Vries`), very long names, single-letter names.
- Emoji, non-Latin scripts, right-to-left text, line breaks, tabs, leading and trailing spaces, pasted text from Word or Excel.
- Strings that look like code or markup (`<b>`, `' OR 1=1`, `{{ }}`, `../`) — do they show up literally and safely?
- Empty optional fields everywhere; every optional field filled to the maximum.
- Very large uploads, wrong file types with the right extension, files with special characters in the name.
- Existing or migrated data that doesn't meet today's validation rules.

## 5. Dates, times and locale
- Time zones (user, server, external systems), summer/winter time changes, leap years, 29 February, end of month, end of year.
- Date formats (`03/04/2026`: March or April?), first day of the week, 24-hour vs AM/PM.
- Dutch vs English formats: decimal comma vs point, thousand separators, postcode `1234 AB` with and without space, phone numbers with `+31`/`06`.
- Translations: missing texts, truncated labels, mixed languages on one screen.

## 6. Money and numbers
- Rounding (per line vs total), VAT calculations, discounts that bring a total to 0 or below.
- Negative values, zero, very large amounts, more decimals than the currency allows.
- Different currencies, and amounts that should be equal across screens, emails, invoices and exports.

## 7. Rights in practice
- Changing an id in the URL or request to reach someone else's data.
- Hidden or disabled buttons: is the action also blocked on the server?
- Rights changed or account blocked while the user is logged in.
- What other roles see in lists, search results, counts, exports and notifications (data leaking outside the main screen).

## 8. Integrations and failures
- External service slow, down, or returning errors or unexpected data; recovery after it comes back.
- Messages or webhooks arriving twice, late or out of order.
- Partial failure: step 2 of 3 fails — what state is left behind and can the user recover?

## 9. Environment and devices
- Different browsers, mobile vs desktop, small screens, zoom at 200%, landscape/portrait.
- Slow or flaky network, going offline mid-action.
- Cookies or local storage cleared, private mode, ad blockers.

## 10. Accessibility and usability
- Keyboard only: tab order, focus visible, no traps.
- Screen reader: labels, error messages announced, meaningful link texts.
- Contrast, not relying on colour alone, clear error messages that say how to fix the problem.

## 11. Communication and side effects
- Emails, SMS and notifications: correct recipient, language, content, links that work, no data from other users.
- Nothing sent when the action is refused or fails.
- Audit logs and history record who did what, including refused actions where required.

## 12. Data lifecycle and history
- Edit, delete, restore and archive: what happens to related records, links and reports?
- Deleted or deactivated users who still appear in history or assignments.
- Exports and reports after changes.

## 13. Performance and volume
- Lists with zero, one and thousands of items; paging and sorting at the edges.
- Search with many results, no results, and special characters.
- Many users doing the same thing at once (peak moments such as deadlines).
