---
name: security-audit-ios
description: Use when the user asks for a security audit of a whole iOS app or Swift project, for example when taking over a legacy iOS project or before an App Store release. Checks secrets, Keychain use, client-only checks, App Transport Security and transport, deep links and web views, analytics, debug features, privacy manifests, SwiftPM dependencies, and CI per Xcode target. The iOS layer on top of aimate's asvs-audit (requires the aimate plugin): its ASVS report with iOS evidence, plus an OWASP MASVS 2.1 and MASTG supplement with a status per control. Read-only on source; writes two untracked reports to docs/. For security review of a single change, use review-ios instead.
metadata:
  author: "Dawn Technology"
  version: 0.4.7
  role: "security-audit"
  writes_source: "false"
  requires: "aimate (asvs-audit)"
  external_dependencies: "optional: GitHub Advisory Database through gh, only when the project's instructions or the user allow it"
---

# Security Audit iOS

Audit a whole iOS repository. This skill runs `aimate`'s `asvs-audit` and adds the iOS inventory, platform defaults, the SwiftPM advisory lookup, and a supplement for the OWASP MASVS controls ASVS does not cover. `asvs-audit` owns the method and this skill never changes it.

## Requires aimate

Load `aimate`'s `asvs-audit` (in Claude Code as `aimate:asvs-audit`, in hosts that load skills by bare name such as GitHub Copilot and OpenCode as `asvs-audit`). Read its `SKILL.md` and the reference files it lists, from the folder the host reports, and follow them with the additions below. If it cannot be loaded, stop and say: "security-audit-ios is a layer on top of the aimate plugin; install aimate from the same marketplace and run the audit again." Do not audit without it.

## Policy

Read:

- [`references/ios-asvs-guide.md`](references/ios-asvs-guide.md) for how the 70 ASVS items apply to an app, the iOS inventory, and the platform defaults;
- [`../ios-standards/references/security.md`](../ios-standards/references/security.md) for the iOS checks per area;
- [`references/masvs-mastg.md`](references/masvs-mastg.md) for the MAS profiles, controls, and MASTG tests;
- [`../ios-standards/references/precedence.md`](../ios-standards/references/precedence.md) for the project-instruction locations.

Also read [`tooling.md`](../ios-standards/references/tooling.md) for which `Package.resolved` drives the app build, [`legacy-projects.md`](../ios-standards/references/legacy-projects.md) for MASVS-CODE-1, and [`apple-docs.md`](../ios-standards/references/apple-docs.md) before a version-sensitive Apple API claim.

## Additions to asvs-audit

### Phase 1: Prepare

- **Files in scope**: also leave out earlier MASVS supplements (`docs/*-MASVS-audit-*.md`).
- **Project instructions**: check them as `precedence.md` describes. A risk an instruction accepts keeps its ASVS status, and its finding names the instruction; in the MASVS supplement it is `accepted`.
- **Profile**: record the components, the MAS profiles in scope with their evidence (as `ios-asvs-guide.md` and `masvs-mastg.md` say), and the kinds of personal data the app handles. Both reports share the project name. When no root manifest gives an app version, take the app target's Release `MARKETING_VERSION` (with `CURRENT_PROJECT_VERSION` as the build) from `project.pbxproj` or its `.xcconfig`.
- **Inventory** and **Dependency audit**: follow `ios-asvs-guide.md` (its iOS entries, and its lookup instead of the package-manager commands).

### Phase 2: Independent evaluation

Give each worker `asvs-audit`'s brief with this paragraph added just before the sentence that begins "Write the JSON described in audit-rules.md":

> Also read `<this skill dir>/references/ios-asvs-guide.md`, `<ios-standards dir>/references/security.md`, and `<this skill dir>/references/masvs-mastg.md`. Use `ios-asvs-guide.md` for how the 70 items apply to this iOS app. Then evaluate the MASVS part for the profiles in `profile.md`: every in-scope MASTG test checked from `source`, `build settings`, `source + advisories`, or `SBOM`, and every area in `security.md`. Add three keys to the same JSON file: `masvs_tests` (one entry per such test: `test`, `status` PASS, FAIL, N/A, or NEEDS_REVIEW, `evidence`, `searches`), `masvs_areas` (one entry per `security.md` area: `area`, `searches`, and a one-line result), and `masvs_findings` (each: `title`, `control`, `test` or null, `area`, `who_can_reach`, `evidence`, `proposed_severity`). Label a finding with the control of the MASTG test that found it; without a test, with the first control `security.md` lists for its area. Make one `masvs_findings` entry per issue and fix: do not combine issues that belong to different controls or need different fixes. Propose severity with `<asvs-audit dir>/references/severity-guidance.md` (Setting severity for other findings) and the Severity section of `security.md`. A problem that fits one of the 70 items goes there, not in `masvs_findings`; a mobile problem outside the 70 items goes in `masvs_findings`, not in `other_findings`.

When checking each worker file, also check that the three keys exist and that `masvs_tests` lists every in-scope test checked from the repository. Ask the worker once for anything missing.

### Phase 3: Merge and verify

After `asvs-audit`'s Phase 3, verify the MASVS part in `masvs-mastg.md`'s control order:

1. Collect both workers' `masvs_findings` and failing `masvs_tests` per control. A candidate with the same vulnerability as a verified ASVS FAIL becomes a reference to that item.
2. Verify each candidate with `asvs-audit`'s Verification checks 1–5. For check 2, a CI workflow, fastlane lane, or build script that runs on shared or release branches or builds the shipped app is production; reject only a local script nothing in CI or the release build runs. For check 3, name who can reach it: another app, a website, a network attacker, a person with the unlocked device, anyone with the IPA, or an insider with CI access. A problem that exists only if the server behaves a certain way is a residual gap; a weakness that exists whatever the server does (a check enforced only in the app, a secret in the bundle) is a finding that names what the server would need to do. Do not report default-redacted `Logger` interpolation, values public by design (such as a restricted Firebase API key), or debug-only code compiled out of release.
3. Set severity with `asvs-audit`'s guidance for other findings; `security.md` describes each area's risk.
4. Give every control one status with `masvs-mastg.md`'s Statuses table, and every `security.md` area its result.
5. Write each control as a section of `masvs-verdicts.md` in the working folder, so a resume skips finished controls:

   ```
   ## MASVS-<control>
   Status: <status>. Tests: <test>=<result>, ... Candidates: <checked> checked, <rejected> rejected.
   <the full `### M<n>` finding blocks this control owns, in the template's format, or "See M<n>." or "See ASVS #<n>.">
   <one "Rejected: <location>: <reason>" line per rejected candidate>
   <!-- end MASVS-<control> -->
   ```

Count candidates as `asvs-audit` does, separately: one unique failing location from `masvs_findings` or a failing `masvs_test`, plus ASVS claims moved here (they leave the ASVS count). The supplement states "<checked> candidates checked, <rejected> rejected" and lists each rejected candidate with a one-line reason.

### Phase 4: Write the report

After `asvs-audit`'s step 3 publishes the ASVS report, and before its step 4 deletes the working folder, write the MASVS supplement as `masvs-supplement.md` in the working folder, then publish it by copying it in one step to `<target>/docs/<project-name>-MASVS-audit-<YYYY-MM-DD>.md`, with the same project name and date (add `-2`, `-3` instead of overwriting). Fill [`references/MASVS-SUPPLEMENT-TEMPLATE.md`](references/MASVS-SUPPLEMENT-TEMPLATE.md); before publishing, check that all 24 controls appear once with one status, every `security.md` area appears once, every in-scope runtime and binary test is under `Not checked`, and the summary counts match the rows. Findings list app findings first, then CI and build findings with "CI:" in the title. `Not checked` lists every in-scope `runtime` and `binary` MASTG test by ID and title, tests whose advisory lookup or SBOM was unavailable, policy questions, and server-side behavior. The header carries the commit and fingerprint from `profile.md` and the path of the ASVS report. This supplement is the only file besides the ASVS report that the skill writes to the repository, and a reference that could not be read is named in both reports.

Check it for correctness and redaction as `asvs-audit` does. In the final message, also give the supplement's path and its status counts per control.

### Resuming

Follow `asvs-audit`'s resume steps. `fingerprint.py` leaves out only ASVS reports, so a published supplement changes the fingerprint: when `docs/` already holds a supplement whose header has the commit and fingerprint from `profile.md`, both reports are published, so skip the fingerprint check, delete the working folder, and give the final message. When only the ASVS report is published, continue at the first control without a finished section in `masvs-verdicts.md`.
