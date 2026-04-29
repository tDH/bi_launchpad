# Data model

**Purpose:** every table the Launchpad reads or writes, and who owns each.
**Status:** shipped (iter 1, extended iter 2 + iter 3 sessions).
**Last reviewed:** 2026-04-29.

Tables fall into three groups:

- **Synced from Fabric** — refreshed nightly, treated as read-only by the app.
- **Curated by us** — small, hand-edited reference/metadata tables.
- **Logging** — written by the backend on user activity. See [`logging-and-rollup.md`](logging-and-rollup.md) for full detail.

## Synced from Fabric (nightly)

### `catalog_sync`

A flat row per report in any approved workspace. Overwritten each night by the Fabric pipeline.

| column | type | notes |
|---|---|---|
| `workspace_id` | `uniqueidentifier` | Fabric workspace GUID |
| `workspace_name` | `nvarchar` | display name |
| `app_url` | `nvarchar` | deep link to the published Power BI App home |
| `report_id` | `uniqueidentifier` | |
| `report_name` | `nvarchar` | |
| `report_url` | `nvarchar` | direct link to the report inside the app |
| `last_refresh_at` | `datetime2` | from Fabric refresh history |
| `last_refresh_status` | `varchar` | `Completed` / `Failed` / `Unknown` |
| `synced_at` | `datetime2` | row write time |

**Rule:** the Fabric pipeline only includes workspaces whose `workspace_id` exists in `domain_metadata` with `approved = 1` AND that have a published Power BI App.

## Curated metadata (you maintain)

### `domain_metadata`

One row per approved workspace.

| column | type | notes |
|---|---|---|
| `workspace_id` | `uniqueidentifier` (PK) | |
| `approved` | `bit` | only `1` rows are visible in the Launchpad |
| `summary` | `nvarchar(max)` | shown in the banner subtitle |
| `banner_image_url` | `nvarchar` | branding image / gradient fallback |
| `docs_url` | `nvarchar` | used by the video overflow link on the domain page (`${docs_url}?report=<id>`); nullable |
| `sharepoint_folder_id` | `nvarchar` | **v2 reserved** — SharePoint drive folder ID for this workspace; null in v1; used by Graph sync to map workspace → report folder tree |

### `report_metadata`

One row per curated report. Holds the human-authored fields Fabric can't give us reliably.

| column | type | notes |
|---|---|---|
| `report_id` | `uniqueidentifier` (PK, FK → `catalog_sync.report_id`) | |
| `summary` | `nvarchar(max)` | one- or two-line description shown in the report row on the domain page |
| `documentation_url` | `nvarchar` | the per-report "Documentation →" link on the row; nullable (link hidden if NULL) |
| `certification_status` | `varchar(64)` | one of: `MDP Data Certified`, `Business Domain User Certified`, `Third Party`, `Unknown`; nullable (renders as `Unknown` badge) |
| `sharepoint_folder_id` | `nvarchar` | **v2 reserved** — SharePoint sub-folder ID for this report; null in v1; used by Graph sync to map report folder → documents |

A report appears in the Launchpad even if its `report_metadata` row is missing — summary and doc link just render empty. This keeps the Fabric sync independent of curation backlog.

### `lineage_sources` (extensible reference table)

| column | type | notes |
|---|---|---|
| `id` | `int` (PK) | |
| `name` | `varchar` | e.g. `CMR`, `ERP`, `Sitewatch`, `Unknown` |
| `icon_url` | `nvarchar` | small icon shown next to the report name |
| `display_order` | `int` | controls left-to-right rendering on the row |

### `report_lineage` (many-to-many)

| column | type |
|---|---|
| `report_id` | `uniqueidentifier` (FK → `catalog_sync.report_id`) |
| `lineage_source_id` | `int` (FK → `lineage_sources.id`) |

A single report can carry multiple lineage tags (e.g. `CMR + ERP`). The set is editable over time as upstream data changes.

### `report_videos`

| column | type | notes |
|---|---|---|
| `id` | `int` (PK) | |
| `report_id` | `uniqueidentifier` (FK) | |
| `title` | `nvarchar` | |
| `embed_url` | `nvarchar` | SharePoint Stream embed URL |
| `display_order` | `int` | top 5 by order are shown inline; rest live on the docs page |

### `report_documents`

One row per SharePoint document tied to a specific report. In v1, populated by `api/scripts/seed_dev_db.py`. In v2, synced nightly via Microsoft Graph.

| column | type | notes |
|---|---|---|
| `doc_id` | `uniqueidentifier` (PK) | |
| `report_id` | `uniqueidentifier` (FK → `catalog_sync.report_id`, indexed) | |
| `document_name` | `varchar(512)` | display name from SharePoint |
| `sharepoint_url` | `varchar(2048)` | direct web URL; opens in new tab |
| `doc_type` | `varchar(16)` | `docx`, `pptx`, `xlsx`, `pdf`, or `other` |
| `modified_at` | `datetime` (indexed) | last-modified timestamp from SharePoint |
| `synced_at` | `datetime` | when this row was last written by the sync |

Unique constraint on `(report_id, sharepoint_url)`. Migration: `0005_add_report_documents`.

See [`document-catalog.md`](document-catalog.md) for the full feature spec.

## Platform status

### `mdp_status_log`

Written by an external process (MDP pipeline) after each refresh run. The Launchpad reads only the most-recent row.

| column | type | notes |
|---|---|---|
| `id` | `int` (PK, autoincrement) | |
| `session_name` | `varchar(255)` | Human-readable refresh session name |
| `session_status` | `varchar(32)` | `Successful` or `Warning` |
| `is_operational` | `boolean` | Overall platform health flag |
| `built_at` | `datetime` (indexed) | Timestamp of the status reading |

Migration: `0003_add_mdp_status_log`. See [`mdp-status.md`](mdp-status.md) for how to update this table.

## Logging

See [`logging-and-rollup.md`](logging-and-rollup.md). Two tables:

- `log_events_daily` — raw events; truncated weekly.
- `log_events_archive` — one row per `(user, workspace, week_start_date)`; grows forever.

## Editing curated metadata

For now: T-SQL against the Fabric SQL endpoint. An in-app admin UI is **deferred** ([see `secondary-pages.md`](secondary-pages.md)). When curation volume grows, revisit.

## Implementation pointers

- ORM models: [`api/src/abi_launchpad/models.py`](../../api/src/abi_launchpad/models.py)
- Alembic migrations: [`api/migrations/versions/`](../../api/migrations/versions/)
- Fabric sync row builder: [`fabric/sync_catalog.py`](../../fabric/sync_catalog.py)

## Related pages

- [`architecture.md`](architecture.md) — where these tables sit
- [`logging-and-rollup.md`](logging-and-rollup.md) — log table detail
- [`home-page.md`](home-page.md), [`domain-page.md`](domain-page.md) — how each table is consumed
