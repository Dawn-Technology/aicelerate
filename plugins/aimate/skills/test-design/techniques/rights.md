---
id: rights
title: Who may do what
origin: derived
status: stable
cost: medium
ask:
  - id: roles
    q: Does the source state which role or actor may or may not perform an action, or see data?
  - id: roles-named
    q: Does the source name a role, restricted action, login or personal data without stating who may do what?
applies:
  specified: [roles]
  mentioned: [roles-named]
---

The right path performed by the wrong actor: the action and data are valid, but the actor lacks the authority — a role that is not allowed, a visitor who is not logged in, another user's data, a blocked user or one whose rights were revoked.

Two cases are basic enough to always include when the feature has logged-in users or personal data: a visitor who is not logged in, and another user's data.

Tag rights negatives with both `@negative` and `@authorization`, so a run of all negatives includes them and a run of all authorization tests includes the allowed cases too. In an authorization outline, put the allowed and refused rows in separate `Examples` blocks and tag the refused block `@negative`.

Cover each case below with the three checks of a negative case (refused, nothing changed, right feedback); see [functional-negative](functional-negative.md).

## Personas, rights matrix and authorization cases

Scenarios use a fixed set of example personas, each with one role, so readers instantly know what someone may do. If the project or the existing feature files define their own roles or personas, use those instead and keep the same idea: one persona per role, used consistently.

Default personas:

| Persona | Role | Rights (default) |
|---|---|---|
| a visitor | Not logged in | Public pages only; may log in, register and request a password reset |
| Anna | Customer (regular user) | Read and change her **own** data only |
| Bram | Customer (second user) | Same rights as Anna; used to test access to **someone else's** data |
| Chris | Employee / support | Read customers' data; change it only where the feature allows; no settings or user management |
| Dana | Manager / approver | Everything Chris can, plus approve, reject and see reports for their team |
| Eva | Administrator | Manage users, roles and settings; may be denied business actions if the feature separates admin from business rights |

Use emails like `anna@example.com` and `bram@example.com`. Put the persona and role in the `Given` (`Given Chris is logged in as an employee`), never implicit.

**Rights matrix.** For a feature with restricted actions, first write down which roles may perform each action (from the requirement). This matrix becomes the authorization `Examples` table. If the source names roles or restricted actions but not who may do what, write a suggested `@to-confirm` matrix using the default rights of the personas, mark each cell that is assumed, and list it as an open question.

**Simple authorization tests.** For every restricted action with specified rights, cover:

1. Each role that is allowed → the action succeeds.
2. Each role that is not allowed → the action is refused, nothing changes, and the user sees a clear message (or the option isn't offered at all, as the requirement says).
3. A visitor (not logged in) → redirected to log in or refused.
4. Bram trying Anna's data → refused, and preferably without revealing that the data exists.

Rights changed or account blocked during a session is usually unspecified; leave it to the rights-in-practice charter unless the source defines it.

Write these as one `Scenario Outline` per action with a role column:

```gherkin
@authorization
Scenario Outline: Only authorised roles can refund an order
  Given <persona> is logged in as <role>
  And Anna has a paid order "ORD1001"
  When <persona> refunds order "ORD1001"
  Then the refund is <result>

  Examples: allowed
    | id    | persona | role      | result | reason       |
    | RF01 | Dana    | a manager | done   | allowed role |

  @negative
  Examples: refused
    | id    | persona   | role              | result  | reason                       |
    | RF02 | Chris     | an employee       | refused | not allowed                  |
    | RF03 | Anna      | a customer        | refused | customer can't refund        |
    | RF04 | Eva       | an administrator  | refused | admin has no business rights |
```

Test the right itself, not only the button: a refused role should also be refused when the action is attempted another way (a direct link, an API call), if the requirement covers that. Mention it as a `@manual` or open question when it can't be expressed in the scenario.
