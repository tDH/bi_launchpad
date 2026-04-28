# Architecture

**Purpose:** describes the runtime topology and how requests flow through the system.
**Status:** shipped (iter 1, extended iter 2 session).
**Last reviewed:** 2026-04-28.

## Three deployable units

1. **`web/`** — React + Vite SPA. `npm run build` produces a static `dist/` folder (HTML, JS, CSS) deployed to IIS or SharePoint. No runtime on the frontend host.
2. **`api/`** — FastAPI backend, running on an internal Linux VM, Azure App Service, or container. Holds all secrets. Talks to Entra, Fabric REST, and the Fabric SQL/Lakehouse logging tables.
3. **`fabric/`** — nightly notebooks/pipelines that pull workspace + report metadata from the Fabric REST API into the `catalog_sync` table.

## Request flow (high level)

```
Browser ──cookie──▶ FastAPI ──OBO──▶ Fabric REST
                       │
                       └──T-SQL──▶ Fabric SQL / Lakehouse
                                     - catalog_sync (nightly)
                                     - domain_metadata
                                     - report_metadata
                                     - lineage_sources / report_lineage
                                     - report_videos
                                     - log_events_daily
                                     - log_events_archive
```

## Auth flow (BFF — Backend for Frontend)

1. User opens the SPA → backend redirects to Entra ID for SSO.
2. Entra returns an auth code → backend exchanges it for tokens.
3. Backend stores tokens in encrypted server-side session storage (Redis or signed envelope holding only a session ID).
4. Browser receives only an `HttpOnly; Secure; SameSite=Lax` session cookie. JavaScript can't read it.
5. SPA → API calls send the cookie automatically.
6. Backend uses **on-behalf-of** to call Fabric *as the user*, preserving Fabric's existing workspace-level permissions.

Tokens never reach JavaScript; an XSS bug cannot exfiltrate Fabric access.

## Backend endpoints (initial cut)

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/me` | Current user identity (cached client-side) |
| `GET` | `/api/catalog` | Full approved-and-published report catalog (joined with metadata) |
| `GET` | `/api/domain/{workspace_id}` | One domain's banner, summary, reports, lineage, videos |
| `GET` | `/api/me/top10` | This user's top 10 reports by launch count, last 14 days |
| `GET` | `/api/mdp/status` | Latest row from `mdp_status_log` (platform health) |
| `POST` | `/api/log/home-view` | Records a `home_view` event |
| `GET` | `/api/launch/{report_id}` | Records `launch_click`, returns 302 to the Power BI report URL (server-side write before redirect — un-bypassable) |

## Scheduled jobs

- **Nightly Fabric sync** (`fabric/`): refreshes `catalog_sync` from the Fabric REST API. Runs in Fabric, not in the FastAPI process.
- **Sunday 23:30 rollup** (`api/`): aggregates `log_events_daily` into `log_events_archive`, then hard-deletes the rolled rows. Implemented with APScheduler in-process or an external cron triggering an admin endpoint.

## Why this shape

- Static SPA = trivial to host on existing intranet infrastructure ("no runtime on the frontend host" is the IT-friendly framing).
- Small FastAPI backend = the *only* tier with secrets. Reduces blast radius.
- Fabric for storage = the team already has access patterns and entitlements there; no net-new database to manage.

## Implementation pointers

- App factory: [`api/src/abi_launchpad/main.py`](../../api/src/abi_launchpad/main.py)
- Auth helpers: [`api/src/abi_launchpad/auth/`](../../api/src/abi_launchpad/auth/)
- Routers: [`api/src/abi_launchpad/routers/`](../../api/src/abi_launchpad/routers/)
- Frontend entry: [`web/src/main.tsx`](../../web/src/main.tsx), [`web/src/App.tsx`](../../web/src/App.tsx)
- Rollup job: [`api/src/abi_launchpad/jobs/rollup.py`](../../api/src/abi_launchpad/jobs/rollup.py)
- Fabric sync: [`fabric/sync_catalog.py`](../../fabric/sync_catalog.py)

## Related pages

- [`security-and-it.md`](security-and-it.md) — what to send to IT review
- [`data-model.md`](data-model.md) — tables and ownership
- [`logging-and-rollup.md`](logging-and-rollup.md) — log endpoints + rollup job
- [`decisions/2026-04-26-stack-choice.md`](decisions/2026-04-26-stack-choice.md) — why React+Vite+FastAPI
