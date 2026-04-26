# 2026-04-26 — ABI Launchpad initial design

**Status:** approved
**Session type:** brainstorm → design
**Authors:** David Hall (product) · Claude (assistant)

This is a dated session record. The living, authoritative description of every feature lives in [`docs/wiki/`](../../wiki/README.md) and is updated as the project evolves. This file is a small breadcrumb so anyone can trace decisions back to the conversation that produced them.

## What we agreed in this session

- **Project:** an internal hub ("ABI Launchpad") centred on a searchable Power BI / Fabric report catalog.
- **Stack:** React + Vite SPA, FastAPI backend (BFF auth pattern), Fabric SQL/Lakehouse for catalog + logging tables. Static frontend, small backend — fits the org's "neutral, easy to host on intranet" constraint.
- **Identity:** Entra ID SSO; tokens held server-side, browser only sees an `HttpOnly` session cookie.
- **Catalog source:** nightly Fabric sync into a `catalog_sync` table; curated `domain_metadata` joined at query time.
- **Domain = Fabric workspace**, only `approved=1` workspaces with a published App appear (~25 onboarded at launch, scaling toward ~100).
- **Logging:** two events (`home_view`, `launch_click`) into `log_events_daily`; Sunday 23:30 rollup into `log_events_archive` keyed by (user, workspace, week); raw daily rows hard-deleted after rollup.
- **"Your Top 10":** per-user, by launch count, last 14 days.
- **Wiki convention adopted:** every feature gets its own living `docs/wiki/<feature>.md` page; this file is the dated session pointer.

## Where to read more

- Architecture & deploy topology — [`docs/wiki/architecture.md`](../../wiki/architecture.md)
- Data model — [`docs/wiki/data-model.md`](../../wiki/data-model.md)
- Home page behaviour — [`docs/wiki/home-page.md`](../../wiki/home-page.md)
- Domain page behaviour — [`docs/wiki/domain-page.md`](../../wiki/domain-page.md)
- Logging & weekly rollup — [`docs/wiki/logging-and-rollup.md`](../../wiki/logging-and-rollup.md)
- Security & IT — [`docs/wiki/security-and-it.md`](../../wiki/security-and-it.md)
- Out-of-scope / deferred — [`docs/wiki/secondary-pages.md`](../../wiki/secondary-pages.md)
- Stack-choice ADR — [`docs/wiki/decisions/2026-04-26-stack-choice.md`](../../wiki/decisions/2026-04-26-stack-choice.md)

## Out of scope (deferred)

Blog, About, Documentation page, Game, Repair-reports page, in-app metadata admin UI, fuzzy search, workspace-level launch fallback. See `secondary-pages.md`.

## Next step

Hand off to `superpowers:writing-plans` to produce a sequenced implementation plan from these wiki pages.
