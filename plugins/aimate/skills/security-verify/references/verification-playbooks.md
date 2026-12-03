# Security Verification Playbooks (White-Box Local Dev)

Each playbook starts from **code evidence** (`file:line`), is implemented as a check function inside the generated `<working-dir>/verify_controls.py` QA script against `localhost`, and requires **observable runtime evidence** before reporting a control failure.

---

## 1. Authorization & Tenant Isolation (IDOR / BOLA / BFLA)

**Where to look in code:**
- Routes taking resource identifiers (`:id`, `:userId`, `:orgId`, query `?id=`, body `resourceId`).
- Handlers that call `findById(req.params.id)` without scoping by `req.user.id` or `req.user.tenantId`.
- Admin/staff routes relying on client-side hiding or missing role middleware.

**Live verification (`http_probe.py replay`):**
1. Create or pick a disposable test record owned by `user_b`.
2. Replay `GET`, `PUT`/`PATCH`, and `DELETE` against that record as:
   - `unauth` (no credentials)
   - `user_a` (different user / different tenant)
   - `user_b` (legitimate owner — control)
3. Replay admin endpoints as `user_a` and `unauth`.

**Control failure criteria:**
- `unauth` or `user_a` receives `2xx` with `user_b`'s data, or a subsequent `GET` as `user_b` confirms `user_a`'s update/deletion persisted.

---

## 2. Session & Token Lifecycle

**Where to look in code:**
- Login, logout, token refresh, password change/reset handlers.
- Token verification (`jwt.decode` vs `jwt.verify`, missing `algorithms` allowlist, missing signature check).
- Session store / cookie invalidation on logout.

**Live verification (`http_probe.py request`):**
1. Authenticate as `user_a` and confirm a protected endpoint returns `200`.
2. Call the logout endpoint; immediately replay the previous token/cookie against the protected endpoint and verify it is rejected (`401`/`403`).
3. If JWTs are used: send a token with an invalid/altered signature and confirm the verifier rejects it with `401`.
4. Check password-reset or one-time link endpoints to confirm tokens cannot be reused after consumption.

**Control failure criteria:**
- Protected endpoint still returns `200` after logout (when stateful sessions or revocation are expected) or accepts an invalid/unverified token.

---

## 3. Input Validation, Encoding & Boundary Checks

**Where to look in code:**
- Raw SQL or string-concatenated query fragments (`ORDER BY`, `LIMIT`, `.raw()`).
- Unescaped HTML/template outputs (`dangerouslySetInnerHTML`, `|safe`, `{!! !!}`, dynamic template rendering).
- Outbound HTTP clients taking user-supplied URLs (webhooks, link previews, import fetchers).
- File-serving handlers joining user input to a base directory without canonical prefix validation.

**Live verification (`http_probe.py request`):**
- **Query parameterization:** Send a benign input containing a single quote or unexpected sort identifier to a code-identified raw query parameter. Confirm the app handles it safely (parameterized result or `400` validation error) rather than returning a raw DB syntax error or altered query behavior.
- **Output encoding:** Send a harmless unique marker string (`verify-marker-<rand><b>ok</b>` or `{{7*7}}`) to an input rendered in HTML/templates. Confirm it is HTML-escaped / treated as literal text rather than rendered unescaped or evaluated to `49`.
- **Outbound URL allowlist:** Submit an internal loopback URL (e.g., `http://127.0.0.1:<app-port>/health`) to a user-supplied URL parameter and confirm the validator rejects internal addresses.
- **File path confinement:** Submit a relative parent-segment path (`../nonexistent-check`) to a file-serving parameter and confirm the handler rejects traversal outside the configured root directory.

**Control failure criteria:**
- Raw database syntax error / altered query semantics, unescaped HTML or evaluated template marker in response, confirmed server-side fetch to an internal address, or file access outside the allowed root.

---

## 4. Schema Allowlisting (Mass Assignment)

**Where to look in code:**
- Endpoints passing `req.body` / `request.json` directly into ORM create/update calls without an explicit allowlist/DTO.
- Privileged or immutable model fields (`role`, `isAdmin`, `ownerId`, `tenantId`, `verified`, `price`).

**Live verification (`http_probe.py request`):**
1. Send a normal `POST`/`PUT`/`PATCH` as `user_a` with extra restricted fields appended (`"role": "admin"`, `"isAdmin": true`, `"ownerId": "<user_b_id>"`, `"verified": true`).
2. Fetch the resource back (`GET`) or check `user_a`'s profile/permissions.

**Control failure criteria:**
- One or more restricted/immutable fields persisted on the resource or changed `user_a`'s permissions.

---

## 5. Concurrency & State-Transition Invariants

**Where to look in code:**
- Check-then-act patterns without DB transactions/locks (`if balance >= amount: deduct`, `if !coupon.used: apply`, `if count < limit: create`).
- Multi-step workflows (onboarding, checkout, approval) where step N relies on client input instead of re-checking step N-1 on the server.

**Live verification (`burst_probe.py` & `http_probe.py request`):**
1. For check-then-act endpoints: send 8–10 synchronized requests with `burst_probe.py` using the same single-use code/quota.
2. For multi-step flows: call the final step directly without completing prerequisite steps, or submit boundary values (negative/zero quantities).

**Control failure criteria:**
- More than one concurrent request succeeds (`2xx`) when only one should, or final state violates the business invariant.

---

## 6. App-Emitted Headers, CORS & Cookies

**Where to look in code:**
- CORS middleware config (`origin: true` / reflecting `Origin` header alongside `credentials: true`).
- Cookie creation calls (`httpOnly`, `sameSite`, `secure`).
- Security header middleware (`helmet`, framework defaults, custom headers).

**Live verification (`http_probe.py baseline`):**
- Inspect `baseline` JSON output for `Access-Control-Allow-Origin` reflection with `Access-Control-Allow-Credentials: true`, missing `HttpOnly` on session cookies, and missing `X-Content-Type-Options`/`frame-ancestors`.
- Cross-check every observation against [dev-artifacts.md](./dev-artifacts.md) before reporting it as a finding.
