# MASVS Supplement Template

Write `docs/<project-name>-MASVS-audit-<YYYY-MM-DD>.md` with these sections, in this order. Header values come from `report-metadata.json` and `profile.md`, so they match the ASVS report; severity icons are `asvs-audit`'s.

```markdown
# OWASP MASVS 2.1 Supplement · Security Audit Report

**Project**: <project_name> · **App version**: <app_version> · **Git commit**: <git_commit_hash> · **Report date**: <YYYY-MM-DD>
**ASVS report**: `docs/<project-name>-ASVS-L1-audit-<YYYY-MM-DD>.md`
**Skill version**: security-audit-ios <version> on asvs-audit from aimate <version> · **Standards**: OWASP MASVS 2.1.0, MASTG iOS tests (retrieved <date>)
**Prepared by**: <model_provenance and execution_mode> · **Reviewed and finalized by**: _____________________

> **STRICTLY CONFIDENTIAL.** This supplement describes vulnerabilities in the application. Share it only with authorized stakeholders. It is a static review: the app was not built or run, and the IPA was not inspected.

## Summary
<controls per status: fail, accepted, pass, not checked, not applicable> · Findings: 🔴 Critical <n> · 🟠 High <n> · 🟡 Medium <n> · 🟢 Low <n> · Verification: <checked> candidates checked, <rejected> rejected.

## Baseline
- **Project instruction files**: <files and the rules applied, or "none">
- **Targets audited**: <targets with Info.plist, entitlements, privacy manifest>
- **Authentication model**: <accounts, tokens, app lock, or none>
- **Personal-data categories**: <categories>
- **Run constraints**: <advisory lookup allowed or not, other restrictions>
- **References read**: <files>

## Profiles
| Profile | In scope | Reason and evidence |   <!-- rows L1, P, L2, R -->

## MASVS coverage
| Control | Status | MASTG tests checked | Findings or ASVS references |   <!-- all 24 controls, masvs-mastg.md order -->

## Coverage
| `security.md` area | Result |   <!-- every area: findings / checked without findings (search) / not applicable (reason) -->

## Findings

### M<n>: <title>
- **Severity**: <icon> <level> · **Control**: MASVS-<control> · **Test**: MASTG-TEST-<n>, or none (area: <area>)
- **Locations**: `path:line` (`<quote>`), ...; for a missing control, where it should be and the search that shows it is absent
- **Who can reach it**: <attacker and path, or "not an attack (compliance)">
- **Impact**: <what they gain; what the server would need to do, when relevant>
- **Fix direction**: <direction>

<app findings first, then "CI: ..." findings; each group by severity>

## Checked and rejected
<location: one-line reason, or "None.">

## Not checked
- **Runtime and binary tests**: <MASTG-TEST-<n> title, ...>
- **Advisory lookup and SBOM**: <tests and the reason>
- **Policy questions**: <for example CODE-1 without a supported iOS range>
- **Server-side behavior**: <assumptions the findings depend on>
```
