# Release notes

## 0.1.0 (unreleased)

<!-- Set the date when this is merged to main. -->

First version of `aimate-ios`, an add-on to `aimate` for native iOS projects. Requires `aimate`: the review skills run `aimate`'s review skills with iOS depth added, and the audits use the output format of `aimate`'s `code-review`.

- `review-architecture-ios`: iOS layer on top of `aimate`'s `review-architecture` (no fallback copy of its method), with Swift module-graph and platform-health scripts.
- `ios-standards`: shared company iOS policy that the other skills read.

Builds, tests, and diagnostics use Xcode's own tools (Xcode 27 or later), with `xcodebuild` as fallback.
