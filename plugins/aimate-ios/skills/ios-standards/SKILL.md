---
name: ios-standards
description: Internal company iOS policy, loaded by other aimate-ios skills such as review-ios. Not for direct use; use review-ios for reviews.
metadata:
  author: "Dawn Technology"
  version: 0.1.8
  role: "internal-policy-foundation"
---

# iOS Standards

This internal foundation contains only company-owned policy. Load the references relevant to the task; prefer accepted external specialists for detailed framework guidance.

## Reference Selection

| Need | Read |
| --- | --- |
| Conflicting rules, company-standard deviation, or checking project instructions | `references/precedence.md` |
| Planning and making approved changes | `references/change-workflow.md` |
| Which architecture applies, MVVM + Coordinators checks, mixed patterns, layering, or actor isolation | `references/architecture.md` |
| Lists, scrolling screens, images, custom layouts, or SwiftUI update cost | `references/performance.md` |
| Project that imports `ComposableArchitecture` | `references/tca.md` |
| Secrets, Keychain, biometrics, logging, transport, deep links, web content, or other security-sensitive change | `references/security.md` |
| User interface, controls, text styles, colors, gestures, media, or forms, and whole-app accessibility audits against WCAG | `references/accessibility.md` |
| UIKit and SwiftUI accessibility code samples per WCAG criterion, for finding and fixing accessibility problems | `references/appt.md` |
| User-facing text, string catalogs, plurals, or locale-aware formatting | `references/localization.md` |
| Apple API availability, deprecation, or documentation | `references/apple-docs.md` |
| Existing UIKit, SwiftUI, XCTest, or mixed codebase | `references/legacy-projects.md` |
| XCTest, XCUITest, or Swift Testing | `references/testing.md` |
| Xcode, simulator, device, or host capability | `references/tooling.md` |
| Accepted optional capability providers | `references/capability-providers.md` |

Do not infer missing company Swift style rules. The earlier Ray Wenderlich/Kodeco-derived standard still needs to be recovered and reviewed.
