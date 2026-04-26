# ADR — Stack choice: React + Vite + FastAPI

**Date:** 2026-04-26
**Status:** accepted

## Context

ABI Launchpad must run on the local intranet. IT's hosting environment supports a static frontend plus a small backend service (Python or Node), but is sensitive to anything novel — Power Apps / SPFx / "what is Node?" friction.

We need:
- A searchable report catalog page with live filtering.
- Per-domain pages with embedded SharePoint videos and Power BI deep-links.
- Entra ID SSO with tokens kept off the browser.
- A scheduled weekly rollup job over a logging table.

## Options considered

1. **React + Vite SPA + Python FastAPI backend** *(chosen)*
2. React + Vite SPA + Node/Express backend
3. Plain HTML/Vanilla JS + ASP.NET or Python backend
4. (Not considered: Power Apps / SPFx / Power Pages — ruled out by user before the brainstorm)

## Decision

Option 1 — React + Vite + FastAPI.

## Why

- **Static output fits the host.** `vite build` produces plain `.html`/`.js`/`.css`. IT hosts a static folder; no Node runtime on the production frontend. The framing "no runtime on the frontend host" generally lands well in IT review.
- **Python is the BI lingua franca.** Microsoft's Fabric SDK and most internal BI scripts in the org are Python. FastAPI keeps the backend small and recognisable to future BI hires.
- **BFF auth is well-trodden in FastAPI.** `azure-identity` + `msal` are the official MSFT Python libraries, with current MS-recommended patterns documented.
- **React's accessibility primitives** (focus management, ARIA hooks, keyboard nav) are well-trodden — important because the page has to be accessible.
- **Two languages is acceptable.** TS for SPA, Python for API. The boundary is a thin REST contract; no shared logic to keep in sync.

## Why not the alternatives

- **Node/Express backend (option 2)** — TypeScript end-to-end is nice, but Fabric/MSFT samples are sparser in Node, and the BI-team's centre of gravity is Python.
- **Vanilla JS + any backend (option 3)** — saves a build step and a framework, but hand-rolling search, accessibility, recent-reports state, and routing pays off only if the page genuinely stays this small forever. It will not.

## Consequences

- Two-language repo (TS + Python). CI must lint, test, and build both.
- Frontend deploy = copy `dist/`; backend deploy = container or wheel + service restart. Two deploy paths to wire up.
- npm and PyPI supply chains both need controls (lockfiles, `npm audit`, `pip-audit`, optional internal proxy). Standard mitigations apply.
- Source maps must be disabled in prod (`build.sourcemap: false`).

## Revisit if

- Fabric SDK story becomes much stronger in Node than Python.
- The org standardises on a different intranet hosting model (e.g. mandates SPFx).
- The backend grows enough that "small FastAPI service" stops being the right shape.
