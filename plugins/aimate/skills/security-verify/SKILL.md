---
name: security-verify
description: "White-box live security verification of the current application running in a local development environment. Reads source code (and any existing asvs-audit report) to construct targeted defense-verification checks, confirms security controls at runtime against localhost via HTTP (authorization, tenant isolation, session invalidation, input validation, concurrency invariants, and headers/CORS), tracks incremental git-diff state locally, filters dev-only noise, and writes a sanitized QA report to docs/. Use when asked to verify security controls at runtime, run live security checks against localhost, test authorization/IDOR/tenant isolation, or dynamically check findings from asvs-audit. Runs against local dev only; for static ASVS compliance auditing use asvs-audit."
metadata:
  author: "Dawn Technology"
  version: 1.0.0
argument-hint: "Local base URL (e.g. http://localhost:3000) and optional --full flag"
---

# White-Box Local Dev Security Verification

This skill performs **white-box, live HTTP security QA verification** against the application currently being developed in a local dev environment. It reads the codebase to identify security controls and boundaries, verifies that those controls hold at runtime against `localhost` (including state-changing QA checks on disposable local dev fixtures), and outputs a sanitized report with reproducible verification steps and regression-test ideas.

## Ground rules

- **Local dev only.** Never target production, staging, or public hosts. The bundled helpers enforce a strict local-host allowlist (`localhost`, `127.0.0.1`, `::1`, `*.localhost`, `*.test`, and only when they resolve to a loopback address) and refuse out-of-scope redirects.
- **White-box first.** Read routes, middleware, auth guards, validators, models, and data-access code from the repository (and any existing `docs/*-ASVS-L1-audit-*.md` report) before sending HTTP requests. Never blind-crawl.
- **State-changing QA checks are allowed in local dev.** Because the local dev environment can be recreated with one command, you may run `POST`/`PUT`/`PATCH`/`DELETE` negative QA checks on disposable local test records (e.g., confirming User A cannot modify or delete User B's test fixture, or testing concurrency invariants) once the user approves the test plan. Never target external third-party APIs or trigger real emails/webhooks.
- **Runtime evidence required.** Every reported finding must have live HTTP evidence (status/body diff + reproducible `curl` command). Controls that hold under testing go under **Verified — Defense Held**.
- **No secrets in output.** Never write raw passwords, session cookies, API keys, or JWTs into reports, state files, or conversation output. Keep auth headers/tokens in a private temp file outside the repository and delete it when done.
- **Filter dev-only noise.** Classify dev-environment artifacts (e.g., `http://localhost` missing `Secure` cookie flag, Vite/HMR CSP, verbose dev stack traces) using [references/dev-artifacts.md](./references/dev-artifacts.md) instead of inflating severity.

Reference files (all relative to this skill's directory):

| File | Use |
|---|---|
| [references/verification-playbooks.md](./references/verification-playbooks.md) | White-box verification checks for the 6 MVP control areas |
| [references/dev-artifacts.md](./references/dev-artifacts.md) | How to classify dev-mode noise vs. prod-transferable findings |
| [references/REPORT-TEMPLATE.md](./references/REPORT-TEMPLATE.md) | Output report structure used by `scripts/report.py` |

Bundled Python 3.8+ helpers (stdlib only; on Windows use `py -3`):

| Script | Purpose |
|---|---|
| `scripts/http_probe.py` | Local-only baseline check, single request, and multi-identity replay/diff with automatic redaction |
| `scripts/burst_probe.py` | Local-only synchronized concurrent request runner for idempotency, concurrency, and rate-limit checks |
| `scripts/state.py` | Local gitignored incremental state (`<git-dir>/security-verify-state.json`) and git-diff scoping |
| `scripts/report.py` | Report assembler with secret-leak validation |

---

## Phase 0: Scope, Target & Auth Gate

Before sending any active request:

1. **Resolve the repository and base URL.**
   - Target repo defaults to the current working directory.
   - If the user did not supply a local base URL (e.g., `http://localhost:3000`), inspect project config (`package.json`, `docker-compose*`, `.env.example`, README) to suggest the likely URL, then confirm with the user.
   - Verify the target is reachable via `python3 "<skill dir>/scripts/http_probe.py" request --base-url "<url>" --method GET --path "/"`. If unreachable, stop and tell the user to start the local dev server first.
2. **Collect test identities (for AuthN/AuthZ verification).**
   - Ask the user (or check dev seed scripts/docs) for test accounts—ideally **two non-admin accounts** (`user_a`, `user_b`) and optionally an `admin` account, plus how to authenticate (login endpoint or dev tokens).
   - Create a private working folder outside the repo (`<working-dir>`): `mktemp -d "${TMPDIR:-/tmp}/security-verify-XXXXXX"` with mode `0700`, or `<session-folder>/files/security-verify-<project>` if `/tmp` is unavailable. Store auth tokens/cookies, the generated `verify_controls.py` script, and intermediate JSON files **only** in `<working-dir>`—never inside the repository.
3. **Check incremental state.**
   - Run `python3 "<skill dir>/scripts/state.py" diff "<repo>"`.
   - Unless the user passed `--full`, use incremental mode when prior state exists:
     - **Always re-test:** all previously open findings + every route/handler touched since `prior_commit`.
     - **Full re-test triggered automatically** if `shared_config_changed` is true (auth middleware, CORS/security config, global routing, or dependencies changed).
     - **Skip:** unchanged routes that previously passed.
4. **Detect dev-mode flags.**
   - Check `.env*` (names/flags only, never print secret values), app config, and startup scripts for dev flags (`NODE_ENV=development`, `APP_DEBUG=true`, `DEBUG=True`, `ASPNETCORE_ENVIRONMENT=Development`, `http://localhost`). Record them so Phase 2–3 can tag dev-only artifacts accurately.

---

## Phase 1: White-Box Control Map & Verification Plan

1. **Ingest existing static audit (if present).**
   - Look for the newest `docs/*-ASVS-L1-audit-*.md`. Extract every `FAIL` and `NEEDS_REVIEW` item with a runtime angle—these become top-priority checks.
2. **Map security-relevant code paths** (scoped to changed files in incremental mode, or full repo on first/`--full` run):
   - HTTP routes/controllers/handlers (method, path, auth/role middleware, path/query/body params).
   - Object lookups by ID (database queries fetching by `id`, `slug`, `userId`, `tenantId`) — tenant-isolation & object-level authz checks.
   - Request-body binding sites (request body passed to ORM `.create()`/`.update()`/`Object.assign`/model binding) — schema allowlist checks.
   - Input boundaries: raw SQL/query builders, HTML/template rendering, outbound HTTP clients, file path joins.
   - State transitions: checkout, redeem, invite, role change, password reset, balance/quota mutations — idempotency & concurrency checks.
   - Auth/session code: login, logout, refresh, JWT verification, password reset, cookie/CORS config.
3. **Run the passive baseline check once:**
   ```
   python3 "<skill dir>/scripts/http_probe.py" baseline --base-url "<url>"
   ```
4. **Build and present a ranked Verification Plan (max 15 checks)** covering the 6 control areas in [references/verification-playbooks.md](./references/verification-playbooks.md).
   - List each check with: ID (`C1`, `C2`, ...), control area, target endpoint + source `file:line`, whether it is **state-changing**, and what runtime behavior proves the control passed or failed.
   - **Pause for user confirmation** before executing active/state-changing checks (the user may add, remove, or approve the list).

---

## Phase 2: Generate & Run Verification Script

Instead of sending interactive requests turn-by-turn, generate **one self-contained local QA script** `<working-dir>/verify_controls.py` and run it once. This keeps runs fast, handles token refresh cleanly in code, and produces a single redacted summary.

1. **Write `<working-dir>/verify_controls.py`** importing the bundled helpers so the local-host allowlist, no-redirect guard, and secret redaction apply automatically:

   ```python
   import json, sys
   sys.path.insert(0, "<skill dir>/scripts")
   import http_probe, burst_probe
   ```

   Available helper functions (no need to open the scripts to look up signatures):
   - `http_probe.send_request(base_url, method, path, headers=None, body=None, timeout=10.0)`
   - `http_probe.send_json(base_url, method, path, payload=None, headers=None, timeout=10.0)` — JSON-encodes `payload`, sets `Content-Type: application/json`, and attaches parsed `resp["json"]`
   - `http_probe.run_replay(base_url, spec, timeout=10.0)` — `spec` is `{"identities": {"unauth": {}, "user_a": {...}, ...}, "requests": [{"name": "...", "method": "GET", "path": "/...", "expected_allowed": ["user_b"]}]}`
   - `burst_probe.run_burst(base_url, method, path, count=10, headers=None, body=None, timeout=10.0)`

   Structure `<working-dir>/verify_controls.py` so it:
   - Authenticates the local dev test accounts at runtime (never hardcodes real prod secrets; reads test creds from env or local dev fixtures).
   - Runs one clearly named function per approved check (`check_c1_...`, `check_c2_...`) following [references/verification-playbooks.md](./references/verification-playbooks.md).
   - Writes `<working-dir>/results.json` containing a list of check outcomes: `id`, `status` (`PASS`, `FAIL`, or `DEV_ARTIFACT`), `evidence` (sanitized status/body diff), and `reproducer_curl` (using `<TOKEN>` placeholders).
   - Prints only a compact one-line-per-check summary to stdout (never raw tokens or cookies).

2. **Run the script once:**
   ```
   python3 "<working-dir>/verify_controls.py"
   ```
   If a check fails due to a script bug (e.g., wrong route path, missing header, or expired short-lived token), fix `<working-dir>/verify_controls.py` and re-run it rather than switching to ad-hoc `curl` commands.

3. **Review `<working-dir>/results.json`** against [references/dev-artifacts.md](./references/dev-artifacts.md) and classify each check as:
   - **Confirmed Finding:** severity (`Critical`/`High`/`Medium`/`Low`), control area, endpoint, source `file:line`, sanitized runtime evidence, reproducible `curl` (with `<TOKEN>` placeholders), impact, fix, and a concrete regression test idea.
   - **Dev-Mode Artifact:** observed only because of local dev config; document in the Dev-Mode Artifacts table with what to verify in prod.
   - **Verified — Defense Held:** one-line summary of what was tested and why the control held.

---

## Phase 3: Report, State Update & Cleanup

1. **Write `<working-dir>/report-data.json`** containing the run metadata, confirmed findings, dev-mode artifacts, and passed checks (`defense_held`).
2. **Assemble and validate the report:**
   ```
   python3 "<skill dir>/scripts/report.py" --input "<working-dir>/report-data.json" --output "<working-dir>/report.md"
   ```
   `report.py` validates structure, computes severity totals, and **aborts if any unredacted token, cookie, JWT, or secret pattern appears**. Fix any flagged leak and rerun.
3. **Publish the report** to `<repo>/docs/<project-name>-security-verify-<YYYY-MM-DD>.md` (creating `docs/` if needed; append `-2`, `-3` if a report for today already exists—never overwrite).
4. **Save incremental state** (local/gitignored only):
   ```
   python3 "<skill dir>/scripts/state.py" save "<repo>" --input "<working-dir>/state-update.json"
   ```
5. **Delete `<working-dir>`** (which held auth headers/tokens, `verify_controls.py`, and intermediate JSON files).
6. **Summarize to the user** using explicit non-zero severity counts first—for example:
   `1 High finding (0 Critical, 0 Medium, 0 Low)` (or `0 confirmed findings` if none), plus: report path, run mode (`full` or `incremental`), total checks run, dev-mode artifacts filtered, and top finding titles.
