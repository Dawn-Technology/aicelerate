# Optional Capability Providers

These providers are optional. Detect them through the active host's skill and tool inventory. If several overlap, use the provider selected in the project instructions; otherwise prefer the first accepted provider relevant to the task and report the route used. Builds, tests, simulator interaction, and debugging use Xcode's own tools; see `tooling.md`.

| Capability | Exact skill/tool identifier | Source and licence | Selection |
| --- | --- | --- | --- |
| SwiftUI review | `swiftui-pro` | [`twostraws/SwiftUI-Agent-Skill`](https://github.com/twostraws/SwiftUI-Agent-Skill), MIT | Optional depth for the SwiftUI module |
| Swift Testing | `swift-testing-pro` | [`twostraws/Swift-Testing-Agent-Skill`](https://github.com/twostraws/Swift-Testing-Agent-Skill), MIT | Framework detail; company naming in `testing.md` wins |
| Accessibility | `ios-accessibility` | [`dadederk/iOS-Accessibility-Agent-Skill`](https://github.com/dadederk/iOS-Accessibility-Agent-Skill), MIT | Advisory depth; manual assistive-technology checks remain necessary |
| Apple and DocC documentation | `sosumi.ai` | [`NSHipster/sosumi.ai`](https://github.com/NSHipster/sosumi.ai), MIT | Last fallback in `apple-docs.md` and `tca.md`; no installation needed |

Do not install a provider during a review. Absence selects the standalone fallback and is not an error. Never allow an external provider's assumed deployment target, Swift version, architecture, or workflow to override project evidence.

## Licences

Content the skills read or link to:

- TCA documentation ([`pointfreeco/swift-composable-architecture`](https://github.com/pointfreeco/swift-composable-architecture)): MIT, read at the resolved version (`tca.md`).
- OWASP MASVS and MASTG: CC BY-SA 4.0; `security-audit-ios` maps them and links the test pages.
- [Appt](https://appt.org): text CC BY-SA 4.0, code samples MIT; link to them, do not copy them (`appt.md`).
- Apple documentation and Xcode tools: Apple's terms; quoted only as short references.

Adopt no skill or content with a non-OSI or restrictive licence without Legal approval. [`dpearson2699/swift-ios-skills`](https://github.com/dpearson2699/swift-ios-skills) is PolyForm Perimeter 1.0.0 (non-OSI, noncompete), although its `SKILL.md` frontmatter says MIT: do not copy from it. Do not fork an external skill to change company policy; write a small local reference instead. Projects record the optional providers they use in `AGENTS.md`, with a pinned version where upstream changes can break behavior.
