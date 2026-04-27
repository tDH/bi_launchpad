# Security & IT

**Purpose:** the one-page summary to send IT review. Designed so a competent reviewer says "fine" without back-and-forth.
**Status:** shipped (iter 1).
**Last reviewed:** 2026-04-27.

## Hosting topology

- **Frontend (`/web`)** — `vite build` output: static `.html`, `.js`, `.css`. Hosted on IIS or SharePoint. **No runtime on the frontend host.** Vite is a build tool; it does not run in production.
- **Backend (`/api`)** — FastAPI on internal Linux VM, Azure App Service, or container. **Only this tier holds secrets and talks to Fabric.**
- **Data** — Fabric SQL/Lakehouse, accessed only by the backend.

## Auth — Backend for Frontend (BFF)

- User → SPA → redirected to Entra ID for SSO.
- Entra returns auth code → backend exchanges for tokens.
- Backend stores tokens in encrypted server-side session storage (Redis or signed envelope holding only a session ID).
- Browser receives only an **`HttpOnly; Secure; SameSite=Lax` session cookie**. JavaScript cannot read it; XSS cannot exfiltrate Fabric tokens.
- Backend uses **on-behalf-of** to call Fabric *as the user* — Fabric workspace permissions are preserved automatically.

## Browser-side hardening

- **Strict Content-Security-Policy** — `default-src 'self'; frame-src https://app.powerbi.com https://*.sharepoint.com; ...`. Only the embed origins we actually use.
- **HSTS** on the backend.
- **CSRF token** on every state-changing endpoint (logging POSTs).
- **Source maps disabled** in the prod Vite build (`build.sourcemap: false`).

## Supply-chain controls

- Commit `package-lock.json` and `requirements.txt` (or `uv.lock`).
- CI builds with `npm ci` and `pip install --require-hashes` — deterministic, no version drift.
- Dependabot / `npm audit` / `pip-audit` runs in CI on every PR.
- Optional: route `npm install` through Azure Artifacts (or your org's existing internal proxy) so all packages are vetted/cached.

## Build and deploy

- All builds on a controlled **CI runner** (GitHub Actions / Azure DevOps), never on dev laptops.
- Frontend artifact = `dist/` folder published to the static host.
- Backend artifact = Docker image or Python wheel published to App Service.

## Logging endpoint protections

- `/api/log/home-view` and `/api/launch/{report_id}` require authenticated session.
- Per-user rate limit (e.g. 60 req/min) to defend against accidental script floods.
- `/api/launch/{report_id}` re-validates the user's access to the target report's workspace before redirecting.

## Secrets management

- Fabric credentials, Entra client secret, SQL connection string → **Azure Key Vault** (or the org's existing secret store), referenced by the backend at startup.
- **Never** in source control. **Never** in the SPA bundle.

## What this gives IT

A clean three-tier separation:

- The frontend is *as risky as any static intranet page* — no secrets, no runtime.
- The only piece that can do anything sensitive is the backend, which lives behind your existing perimeter.
- The only "modern stack" concern (npm supply chain) has standard, well-understood mitigations they can verify in CI.

## Implementation pointers

- Session middleware + cookie flags: [`api/src/abi_launchpad/main.py`](../../api/src/abi_launchpad/main.py)
- CSP/HSTS/nosniff middleware: [`api/src/abi_launchpad/middleware/security_headers.py`](../../api/src/abi_launchpad/middleware/security_headers.py)
- Rate limiter: [`api/src/abi_launchpad/limits.py`](../../api/src/abi_launchpad/limits.py)
- ADR for security knobs: [`decisions/2026-04-27-rate-limit-and-csp.md`](decisions/2026-04-27-rate-limit-and-csp.md)

## Related pages

- [`architecture.md`](architecture.md) — request flow + endpoints
- [`logging-and-rollup.md`](logging-and-rollup.md) — endpoint surface
- [`decisions/2026-04-26-stack-choice.md`](decisions/2026-04-26-stack-choice.md) — why this stack passes IT muster
