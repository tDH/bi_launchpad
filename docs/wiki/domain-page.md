# Domain page

**Purpose:** the per-workspace entry point. Surfaces certification status, lineage, document deep-link, and refresh status before launching the user into Power BI.
**Status:** shipped (iter 1, cert badge added iter 2, row redesigned iter 3 — videos block removed, doc icon promoted to right-aligned).
**Last reviewed:** 2026-04-29.

One domain page = one Fabric workspace. URL: `/domain/<workspace_id>`.

## Layout

1. **Banner** — full-width band sized to match the home-page hero (`min-height: 220px`, `px-8 py-10`). Background is the shared image `/img/gen1.jpg` (sourced from `docs/img/gen1.jpg`, copied into `web/public/img/` so Vite serves it). Workspace name and one-line summary are overlaid with a soft `drop-shadow` for legibility. The per-workspace `domain_metadata.banner_image_url` is no longer rendered — gen1.jpg is used for every domain page until per-workspace banners are reintroduced.
2. **Top action bar** — report count on the left, a single **"Launch App"** button on the right. Deep-links to the published Power BI App home (`catalog_sync.app_url`).
3. **Per-report rows** — one card per report in the workspace, in a vertical stack.

## Per-report row anatomy

Each report renders as a single horizontal flex row, with the per-report summary (if present) wrapping below.

**Left side of the row (in order):**

- **Report name** — *itself* is the launch hyperlink. Clicking calls `GET /api/launch/<report_id>`, which logs the `launch_click` server-side and returns a 302 to `report_url`.
- **Certification badge** — `<CertBadge status={...} variant="light" />`. Always rendered immediately after the report name. One of: `MDP Data Certified` (green), `Business Domain User Certified` (blue), `Third Party` (amber), `Unknown` (grey).
- **Source tags (lineage chips)** — one chip per `report_lineage` row, ordered by `lineage_sources.display_order`. Text-only chip with a small icon if `icon_url` is set. Wrapped in their own flex group so the chips wrap together rather than mixing with the right-side controls.

**Right side of the row** (pushed via `ml-auto`, in order from left to right):

- **Document icon** (`<DocumentIcon />`) — deep-links to `/docs?report=<report_id>`. Sized one tier larger than the cert badge (`h-7 w-7` button, `h-5 w-5` glyph) to read as the primary secondary action on the row.
- **Refresh status** — far right. Green dot + timestamp if `last_refresh_status = 'Completed'`; red dot + "FAILED" if not.

**Below the row:**

- **Short summary** (from `report_metadata.summary`) — small grey paragraph. Hidden if NULL.

The training videos block and the inline `documentation_url` text link have been removed from this page. `report_videos` and `report_metadata.documentation_url` are still returned by the API and stored in the DB, but neither is currently surfaced on the domain page. Videos will be re-introduced under their own design when the time comes.

## Certification status values

| Value | Badge colour | Meaning |
|---|---|---|
| `MDP Data Certified` | Green | Validated by the data engineering team |
| `Business Domain User Certified` | Blue | Signed off by the domain owner |
| `Third Party` | Amber | Data sourced outside the core MDP platform |
| `Unknown` | Grey | Not yet reviewed — use with care |

Source field: `report_metadata.certification_status`. The badge component is shared (`web/src/components/CertBadge.tsx`). Certification status is **not** shown on the home page catalog rows — domain page only.

## Click-through highlight

If the URL carries `?from=<report_id>`:

- Scroll that report's row into view on mount.
- Apply a yellow background (`bg-yellow-100`) that the user can visually scan.

## Failed-refresh treatment

- Red dot + "FAILED · `last_refresh_at`" in the status line.
- Future: link the status line to `/repair?report=<report_id>`.
- The report is still launchable (Power BI will warn the user about stale data).

## Data dependencies

- `catalog_sync` — workspace + report listing, refresh fields, app_url, report_url
- `domain_metadata` — workspace-level summary, base docs_url. `banner_image_url` is currently ignored by the UI (replaced by `/img/gen1.jpg`) but retained on the schema for future re-use.
- `report_metadata` — per-report summary, documentation link, **certification_status**
- `lineage_sources` + `report_lineage` — lineage chips
- `report_videos` — still returned by the API but not surfaced on this page (block removed iter 3)

## API

`GET /api/domain/{workspace_id}` returns one bundled payload: domain metadata + reports with their lineage and videos joined in. Single round-trip.

## Logging triggered from this page

- `launch_click` fires when the user clicks a report-name hyperlink (server-side via `/api/launch/<report_id>`).
- `home_view` is not fired here.

## Open questions

- Many lineage chips (5+): wrap or scroll? Defer to style polish.
- Re-introduction of training videos: own page, modal, or restored as a row sub-block? Defer until videos are re-prioritised.

## Implementation pointers

- Page component: [`web/src/pages/DomainPage.tsx`](../../web/src/pages/DomainPage.tsx)
- Cert badge component: [`web/src/components/CertBadge.tsx`](../../web/src/components/CertBadge.tsx)
- Domain endpoint: [`api/src/abi_launchpad/routers/domain.py`](../../api/src/abi_launchpad/routers/domain.py)
- Domain repository: [`api/src/abi_launchpad/repositories/domain.py`](../../api/src/abi_launchpad/repositories/domain.py)
- Launch redirect + log: [`api/src/abi_launchpad/routers/launch.py`](../../api/src/abi_launchpad/routers/launch.py)

## Related pages

- [`home-page.md`](home-page.md) — where users come from
- [`data-model.md`](data-model.md) — backing tables
- [`logging-and-rollup.md`](logging-and-rollup.md) — `launch_click` flow
- [`secondary-pages.md`](secondary-pages.md) — Docs page (videos overflow) and Repair page (failed refresh)
