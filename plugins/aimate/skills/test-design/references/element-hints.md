# Element hints

Generic pointers for what to test when the source **mentions** an element but doesn't fully specify it. Use them to write suggested `@to-confirm` scenarios: pick the hints that fit, put `<TBD>` where the expected result would be a guess, and list the open questions. When the source does specify the behaviour, use the hints only to check nothing specified is missed.

Pick only the hints that fit the feature. These are pointers, not a checklist to fill.

## Contents
- Inputs: text, name, email, phone, postcode/address, number, amount, date/time, IBAN/ids, password, free text, file upload, choice/list
- Behaviour: limits, statuses, duplicates, roles and rights, notifications, external systems, search and lists, delete/edit

## Inputs

**Any input field**
- Required: empty, only spaces. Optional: left empty works.
- Leading/trailing spaces trimmed or not.
- Maximum length (boundary: max, max+1) — ask if not given.

**Name**
- Diacritics, apostrophe, hyphen, prefixes (`Zoë`, `O'Brien`, `van der Berg-de Vries`).
- Single character; very long.
- How it's shown back (capitalisation kept?).

**Email**
- Missing `@` or domain; spaces; uppercase (case-insensitive?).
- Already in use (duplicate) — semantic.
- Plus-addressing (`anna+test@example.com`) accepted?

**Phone number**
- National vs international format (`06…`, `+31 6…`), spaces and dashes, too short/long.
- Landline vs mobile allowed?

**Postcode / address**
- Format per country (NL `1234 AB`: with/without space, lowercase letters).
- Postcode and house number combination exists — semantic.
- House number additions (`12a`, `12-2`).

**Number / quantity**
- 0, negative, decimals when only integers make sense, very large.
- Decimal comma vs point.
- Relation to other data (quantity ≤ stock) — semantic.

**Amount / money**
- 0, negative, more decimals than allowed, very large.
- Rounding and VAT; totals consistent across screens and documents.
- Currency, thousand separators.

**Date / time**
- Format, impossible dates (`31-02`), leap day.
- Past/future allowed? (birth date in future, appointment in past) — semantic.
- Start before end; period edges (first/last day, midnight).
- Time zone and summer/winter time if times matter.

**IBAN, customer number, order number, other ids**
- Format and checksum (syntactic) vs exists and belongs to this user (semantic + rights).
- Leading zeros, spaces, lowercase.

**Password**
- Length limits, required character types, spaces.
- Not equal to old password, email or name — semantic.
- Shown masked; not in URLs, emails or logs.

**Free text / comments**
- Very long, line breaks, emoji, pasted formatted text.
- Markup-like text (`<b>`, `{{ }}`) shown literally, not executed.

**File upload**
- Allowed types (and wrong type with right extension), maximum size (max, max+1), empty file.
- File names with spaces and special characters; same file uploaded twice.
- Who can see/download it afterwards — rights.

**Choice / dropdown / checkbox**
- Default value; nothing chosen when required.
- Options depend on other choices or on role — semantic/rights.
- Value no longer valid (option removed since draft was saved) — state.

## Behaviour

**Limits and thresholds** (max per day, credit limit, capacity)
- Just under, exactly at, just over.
- When does the counter reset? (period edge)

**Statuses / lifecycle** (draft, submitted, approved, cancelled, expired)
- Which actions are allowed in each status; the action in a status where it's not allowed.
- Going back to an earlier status; final statuses can't change.

**Duplicates / uniqueness**
- Creating the same thing twice; case and spacing variants counted as the same?
- Double submit.

**Roles and rights**
- Allowed role, refused role, visitor, someone else's data (see actors and rights).
- If no matrix is given: suggested matrix from default persona rights, cells marked as assumed.

**Notifications** (email, SMS, push)
- Sent to the right person, once, in the right language, with working links.
- Not sent when the action is refused or fails.

**External systems / integrations**
- Unavailable, slow, error or unexpected response.
- No half-saved state; user can retry; no duplicate effect on retry.

**Search, lists and overviews**
- No results, one, many (paging); sorting and filtering at the edges.
- Only shows data the user may see.

**Edit and delete**
- Edit by owner vs others; concurrent edit.
- Delete: confirmation, related data, can it be restored, still visible in history.
