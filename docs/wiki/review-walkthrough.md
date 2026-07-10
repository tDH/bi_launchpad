# ABI Launchpad — Architecture Review Walkthrough

**Audience:** someone doing a one-time architecture/code review, not yet familiar with the repo.
**Reading time:** ~15 min, plus optional hands-on tour (see §10).

---

## 1. What this is

ABI Launchpad is an internal intranet hub for Aggreko's BI team. Users land on a home page, search a catalog of Power BI reports, and click through to a *domain page* (one per Fabric workspace) showing refresh status, data lineage, training videos, and a launch button into the published Power BI App. Users never touch Power BI's own UI or auth — Launchpad handles Entra ID SSO and deep-links them straight to the right report.

**Stage:** early-build / proof-of-concept. ~2,400 lines of source across both apps, single-contributor commit history, three merged PRs. Treat this as a young codebase, not a mature one — the review question is less "is this battle-tested" and more "is the foundation sound enough to build on."

---

## 2. Tech stack

| Layer | Technology | Notes |
|---|---|---|
| Frontend | React 18 + Vite + TypeScript + Tailwind v3 | Builds to static `dist/` — no Node runtime in prod |
| Backend | FastAPI + SQLAlchemy 2 (async) + Alembic | BFF (backend-for-frontend) — see §3 |
| Auth | Entra ID SSO, on-behalf-of (OBO) flow | HttpOnly cookie session; no tokens ever reach the browser |
| DB (prod) | Microsoft Fabric SQL / Lakehouse | |
| DB (dev) | SQLite (`api/dev.db`) via `aiosqlite` | |
| Data sync | Python notebook in Fabric, nightly | Writes `catalog_sync`; treated as read-only by the API |
| Scheduling | APScheduler (`AsyncIOScheduler`), in-process | One cron job: weekly usage rollup |
| Rate limiting | `slowapi` | One limited endpoint today |

The stack choice itself is written up as an ADR — worth reading directly: [`decisions/2026-04-26-stack-choice.md`](decisions/2026-04-26-stack-choice.md). Key driver: IT's hosting environment wants a static frontend + small backend and is wary of anything novel (Power Apps/SPFx were ruled out before the brainstorm even started).

---

## 3. Architecture at a glance

```
Browser (React SPA, static dist/)
   │  HttpOnly session cookie only — no tokens in JS
   ▼
FastAPI BFF  ──Entra ID SSO + OBO──▶  Microsoft Graph / Fabric REST API
   │
   ▼
SQLAlchemy async ──▶  Fabric SQL / Lakehouse (prod)  |  SQLite (dev)
   ▲
   │  nightly write
Fabric notebook (catalog_sync job)
```

The defining pattern is **BFF (backend-for-frontend)**: the SPA never sees an access token. It authenticates via cookie; the FastAPI layer holds the Entra session and performs on-behalf-of (OBO) token exchanges server-side when it needs to call Fabric/Graph on the user's behalf (see `api/src/abi_launchpad/routers/fabric_probe.py` for a concrete example of that chain being exercised).

Full detail: [`architecture.md`](architecture.md).

---

## 4. Backend tour

```
api/src/abi_launchpad/
├── main.py                 App factory: middleware, routers, scheduler
├── settings.py              Pydantic-settings, env-driven, @lru_cache singleton
├── db.py                    SQLAlchemy Base + engine/session setup
├── models.py                ORM models (9 tables, see §5)
├── dependencies.py          FastAPI DI (session factory, etc.)
├── limits.py                slowapi rate limiter + key function
├── auth/
│   ├── entra.py             Entra SSO + OBO token exchange
│   └── session.py           current_user dependency, dev auto-login bypass
├── middleware/
│   └── security_headers.py  CSP, HSTS, X-Content-Type-Options, Referrer-Policy
├── jobs/
│   └── rollup.py            Weekly log_events_daily → log_events_archive rollup
├── repositories/            DB query functions — one per domain area
│   ├── catalog.py / documents.py / domain.py / logs.py
└── routers/                 One thin route file per group (9 routers)
    ├── auth.py / catalog.py / documents.py / domain.py
    ├── fabric_probe.py      Admin-only OBO chain verification (see below)
    ├── launch.py / log.py / mdp.py / me.py
```

**Conventions that hold up well on inspection:**
- Routers are genuinely thin — they validate input, call a repository function, return a Pydantic model. Business logic lives in `repositories/`.
- Migrations are sequential and additive (`0001`…`0007`); nothing has been hand-edited after the fact.
- `get_settings()` is an `@lru_cache` singleton read from `.env` via pydantic-settings — one source of truth for config, easy to grep.

**Two things worth clocking during review:**
- `routers/fabric_probe.py` (`GET /api/fabric/whoami`) exists purely to verify the OBO→Fabric auth chain works against the live tenant. It's gated behind `ENABLE_FABRIC_PROBE` and returns a 404 (not 403) when disabled, specifically so it doesn't advertise its own existence to unauthenticated scanning. Not consumed by the SPA — an ops/verification tool, not product surface.
- `settings.py` already declares `sharepoint_site_id`, `graph_client_id`, etc. for a Graph/SharePoint sync, explicitly commented `# deferred to v2 — unused in v1`. Confirms the current SharePoint document data is seeded/synced some other way (see [`document-catalog.md`](document-catalog.md)) rather than pulled live — worth confirming that's still the intended v1 boundary.

---

## 5. Data model (9 tables)

| Table | Purpose |
|---|---|
| `catalog_sync` | Nightly snapshot from Fabric — report/workspace names, URLs, refresh status. **Read-only from the API.** |
| `domain_metadata` | Per-workspace curation: approved flag, summary, banner image, docs URL, `app_id` for deep-links |
| `report_metadata` | Per-report curation: summary, doc URL, `certification_status`, SharePoint folder |
| `lineage_source` / `report_lineage` | Lineage chip taxonomy + report→source join |
| `report_video` | Embedded training video URLs per report |
| `report_document` | SharePoint documents per report (Document Catalog page) |
| `log_event_daily` | Raw event log — `home_view` / `launch_click` |
| `mdp_status_log` | Latest MDP refresh session status (powers the hero panel) |
| `log_event_archive` | Weekly rollup target (see job below) |

The split between `catalog_sync` (system-of-record data, synced nightly, read-only) and the `*_metadata` curation tables (owned by the app, editable) is the core modeling decision — everything else hangs off that boundary. Full detail: [`data-model.md`](data-model.md).

---

## 6. Key flows worth tracing end-to-end

1. **Nightly sync:** Fabric notebook (`fabric/`) writes `catalog_sync` rows. The API never writes to this table.
2. **Home view → weekly rollup:** SPA calls `POST /api/log/home-view` (rate-limited, 60/min/user) on page load → `log_event_daily`. Sunday night, APScheduler fires `roll_up_week()` → aggregates the prior week into `log_event_archive`. This is also what powers "Your Top 10" (`GET /api/me/top10`, last 14 days of `launch_click` events).
3. **Report launch:** `GET /api/launch/{report_id}` logs a `launch_click` event, then 302-redirects to the report's Power BI URL. No client-side redirect logic — the API owns both the log write and the redirect atomically.

---

## 7. Frontend tour

```
web/src/
├── App.tsx           Route table, gated on useCurrentUser()
├── features.ts        Feature flags: { blog: false, mdpLineage: false }
├── auth/useCurrentUser.ts
├── api/client.ts      apiFetch wrapper
├── pages/              HomePage, DomainPage, DocumentCatalogPage, StubPage
└── components/         MarqueeBanner, CertBadge, DocumentRow, DocumentIcon, TopNav
```

- Routing is a flat `<Routes>` table in `App.tsx`; `/blog` and `/about` are conditionally rendered based on `FEATURES` flags (both currently off, resolving to `StubPage`).
- React Query is the only data-fetching mechanism — no global state store. Each page independently fetches what it needs.
- `CertBadge` is a good example of the shared-component pattern used across the app: a single component takes a `variant="dark"|"light"` prop rather than forking into two components, so the same badge renders correctly on both the dark home page and the light domain page.

**One discrepancy worth flagging:** [`web/src/components/TopNav.tsx`](../../web/src/components/TopNav.tsx) exists and renders a full nav bar (including a `/game` link that has no matching route anywhere), but it is **not imported by `App.tsx`** — it's dead code. This matches the project's own documentation (`CLAUDE.md` states "No TopNav — the app has no top navigation bar"), so current behavior is correct, but the unused file itself is a candidate for deletion during review rather than being left to confuse the next reader.

---

## 8. Security posture

Also written up as an ADR, and worth reading verbatim rather than summarized: [`decisions/2026-04-27-rate-limit-and-csp.md`](decisions/2026-04-27-rate-limit-and-csp.md). Highlights:

- **CSP:** `default-src 'self'`, with `frame-src` scoped to exactly `app.powerbi.com` and `*.sharepoint.com`. `script-src 'self'` only — no `unsafe-eval`, no third-party script origins. `unsafe-inline` is allowed on `style-src` only (Tailwind inline styles).
- **HSTS:** 1 year, `includeSubDomains`.
- **Session cookie:** `HttpOnly`, `SameSite=Lax`, 8-hour max age, `Secure` forced true in prod via env override (correctly `false` in dev over plain HTTP).
- **Rate limiting:** only `POST /api/log/home-view` is limited (60/min/user, keyed on session email, falls back to IP). Every other endpoint is unlimited — reasonable for a read-mostly internal tool, but worth a conscious check that nothing else does unbounded DB writes per request.

The ADR explicitly documents what breaks these settings later (e.g., adding a new video embed host requires extending `frame-src`), which is a good sign for maintainability.

---

## 9. Test coverage

- **Backend** (`api/tests/`, pytest + in-memory SQLite): 16 test files, one per router/concern roughly — auth, session, catalog, documents, domain, launch, log, mdp, me, top10, rollup, security headers, settings, db, OBO. Dev-auth bypass is explicitly suppressed in `conftest.py` for every test run.
- **Frontend** (`web/src/**/__tests__`): 4 test files — `useCurrentUser`, `DocumentCatalogPage`, `DomainPage`, `HomePage`, plus a `relativeDate` utility test. Thinner than the backend suite; `App.tsx` routing, `CertBadge`, `MarqueeBanner`, and the API client itself have no dedicated tests today.

---

## 10. Suggested 30-minute hands-on path

If reviewing beyond just reading, this order tends to build understanding fastest:

1. `api/src/abi_launchpad/main.py` — see everything wired together in one place.
2. `api/src/abi_launchpad/models.py` — internalize the `catalog_sync` (synced, read-only) vs. `*_metadata` (owned, editable) split; everything else follows from it.
3. One full router→repository pair, e.g. `routers/domain.py` + `repositories/domain.py` — see the "thin router" convention in practice.
4. `web/src/pages/DomainPage.tsx` alongside the router from step 3 — trace one payload from DB to pixel.
5. Run it locally ([`running-locally.md`](running-locally.md)) with the dev auth bypass and click through Home → Domain → Document Catalog once.

---

## 11. Where to go deeper

| Topic | Wiki page |
|---|---|
| Auth flow + deploy topology | [`architecture.md`](architecture.md) |
| Full data model | [`data-model.md`](data-model.md) |
| Home / Domain / Document Catalog pages | [`home-page.md`](home-page.md), [`domain-page.md`](domain-page.md), [`document-catalog.md`](document-catalog.md) |
| Logging events + weekly rollup | [`logging-and-rollup.md`](logging-and-rollup.md) |
| IT review / security controls | [`security-and-it.md`](security-and-it.md) |
| All ADRs | [`decisions/`](decisions/) |
