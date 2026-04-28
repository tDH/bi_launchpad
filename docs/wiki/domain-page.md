# Domain page

**Purpose:** the per-workspace entry point. Surfaces certification status, refresh status, lineage, and training videos before launching the user into Power BI.
**Status:** shipped (iter 1, cert badge added iter 2 session).
**Last reviewed:** 2026-04-28.

One domain page = one Fabric workspace. URL: `/domain/<workspace_id>`.

## Layout

1. **Banner** — full-width image (from `domain_metadata.banner_image_url`) or branded gradient fallback. Workspace name and one-line summary overlaid.
2. **Top action bar** — report count on the left, a single **"Launch App"** button on the right. Deep-links to the published Power BI App home (`catalog_sync.app_url`).
3. **Per-report rows** — one card per report in the workspace, in a vertical stack.

## Per-report row anatomy

**Left column (main):**

- **Report name** — *itself* is the launch hyperlink. Clicking calls `GET /api/launch/<report_id>`, which logs the `launch_click` server-side and returns a 302 to `report_url`.
- **Certification badge** — `<CertBadge status={...} variant="light" />`. Always rendered immediately after the report name, before lineage chips. One of: `MDP Data Certified` (green), `Business Domain User Certified` (blue), `Third Party` (amber), `Unknown` (grey).
- **Divider** — a thin `1px` vertical line (`h-3.5 w-px bg-gray-300`) separates the cert badge from the lineage chips. Only rendered when there is at least one lineage chip.
- **Lineage chips** — one chip per `report_lineage` row, ordered by `lineage_sources.display_order`. Text-only chip with a small icon if `icon_url` is set.
- **Refresh status** — green dot + timestamp if `last_refresh_status = 'Completed'`; red dot + "FAILED" if not.
- **Short summary** (from `report_metadata.summary`) + a **Documentation →** link (from `report_metadata.documentation_url`; hidden if NULL).

**Right column (~280px):**

- **Training videos** — text list of `report_videos` ordered by `display_order`. Clicking expands an inline SharePoint Stream embed; clicking another collapses the previous one. No thumbnails.
- Shows top 5. If more exist: `+ N more · see all in Docs →` link (deferred docs page).
- "No videos yet." if the report has no entries.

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
- `domain_metadata` — banner, workspace-level summary, base docs_url
- `report_metadata` — per-report summary, documentation link, **certification_status**
- `lineage_sources` + `report_lineage` — lineage chips
- `report_videos` — inline video list

## API

`GET /api/domain/{workspace_id}` returns one bundled payload: domain metadata + reports with their lineage and videos joined in. Single round-trip.

## Logging triggered from this page

- `launch_click` fires when the user clicks a report-name hyperlink (server-side via `/api/launch/<report_id>`).
- `home_view` is not fired here.

## Open questions

- Inline video player: full-width modal vs right-rail expansion? Defer to style polish.
- Many lineage chips (5+): wrap or scroll? Defer to style polish.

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
