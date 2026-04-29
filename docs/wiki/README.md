# ABI Launchpad — Wiki

This wiki is the **living, authoritative description** of the ABI Launchpad. Each page documents one feature or concern. Update pages as the project evolves; use the `decisions/` subfolder for dated, immutable decision records.

> **For future Claude / agent sessions:** read this file first, then the relevant feature pages, before asking the user to re-explain anything.

## What is ABI Launchpad?

An internal intranet hub centred on a searchable Power BI / Fabric report catalog. Users land here, find the report they need (or pick from their personal top 10), and click through to the report's *domain page* — which surfaces refresh status, data lineage, training videos, and a launch button into the published Power BI App.

Stack: **React + Vite** (static SPA) + **FastAPI** backend (BFF auth) + **Fabric SQL/Lakehouse** (catalog + logging). Auth: **Entra ID SSO**.

## Pages

| Page | What's in it |
|---|---|
| [`architecture.md`](architecture.md) | Stack, deploy topology, request/auth flow, three-tier separation |
| [`data-model.md`](data-model.md) | All tables: nightly-synced + curated metadata + logging |
| [`home-page.md`](home-page.md) | Marquee banner, orange hero, two-column layout, sidebar, catalog |
| [`domain-page.md`](domain-page.md) | Banner, Launch App, per-report rows with cert badge, lineage, videos, refresh status |
| [`mdp-status.md`](mdp-status.md) | MDP Status panel in the hero — Live/Offline, session name, status dot |
| [`marquee-banner.md`](marquee-banner.md) | Scrolling announcement ticker — messages, toggle, animation |
| [`logging-and-rollup.md`](logging-and-rollup.md) | Two events, daily table, Sunday rollup to weekly archive |
| [`security-and-it.md`](security-and-it.md) | BFF auth, CSP/HSTS, supply-chain controls — the IT-review summary |
| [`document-catalog.md`](document-catalog.md) | Document Catalog: search page, DocumentRow, DocumentIcon, `/api/documents` |
| [`secondary-pages.md`](secondary-pages.md) | Stubs: Blog, MDP Lineage, Repair (Document Catalog promoted to its own page) |
| [`running-locally.md`](running-locally.md) | Dev quickstart: first run, both servers, tests, smoke checklist |

## Decision records

Short ADRs in [`decisions/`](decisions/) capture *why* a choice was made. They are dated and immutable; if a decision is revised, write a new ADR that links back.

| Date | Decision |
|---|---|
| 2026-04-26 | [Stack choice — React+Vite + FastAPI](decisions/2026-04-26-stack-choice.md) |
| 2026-04-27 | [Rate limit + CSP/HSTS knobs shipped in iter 1](decisions/2026-04-27-rate-limit-and-csp.md) |

## Page template

Each feature page should start with this header so the structure stays predictable:

```markdown
# <Feature name>

**Purpose:** one sentence.
**Status:** draft / approved / shipped.
**Last reviewed:** YYYY-MM-DD.

## Behaviour
## Data dependencies
## Open questions
## Related pages
```
