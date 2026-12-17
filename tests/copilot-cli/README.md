# Copilot CLI smoke tests

Status: GO — the spike established that the Copilot CLI installs aimate and its skills load and fire.

```bash
tests/copilot-cli/run-tests.sh
```

Requires the `copilot` CLI on PATH, authenticated (`gh auth status` logged in), with aimate installed: `copilot plugin install ./plugins/aimate` from the repo root. Three tests run: a free deterministic check that all 20 skills are listed by `copilot skill list`, a headless prompt asking for the available aimate skills, and a commit-flow fire test asserting the produced commit follows the write-commit-message rules (subject plus body). Copilot's non-interactive output is plain text, so fire assertions are on observable effects (the git commit) rather than a structured trace; that makes them less precise than the Claude Code equivalents.

Note: direct local-path plugin installs print a deprecation warning (1.0.98); a future Copilot release will require marketplace installs. Copilot marketplaces have their own format, so when that lands the repo needs a Copilot-compatible marketplace entry — tracked as an open point.

## Routing evals

```bash
RUNS=3 tests/copilot-cli/test-routing.sh
```

Spends Copilot credits, roughly 1–2 minutes per run. Each run gets a fresh git workdir and a pinned `--session-id`; the verdict comes from the `skill.invoked` events in `~/.copilot/session-state/<session-id>/events.jsonl`, and each case line lists the skills that were invoked across its runs.

The skill name sits in the event's `data.name` field on both versions we have logs from, 1.0.98 and 1.0.120 (next to `pluginName` and `pluginVersion`). Until 2026-12-04 the script grepped for `data.skillName`, which no recorded Copilot release writes, so it reported 0 fires for every case no matter what happened. The script now accepts `name` and `skillName`, with or without an `aimate:` prefix.

Fires per case (stay-quiet cases: how often the named skill fired, should be 0). The 2026-10-15 row re-scores the session logs of the original runs with the fixed detector; those runs were reported as 0 fires at the time.

| Date | Copilot CLI | aimate | decompose | commit-message | commit quiet on review | prepare-ticket | implement quiet on readiness | plan |
|------|------------:|-------:|----------:|---------------:|-----------------------:|---------------:|-----------------------------:|-----:|
| 2026-10-15 (re-scored) | 1.0.98 | 3.7.0/3.8.0 | 4/5 | 5/5 | 0/5 | 11/11 | 0/5 | 5/5 |
| 2026-12-04 | 1.0.120 | 4.8.0 | 3/3 | 3/3 | 0/3 | 3/3 | 0/3 | 3/3 |

## The spike (timebox: half a day)

1. Install the current GitHub Copilot CLI and record its version here.
2. Install aimate via the route the repo README documents for Copilot.
3. Run the CLI non-interactively (confirm the exact prompt flag against the installed release) and ask it to list available skills.
4. If skills load: ask one natural prompt per core skill and check whether the matching skill fires.

## Outcomes

Go: build `test-helpers.sh`, `test-skills-load.sh` and `test-skill-fires.sh` here, mirroring `tests/claude-code/`, and document which aimate capabilities are degraded on Copilot so those failures are expected-and-skipped rather than red.

No-go: record below what was tried, the versions, and what failed. Copilot coverage then falls back to the manual checklists in `tests/manual/`.

## Spike log

| Date | Copilot CLI version | aimate version | Outcome | Notes |
|------|--------------------:|---------------:|---------|-------|
| 2026-10-15 | 1.0.98 | 3.7.0 | GO | `copilot plugin install ./plugins/aimate` installed all 20 skills; `copilot skill list` shows them; a natural commit prompt produced a commit following the write-commit-message rules (subject + why-body, branch-key rule applied). Direct local installs are deprecated in favor of plugin@marketplace. |
