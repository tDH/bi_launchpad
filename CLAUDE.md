# ABI Launchpad — CLAUDE.md

Context for AI assistants working in this repo. For deep detail on any feature, read the relevant wiki page under `docs/wiki/`.

---

## What is this project?

ABI Launchpad is an internal intranet hub for the Aggreko BI team. Users land here, search a catalog of Power BI reports, and click through to a *domain page* — which shows refresh status, data lineage, training videos, and a launch button into the published Power BI App.

The user never logs into Power BI directly. Launchpad handles auth via Entra ID SSO and deep-links the user straight to the right report.

---

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 18 + Vite + TypeScript + Tailwind CSS v3 |
| Backend | FastAPI + SQLAlchemy 2 (async) + Alembic |
| Auth | Entra ID SSO — BFF pattern (HttpOnly cookie, no tokens in JS) |
| Database | Microsoft Fabric SQL / Lakehouse (both dev and prod) |
| Data sync | Python notebook in Fabric (nightly, writes `catalog_sync`) |
| Styling | Dark mode, Tailwind slate palette, orange brand accent (`orange-500/600`) |

---

## Repo structure

```
bi_launchpad/
├── api/                     FastAPI backend (BFF)
│   ├── src/abi_launchpad/
│   │   ├── auth/            Entra SSO + session helpers
│   │   ├── routers/         One file per route group
│   │   ├── repositories/    DB query functions (keep routers thin)
│   │   ├── models.py        SQLAlchemy ORM models
│   │   ├── settings.py      Pydantic-settings from .env
│   │   └── main.py          App factory, router registration
│   ├── migrations/          Alembic migrations (numbered 0001→)
│   └── tests/
├── web/                     React + Vite SPA
│   ├── src/
│   │   ├── pages/           One file per route
│   │   ├── components/      Shared UI components
│   │   ├── api/             apiFetch helper
│   │   └── auth/            useCurrentUser hook
│   └── tailwind.config.js
├── fabric/                  Nightly catalog sync notebook
└── docs/
    ├── wiki/                Living spec — read this before coding
    └── superpowers/         Design specs + implementation plans
```

---

## Running locally

### First-time setup

```bash
# Backend
cd api
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
# Ensure root .env has FABRIC_SQL_CONN set, then:
alembic upgrade head            # applies all migrations to Fabric SQL

# Frontend
cd web
npm install
```

### Start both servers

```bash
# Terminal 1 — API on :8000
cd api && source .venv/bin/activate
uvicorn abi_launchpad.main:app --reload

# Terminal 2 — Frontend on :5173
cd web && npm run dev
```

Frontend: `http://localhost:5173`  
API docs: `http://localhost:8000/docs`

### Dev auth bypass

No Entra SSO needed locally. Set in the root `.env`:

```
DEV_AUTO_LOGIN_EMAIL=dev@abilaunchpad.local
DEV_AUTO_LOGIN_NAME=Dev User
```

When `DEV_AUTO_LOGIN_EMAIL` is non-empty the `current_user` dependency short-circuits SSO and returns a synthetic user. **Never set this in production.** The bypass is suppressed in tests via `monkeypatch.setenv("DEV_AUTO_LOGIN_EMAIL", "")`.

Full detail: `docs/wiki/running-locally.md`

---

## Tests

```bash
# Backend (from api/)
pytest                       # all tests
pytest tests/test_mdp.py -v  # single file

# Frontend (from web/)
npm test -- --run            # one-shot
npm test                     # watch mode
```

Backend tests use an in-memory SQLite DB spun up per session (fast, no credentials needed). The running app always connects to Fabric SQL via `FABRIC_SQL_CONN`. Dev auth bypass is always suppressed in the test `conftest.py`.

---

## Key conventions

### Backend

- **Routers are thin.** Business logic and queries live in `repositories/`. A router validates input, calls a repository, and returns a Pydantic response model.
- **One migration per schema change.** Numbered sequentially (`0001`, `0002`, …). Never edit a committed migration — add a new one.
- **UUID storage in SQLite.** SQLAlchemy stores UUIDs without dashes. Raw SQL must match. Always use ORM for inserts so SQLAlchemy handles serialisation.
- **Settings.** All env vars declared in `settings.py` via pydantic-settings. Access via `get_settings()` (cached with `@lru_cache`). Call `get_settings.cache_clear()` in tests after monkeypatching.

### Frontend

- **React Query** for all data fetching. Use `useQuery` with a stable `queryKey` array.
- **No global state.** Component-local state only. Top-10 and catalog data fetched independently.
- **Dark palette.** Background `slate-900`, cards `slate-800`, borders `slate-700`. Orange accents: `orange-600` hero, `orange-900/30` + `orange-300` for dark-mode pills and badges.
- **Component variants.** Shared components (e.g. `CertBadge`) accept a `variant="dark" | "light"` prop to support both the dark home page and the light domain page.
- **No TopNav.** The app has no top navigation bar. Branding lives in the hero section on the home page. Each page is self-contained.
- **Tailwind custom utilities.** `animate-marquee` keyframe is defined in `tailwind.config.js` — do not add `<style>` tags for animations.

---

## Pages

### Home page (`/`)

Layout top-to-bottom:
1. **Marquee banner** — scrolling announcement ticker with dismiss toggle (localStorage).
2. **Hero section** — orange gradient band; Aggreko wordmark + subtitle on the left, MDP Status panel on the right, search bar across the bottom.
3. **Two-column grid** — 260 px left sidebar + fluid main column.
   - *Sidebar:* welcome video placeholder + section cards (Blog, MDP Lineage, Document Catalog, Repair).
   - *Main:* "Your Top 10" pill row + full report catalog list.

Component: `web/src/pages/HomePage.tsx`  
Detail: `docs/wiki/home-page.md`

### Domain page (`/domain/:workspaceId`)

One page per Fabric workspace. Shows the workspace banner, a Launch App button, and a vertical stack of per-report rows. Each row shows: report name (launch link), certification badge, **document icon** (→ `/docs?report=<id>`), lineage chips, refresh status, summary, and inline training videos.

Component: `web/src/pages/DomainPage.tsx`  
Detail: `docs/wiki/domain-page.md`

### Document Catalog (`/docs`)

Search-first list of SharePoint documents tied to reports. Supports a `?report=<uuid>` deep-link from the domain page document icon. Client-side search across document name, report, and workspace. Clicking a row opens SharePoint in a new tab (no logging).

Component: `web/src/pages/DocumentCatalogPage.tsx`  
Document row: `web/src/components/DocumentRow.tsx`  
Domain icon: `web/src/components/DocumentIcon.tsx`  
Detail: `docs/wiki/document-catalog.md`

### Secondary pages (stubs)

| Route | Title | Status |
|---|---|---|
| `/blog` | Blog | Deferred |
| `/about` | MDP Lineage | Deferred |
| `/repair` | Repair | Deferred |

Detail: `docs/wiki/secondary-pages.md`

---

## Certification status

Reports carry a `certification_status` field sourced from `report_metadata`:

| Value | Meaning |
|---|---|
| `MDP Data Certified` | Validated by the data engineering team |
| `Business Domain User Certified` | Signed off by the domain owner |
| `Third Party` | Data sourced outside the core MDP platform |
| `Unknown` | Not yet reviewed |

Rendered via `<CertBadge status={...} variant="light|dark" />` (`web/src/components/CertBadge.tsx`).  
**Shown on:** domain page — left of lineage chips, separated by a thin vertical divider.  
**Not shown on:** home page catalog rows.

---

## MDP Status panel

Small info panel top-right of the hero. Reads `GET /api/mdp/status` (latest row from `mdp_status_log`). Shows Live/Offline label, refresh session name, completed timestamp, and session status dot.

Source model: `MdpStatusLog` in `models.py`. Migration: `0003_add_mdp_status_log`.  
Detail: `docs/wiki/mdp-status.md`

---

## Marquee banner

Full-width scrolling ticker at the very top of the home page. Messages are hardcoded in `MESSAGES` array inside `web/src/components/MarqueeBanner.tsx` — edit there to update content. Dismiss toggle persists to `localStorage` key `"marquee-banner"`. When dismissed, a "📢 Show announcements" pill restores it.

Detail: `docs/wiki/marquee-banner.md`

---

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/me` | Current user identity |
| `GET` | `/api/catalog` | Full approved report catalog |
| `GET` | `/api/domain/{workspace_id}` | Domain page payload (reports + lineage + videos) |
| `GET` | `/api/me/top10` | User's top 10 reports by launches, last 14 days |
| `GET` | `/api/mdp/status` | Latest MDP status log row |
| `POST` | `/api/log/home-view` | Records a `home_view` event |
| `GET` | `/api/launch/{report_id}` | Logs `launch_click` + 302 redirect to report URL |
| `GET` | `/api/documents` | All documents for approved workspaces, ordered by modified date |
| `GET` | `/api/documents?report_id=<uuid>` | Documents filtered to a single report |

---

## Where to find things

| Topic | Wiki page |
|---|---|
| Home page layout and behaviour | `docs/wiki/home-page.md` |
| Domain page anatomy | `docs/wiki/domain-page.md` |
| MDP Status panel | `docs/wiki/mdp-status.md` |
| Marquee banner | `docs/wiki/marquee-banner.md` |
| All database tables | `docs/wiki/data-model.md` |
| Auth flow + deploy topology | `docs/wiki/architecture.md` |
| Logging events + weekly rollup | `docs/wiki/logging-and-rollup.md` |
| Document Catalog page + API | `docs/wiki/document-catalog.md` |
| Secondary pages | `docs/wiki/secondary-pages.md` |
| IT review / security controls | `docs/wiki/security-and-it.md` |
| Running locally (full detail) | `docs/wiki/running-locally.md` |
| Design decisions (ADRs) | `docs/wiki/decisions/` |
