# Home page

**Purpose:** the catalog-centric landing page. Users find a report (by search or top-10), then click through to its domain page.
**Status:** shipped (iter 1, redesigned iter 2 session).
**Last reviewed:** 2026-04-28.

## Layout (top to bottom)

1. **Marquee banner** — full-width scrolling announcement ticker. Sits above the hero. Dismissible via ✕ button (state persisted in `localStorage`). See [`marquee-banner.md`](marquee-banner.md).
2. **Hero section** — orange gradient band (`from-orange-600 to-orange-400`). Contains:
   - Left: Aggreko wordmark + "ABI Report Launchpad" subtitle.
   - Right: MDP Status panel (dark card). See [`mdp-status.md`](mdp-status.md).
   - Bottom: full-width search input.
3. **Two-column grid** (`lg:grid-cols-[260px_1fr]`, stacks on mobile):
   - **Left sidebar** — welcome video placeholder + four section cards (Blog, MDP Lineage, Document Catalog, Repair).
   - **Right main** — "Your Top 10" pill row + full report catalog list.

There is no top navigation bar. All primary navigation is through the sidebar section cards and the catalog.

## Behaviour

### Search

- Plain client-side substring filter (case-insensitive).
- Filters across two fields: `report_name` + `workspace_name`.
- No "Search" button; results filter live as the user types.
- No fuzzy matching in this iteration.

### "Your Top 10"

- Fetched from `GET /api/me/top10`.
- Source: `log_events_daily` filtered to `event_type = 'launch_click'`, `user_email = <me>`, last 14 days — grouped by `report_id`, count, top 10.
- Each pill: position + report name. Clicking navigates to `/domain/<workspace_id>?from=<report_id>`.
- Pills are hidden entirely if the user has no launch history.

### Catalog

- Fetched from `GET /api/catalog`.
- Each row: report name (bold), workspace badge (orange pill), arrow indicator. No certification badge on catalog rows — only on the domain page.
- Clicking navigates to `/domain/<workspace_id>?from=<report_id>`.

### Section cards (sidebar)

Static links to secondary pages. Each card shows an icon, title, and one-line description.

| Card | Route | Description |
|---|---|---|
| Blog | `/blog` | Latest updates and articles |
| MDP Lineage | `/about` | Data lineage and source mapping |
| Document Catalog | `/docs` | Guides and reference material |
| Repair | `/repair` | Reports in for a refurb |

### Logging triggered from this page

- Loading `/` fires `POST /api/log/home-view` (records a `home_view` event, best-effort).
- Launch events fire from the domain page, not here.

## Styling notes

- Background: `slate-900` (dark mode throughout).
- Cards/sidebar: `slate-800` with `slate-700` borders.
- Hover states: `orange-500` border lift + shadow.
- Catalog row workspace badge: `bg-orange-900/30 text-orange-300`.
- Top-10 pills: `border-orange-700/50 bg-orange-900/30 text-orange-300`.

## Data dependencies

- `catalog_sync` (synced from Fabric)
- `domain_metadata` (curated — `approved = 1` gate)
- `log_events_daily` (top-10 query)
- `mdp_status_log` (MDP Status panel)

## Open questions

- Should the catalog be virtualised once it grows past ~500 rows? Not needed for ~120; revisit at scale.
- Welcome video placeholder — replace the `div` with an `<iframe>` once a real embed URL is available.

## Implementation pointers

- Page component: [`web/src/pages/HomePage.tsx`](../../web/src/pages/HomePage.tsx)
- Marquee banner: [`web/src/components/MarqueeBanner.tsx`](../../web/src/components/MarqueeBanner.tsx)
- Catalog endpoint: [`api/src/abi_launchpad/routers/catalog.py`](../../api/src/abi_launchpad/routers/catalog.py)
- Top-10 endpoint: [`api/src/abi_launchpad/routers/me.py`](../../api/src/abi_launchpad/routers/me.py)
- MDP status endpoint: [`api/src/abi_launchpad/routers/mdp.py`](../../api/src/abi_launchpad/routers/mdp.py)

## Related pages

- [`domain-page.md`](domain-page.md) — where every catalog click lands
- [`mdp-status.md`](mdp-status.md) — MDP Status panel detail
- [`marquee-banner.md`](marquee-banner.md) — scrolling banner detail
- [`secondary-pages.md`](secondary-pages.md) — sidebar section card targets
- [`logging-and-rollup.md`](logging-and-rollup.md) — events fired from this page
- [`data-model.md`](data-model.md) — backing tables
