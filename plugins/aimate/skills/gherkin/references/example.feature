# Source (example story): specifies a 24h one-time link, password of min 6 chars with a digit
# and no spaces, not equal to the old password or email, admin-only reset for others, a neutral
# reply for unknown emails, and behaviour when email is down.
# Mentioned but not specified: requesting a new link while an older one is still valid
#   -> suggested @to-confirm scenario below.
# Not mentioned: everything in the exploratory charters at the end.
# Paths:
#   Main:       reset requested from the login page -> link -> new password -> log in
#   Alternate:  reset started from account settings while logged in
#   Alternate:  user remembers the password and logs in with the old one before using the link
#   Exception:  unknown email, invalid email, invalid new password, expired link,
#               link already used, email service down
#   Rights:     visitor and every logged-in role may reset their own password via the link;
#               only a logged-in user may change their password in account settings;
#               only an administrator may trigger a reset for another user

@ticket-123
Feature: Password reset
  As a registered user
  I want to reset a forgotten password
  So that I can access my account again

  Background:
    Given a registered user "anna@example.com" with password "OldPass1"

  @happy-path @smoke
  Scenario: User resets her password via the login page
    Given Anna has requested a password reset from the login page
    When she sets the new password "NewPass1" using the reset link
    Then she can log in with "NewPass1"
    And she can no longer log in with "OldPass1"

  @alternate-path
  Scenario: User resets her password from account settings
    Given Anna is logged in
    And she has requested a password reset from her account settings
    When she sets the new password "NewPass1" using the reset link
    Then she can log in with "NewPass1"

  @alternate-path
  Scenario: An unused reset link stays valid after logging in with the old password
    Given Anna has requested a password reset
    And she has since logged in with "OldPass1"
    When she sets the new password "NewPass1" using the reset link
    Then she can log in with "NewPass1"

  @negative
  Scenario: Reset for an unknown email address reveals nothing
    When a reset is requested for "unknown@example.com"
    Then a neutral confirmation is shown
    And no reset email is sent

  Scenario Outline: The email address for a reset request is validated
    When a reset is requested for "<email>"
    Then the request is <result>

    @syntactic
    Examples: email format
      | id    | email            | result   | reason                  |
      | PR01 |                  | rejected | required field empty    |
      | PR02 | anna.example.com | rejected | missing @               |
      | PR03 | anna@            | rejected | missing domain          |
      | PR04 | ANNA@EXAMPLE.COM | accepted | case is not significant |

  Scenario Outline: The new password is validated
    Given Anna has requested a password reset
    When she sets the new password "<password>" using the reset link
    Then the new password is <result>
    And she sees the message "<message>"

    @boundary
    Examples: length
      | id    | password | result   | message                       | reason  |
      | PR05 | Abc12    | rejected | Use at least 6 characters     | min - 1 |
      | PR06 | Abc123   | accepted | Your password has been changed | min     |

    @syntactic
    Examples: allowed characters
      | id    | password | result   | message                        | reason                |
      | PR07 | abcdef   | rejected | Include at least one digit     | no digit              |
      | PR08 | Abc 123  | rejected | Spaces are not allowed         | contains a space      |
      | PR09 | Äbc123!  | accepted | Your password has been changed | accented and special  |

    @semantic
    Examples: business rules
      | id    | password         | result   | message                                  | reason              |
      | PR10 | OldPass1         | rejected | Choose a password you haven't used before | same as old password |
      | PR11 | anna@example.com | rejected | Don't use your email as password         | equals email        |

  @state
  Scenario Outline: A reset link can only be used while it is valid
    Given Anna's reset link <link state>
    When she opens the reset link
    Then she is told "<message>"

    Examples:
      | id    | link state                 | message                       | reason       |
      | PR12 | was requested 25 hours ago | This link has expired         | expired      |
      | PR13 | has already been used      | This link is no longer valid  | already used |

  @authorization
  Scenario Outline: Only an administrator can send a reset to another user
    Given <persona> is logged in as <role>
    And Bram is a registered customer
    When <persona> sends a password reset to Bram
    Then the reset is <result>
    And Bram receives <emails> reset email

    Examples: allowed
      | id    | persona | role             | result | emails | reason       |
      | PR14 | Eva     | an administrator | sent   | one    | allowed role |

    @negative
    Examples: refused
      | id    | persona | role        | result  | emails | reason                 |
      | PR15 | Chris   | an employee | refused | no     | not allowed            |
      | PR16 | Anna    | a customer  | refused | no     | someone else's account |
      | PR17 | Dana    | a manager   | refused | no     | not allowed            |

  @negative @authorization
  Scenario: A visitor cannot change a password through account settings
    Given a visitor who is not logged in
    When the visitor tries to change Anna's password through account settings
    Then the visitor is asked to log in
    And Anna's password is unchanged

  @state @to-confirm
  Scenario: Requesting a new link while an older one is still valid
    Given Anna has requested a password reset 1 hour ago
    When she requests another password reset
    Then she receives a new reset link
    And the older link is <TBD: still valid or invalidated>

  @error-handling
  Scenario: Email service is unavailable
    Given the email service is unavailable
    When Anna requests a password reset
    Then she is told to try again later
    And no reset link is stored

# Open questions:
# - <TBD> Exact expiry period of reset links (assumed 24 hours).
# - <TBD> Exact wording of validation messages (placeholders used above).
# - <TBD> Does a new reset request invalidate older links? (see @to-confirm scenario)

# Exploratory charters:
# - PR-X01 (60 min, Anna): Explore the reset flow with two tabs, refresh and back
#   to discover double resets, reused links or a reset left half-done.
#   Why: the link is one-time and state changes mid-flow.
# - PR-X02 (30 min, Anna): Explore the reset link with timing around expiry and a
#   session expiring on the new-password page to discover lost input or wrong messages.
#   Why: expiry is time-based and easy to get off by one hour (time zones, DST).
# - PR-X03 (60 min, Anna and Bram): Explore requesting resets in quick succession and
#   for the same account from two devices to discover which link stays valid and
#   whether older links are invalidated.
# - PR-X04 (30 min, a visitor): Explore the reset email with different mail clients and
#   languages to discover broken links, wrong language or leaked data.
# - PR-X05 (60 min, Chris, Eva): Explore admin-sent resets via URLs and direct requests
#   to discover whether refused roles are blocked on the server, not just in the UI.
# - PR-X06 (30 min, Anna): Explore the new-password field with pasted text, emoji,
#   diacritics and keyboard-only use to discover input handling and accessibility issues.
