# Release notes

## 0.1.0 (unreleased)

First version of `aimate-ios`, an add-on to `aimate` for native iOS projects. Requires `aimate`.

- `review-ios`: layer on `aimate`'s `review-pr`, `review-local`, and `code-review` that adds iOS checks, a build, and tests (through `test-ios`) to the same review.
- `test-ios`: builds and runs the tests affected by a change, or named tests, on a simulator.
- `review-architecture-ios`: layer on `aimate`'s `review-architecture`, with Swift module-graph and platform scripts.
- `summarize-project-ios`: onboarding overview and assessment of an iOS project.
- `security-audit-ios`: layer on `aimate`'s `asvs-audit`, with iOS evidence and an OWASP MASVS 2.1 supplement.
- `accessibility-audit-ios`: WCAG 2.2 A and AA audit of a whole app with [Appt](https://appt.org/en/docs/ios) code samples, and an optional automated audit in XCUITest.
- `fix-localization-ios`: scans localization, presents a fix plan, and fixes the approved items on a new branch.
- `raise-minimum-ios`: raises the minimum iOS version and removes code for older versions, after a confirmed plan.
- `ios-standards`: shared company iOS policy that the other skills read.
