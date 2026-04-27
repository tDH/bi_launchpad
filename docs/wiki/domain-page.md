# Domain page

**Purpose:** the per-workspace entry point. Surfaces refresh status, lineage, and training videos before launching the user into Power BI.
**Status:** shipped (iter 1). Style polish deferred.
**Last reviewed:** 2026-04-27.

One domain page = one Fabric workspace. URL: `/domain/<workspace_id>`.

## Layout

1. **Banner** — full-width image (from `domain_metadata.banner_image_url`) or branded gradient fallback. Workspace name and one-line summary overlaid.
2. **Top action bar** — meta line on the left (`N reports · Last sync · workspace owner`), a single big **"Launch App"** button on the right. The button deep-links to the published Power BI App home (`catalog_sync.app_url`).
3. **Per-report rows** — one card per report in the workspace, in a vertical stack.

## Per-report row anatomy

**Left column (main):**

- **Report name** — *itself* is the launch hyperlink. Clicking calls `GET /api/launch/<report_id>`, which logs the `launch_click` server-side and returns a 302 to `report_url`. There is no separate "Launch report" button.
- **Lineage chips** — one chip per `report_lineage` row, ordered by `lineage_sources.display_order`. Renders as a small icon (from `icon_url`) + name; falls back to a text-only chip if no icon is set.
- **Refresh status** — green dot + timestamp if `last_refresh_status = 'Completed'`; red dot + "FAILED" if not. Failed status will eventually link to the Repair page (placeholder route now).
- **Short summary** (from `report_metadata.summary`) + a **Documentation →** link (from `report_metadata.documentation_url`; hidden if NULL). Reports without a curated metadata row still render — these fields just appear blank.

**Right column (~280px):**

- **Training videos** — text-only list of `report_videos` for this report, ordered by `display_order`. Each row shows title + duration. Clicking expands a SharePoint Stream embed inline (replaces the row, or expands beneath it). Clicking another video collapses the previous one. **No thumbnails** — keeps the page light.
- Inline shows the **top 5**. If more exist, a `+ N more · see all in Docs →` link points to the docs page (deferred but route stub will exist).
- "No videos yet." if the report has no entries.

## Click-through highlight

If the URL carries `?from=<report_id>`:

- Scroll that report's row into view on mount.
- Apply a yellow background that fades to transparent over ~2 seconds.

This makes it visually obvious why the user landed here without making them re-find the row they already chose.

## Failed-refresh treatment

- Red dot + "FAILED · `last_refresh_at`" in the status line.
- Future: link the status line to `/repair?report=<report_id>`.
- The report name is still launchable (a stale-but-failed report is sometimes still useful and Power BI's own UI will warn the user).

## Data dependencies

- `catalog_sync` — workspace + report listing, refresh fields, app_url, report_url
- `domain_metadata` — banner, workspace-level summary, base docs_url
- `report_metadata` — per-report summary + documentation link
- `lineage_sources` + `report_lineage` — lineage chips
- `report_videos` — inline video list

## API

`GET /api/domain/{workspace_id}` returns one bundled payload: domain metadata + reports with their lineage and videos joined in. Single round-trip.

## Logging triggered from this page

- The `home_view` event is *not* fired here.
- `launch_click` fires when the user clicks a report-name hyperlink (server-side, before the redirect, via `/api/launch/<report_id>`).

## Open questions

- Should the inline video player be a full-width modal/lightbox, or always render in the right rail? Defer to style polish.
- When a report has many lineage chips (5+), do we wrap or scroll? Defer to style polish.

## Implementation pointers

- Page component: [`web/src/pages/DomainPage.tsx`](../../web/src/pages/DomainPage.tsx)
- Domain endpoint + repository: [`api/src/abi_launchpad/routers/domain.py`](../../api/src/abi_launchpad/routers/domain.py), [`api/src/abi_launchpad/repositories/domain.py`](../../api/src/abi_launchpad/repositories/domain.py)
- Launch redirect + log: [`api/src/abi_launchpad/routers/launch.py`](../../api/src/abi_launchpad/routers/launch.py)

## Related pages

- [`home-page.md`](home-page.md) — where users come from
- [`data-model.md`](data-model.md) — backing tables
- [`logging-and-rollup.md`](logging-and-rollup.md) — `launch_click` flow
- [`secondary-pages.md`](secondary-pages.md) — Docs page (where "see all videos" points), Repair page (where FAILED status will eventually point)
