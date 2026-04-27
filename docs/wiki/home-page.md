# Home page

**Purpose:** the catalog-centric landing page. Users find a report (by search or top-10), then click through to its domain page.
**Status:** shipped (iter 1).
**Last reviewed:** 2026-04-27.

## Layout (top to bottom)

1. **Top nav** — small text in the top-right: Blog · About · Docs · Game · Repair · user info. Deliberately understated so the catalog dominates.
2. **Hero section** — page title "Find a report" + a large centred search input.
3. **"Your Top 10" pill row** — slim horizontal band beneath the search; small pills, scrolls horizontally if it overflows.
4. **Report catalog** — the main feature. Full-width list of every approved/published report.

## Behaviour

### Search

- Plain client-side substring filter (case-insensitive).
- Filters across two fields: `report_name` + `workspace_name`.
- No "Search" button; results filter live as the user types.
- No fuzzy matching, no ranking, no autocomplete in this iteration.

### "Your Top 10"

- Rendered server-side from `GET /api/me/top10`.
- Source query: `log_events_daily` filtered to `event_type = 'launch_click'`, `user_email = <me>`, `event_at` within last 14 days.
- Group by `report_id`, count, top 10. (14-day window stays inside `log_events_daily` since rollup is weekly.)
- Each pill shows position + report name. Clicking goes to the report's domain page.

### Catalog

- Rendered server-side from `GET /api/catalog`.
- Endpoint joins `catalog_sync` with `domain_metadata` filtering on `approved = 1`. Reports without a published App are excluded.
- Each row: report name (left), workspace/app name (smaller, dimmer), arrow indicator (right).
- Clicking a row navigates to `/domain/<workspace_id>?from=<report_id>`.

### Click-through highlighting (deep-link)

- The `?from=<report_id>` query param is read by the domain page.
- That report's row scrolls into view and gets a soft highlight (yellow background fading over 2s).
- Cost: ~10 lines on the domain page; in scope.

### Logging triggered from this page

- Loading `/` fires `POST /api/log/home-view` (server records a `home_view` event).
- The launch event itself fires from the *domain page* when the user clicks the report-name hyperlink, not from this page.

## Data dependencies

- `catalog_sync` (synced from Fabric)
- `domain_metadata` (curated)
- `log_events_daily` (top-10 query reads this)

## Open questions

- Should the catalog be virtualised once it grows past ~500 rows? Not needed for ~120; revisit at scale.
- Empty state copy when search returns zero matches? Default to "No reports match — try fewer words" for now.

## Implementation pointers

- Page component: [`web/src/pages/HomePage.tsx`](../../web/src/pages/HomePage.tsx)
- Catalog endpoint: [`api/src/abi_launchpad/routers/catalog.py`](../../api/src/abi_launchpad/routers/catalog.py)
- Top-10 endpoint: [`api/src/abi_launchpad/routers/me.py`](../../api/src/abi_launchpad/routers/me.py)
- Log endpoint: [`api/src/abi_launchpad/routers/log.py`](../../api/src/abi_launchpad/routers/log.py)

## Related pages

- [`domain-page.md`](domain-page.md) — where every catalog click lands
- [`logging-and-rollup.md`](logging-and-rollup.md) — events fired from this page
- [`data-model.md`](data-model.md) — backing tables
