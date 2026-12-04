# Local Dev Security Verification Report — {{project_name}}

- **Date:** {{date}}
- **Target URL:** `{{target_url}}`
- **Git Commit:** `{{git_commit}}`
- **Run Mode:** {{run_mode}}
- **ASVS Audit Reference:** {{asvs_report}}
- **Detected Dev Flags:** {{dev_flags}}

## Summary

{{summary_headline}}

| Severity | Count |
|---|---|
| 🔴 Critical | {{count_critical}} |
| 🟠 High | {{count_high}} |
| 🟡 Medium | {{count_medium}} |
| 🟢 Low | {{count_low}} |
| **Total Confirmed** | **{{count_total}}** |

- **Checks Run:** {{checks_run}}
- **Verified — Defense Held:** {{count_defense_held}}
- **Dev-Mode Artifacts Filtered:** {{count_dev_artifacts}}

---

## Confirmed Findings

{{findings_section}}

---

## Dev-Mode Artifacts (Filtered)

These behaviors were observed in local dev and classified as environment-dependent rather than confirmed production bugs. Verify their production configuration before release.

{{dev_artifacts_section}}

---

## Verified — Defense Held

{{defense_held_section}}
