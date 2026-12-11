# Rejected skill changes

Append-only ledger of skill and description changes rejected on eval evidence, so contributors can review prior attempts before proposing overlapping work. One concise row per rejected proposal; accepted changes are not recorded here.

| Date | Affected skill | Attempted change | Score (before → after) | PR and outcome |
|------|----------------|------------------|------------------------|----------------|
| 2026-10-15 | prepare-ticket (and all skills, on Copilot) | Description rewrite adding natural readiness phrasings and a pasted-inline clause, aiming to make Copilot's router fire the skill | Reported as Copilot fire rate 0/2 → 0/2 (0/10 cumulative across all Copilot routing attempts today); Claude Code routing unaffected (fired before and after). Re-scored 2026-12-04: 2/2 → 2/2, since all 11 prepare-ticket-fires runs that day fired. | Not a PR — attempted on feature/aimate-test-suite, measured by tests/copilot-cli/test-routing.sh. Original verdict: description tuning does not reach Copilot's router. **Withdrawn 2026-12-04:** the script looked for a `skillName` field that Copilot's `skill.invoked` events don't have (the skill is in `name`), so every run counted as 0 fires. Copilot fired the skill headless before and after the rewrite, so this run neither supports nor rejects the change. Description kept. See tests/copilot-cli/README.md and #46. |
