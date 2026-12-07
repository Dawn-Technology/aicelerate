# Dev-Environment Artifacts vs. Prod-Transferable Findings

Because `security-verify` runs against a local development server, some runtime behaviors are artifacts of dev mode rather than real production vulnerabilities. Misclassifying them creates noise; ignoring real code bugs creates blind spots.

## Classify as **Dev-Mode Artifact** (do NOT count as a confirmed finding)

Log these in the report's **Dev-Mode Artifacts** table with a note on what to verify in prod config:

| Observation in Local Dev | When It Is a Dev Artifact | When It IS a Real Finding |
|---|---|---|
| Session cookie missing `Secure` flag | App runs over `http://localhost` and code conditionally sets `secure: isProd` / `NODE_ENV === 'production'`. | Code hardcodes `secure: false` unconditionally in all environments. |
| Permissive CSP (`unsafe-eval`, `ws://localhost`) | Driven by Vite/Webpack/Next.js dev server HMR or conditional dev middleware. | Production CSP config in code hardcodes `unsafe-inline`/`unsafe-eval` or omits CSP entirely. |
| Verbose stack traces / debug error pages | Enabled only when `APP_DEBUG=true` / `NODE_ENV=development` / `DEBUG=True`. | Error handler unconditionally serializes `err.stack` or raw DB errors in production code paths. |
| Missing HSTS (`Strict-Transport-Security`) | Plain HTTP on `localhost` (HSTS is ignored over HTTP and often added by ingress/TLS terminator). | App explicitly disables HSTS in prod config when it terminates TLS itself. |
| Rate limiting not triggered | Code explicitly bypasses rate limiter in dev/test (`if (isDev) next()`) or relies on edge/API gateway. | No rate-limiting middleware or config exists anywhere in the app or deployment config for auth/sensitive endpoints (note as `Medium`/`Low` or cross-reference `asvs-audit`). |
| Mock / seeded dev accounts or dev-login backdoor | Guarded strictly by `NODE_ENV === 'development'` (or dev-only seed script not shipped in prod). | Dev-login route or bypass is registered unconditionally or gated only on an easily spoofed header. |
| Permissive CORS (`*` or `localhost:*`) | Guarded by a dev-only branch in config. | App unconditionally reflects arbitrary `Origin` with `Access-Control-Allow-Credentials: true` (High/Critical finding). |

## Always Prod-Transferable (Count as Confirmed Findings)

These are code-level runtime flaws that exist identically in production unless an external WAF masks them:

- Broken object-level or function-level authorization (IDOR / BOLA / BFLA)
- Authentication bypass, unsigned/tampered JWT acceptance, broken session invalidation
- SQL injection, XSS (reflected/stored), SSTI, command injection, SSRF, path traversal
- Mass assignment / privilege escalation via extra request fields
- Business-logic bypasses and race conditions (missing DB transactions/locks)
- Unconditional CORS credential reflection or missing `HttpOnly` on session cookies
