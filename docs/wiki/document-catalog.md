# Document Catalog

**Purpose:** A search-first page listing SharePoint-hosted documents tied to Power BI reports, with a deep-link entry point from each report row on the domain page.
**Status:** shipped (v1 — seed data; Graph sync deferred to v2).
**Last reviewed:** 2026-04-29.

## Behaviour

### Page (`/docs`)

Full-width layout (no hero, no sidebar). Top-to-bottom:

1. **Header** — "Document Catalog" title + subtitle "Search supporting documents across all reports."
2. **Active filter chip** (shown only when `?report=<uuid>` is present) — "Showing docs for: `<report_name>` ✕". Clicking ✕ navigates to `/docs` (clears filter). Report name is resolved from the first row of the response; if zero rows are returned, falls back to `/api/catalog` to resolve the name.
3. **Search input** — client-side substring filter across `document_name`, `report_name`, `workspace_name`. Case-insensitive, live-filtered via `useMemo`.
4. **Document list** — flat list of `DocumentRow` cards ordered by `modified_at` descending.
5. **Empty states:**
   - Loading: "Loading…"
   - Search active, nothing matches: "No documents match — try fewer words."
   - Filtered by report, zero docs: "No documents for this report yet."
   - Full catalog empty: "No documents in the catalog yet."

### DocumentRow layout

Horizontal card, three slots:
- **Left:** file-type badge (`DOCX`/`PPTX`/`XLSX`/`PDF` in type-specific colour) + document name.
- **Middle:** workspace pill (`bg-orange-900/30 text-orange-300`) · report pill (`bg-slate-700 text-slate-300`).
- **Right:** "Modified `<relative>`" (e.g. "2d ago") — hidden on small screens.

Clicking a row opens the SharePoint URL in a **new tab** (`target="_blank" rel="noopener noreferrer"`). **No click logging.**

### Domain page icon

Each report row on the domain page shows a small stacked-pages SVG icon (`DocumentIcon`) immediately after `CertBadge`. Clicking navigates to `/docs?report=<report_id>`. Icon is **always rendered**; empty state is handled by the catalog page.

## API

| Method | Path | Purpose |
|---|---|---|
| `GET` | `/api/documents` | All documents for approved workspaces, ordered by `modified_at` desc |
| `GET` | `/api/documents?report_id=<uuid>` | Filtered to a single report |

Response shape:
```json
{
  "documents": [
    {
      "doc_id": "...",
      "report_id": "...",
      "report_name": "Sales Dashboard",
      "workspace_id": "...",
      "workspace_name": "Finance",
      "document_name": "Sales User Guide.docx",
      "sharepoint_url": "https://...",
      "doc_type": "docx",
      "modified_at": "2026-04-27T10:00:00"
    }
  ]
}
```

## Data dependencies

| Table | Role |
|---|---|
| `report_documents` | One row per document; FK to `catalog_sync.report_id` |
| `catalog_sync` | Provides `report_name`, `workspace_name`, `workspace_id` |
| `domain_metadata` | Approval gate — only documents whose workspace is `approved=1` are exposed |

The `report_documents` table has a unique constraint on `(report_id, sharepoint_url)`. `doc_type` is a free `String(16)` — accepted values are `docx`, `pptx`, `xlsx`, `pdf`, `other`.

`domain_metadata` and `report_metadata` each have a nullable `sharepoint_folder_id` column reserved for v2 sync mapping. Both are null in v1.

## v1 data source

In v1, documents are seeded via `api/scripts/seed_dev_db.py`. Three documents are added per report except `Operations KPIs`, which has zero documents (useful for testing the empty-state path).

## v2 follow-up — Microsoft Graph sync

Deferred. Will require:
- Azure app registration with `Sites.Read.All` application permission.
- `SHAREPOINT_SITE_ID`, `SHAREPOINT_DRIVE_ID` added to `.env`.
- Sync script at `api/scripts/sync_documents.py` using `msal` + `httpx`.
- Folder mapping: workspace folder → `domain_metadata.sharepoint_folder_id`; report sub-folder → `report_metadata.sharepoint_folder_id` (explicit IDs, not folder names).
- Nightly APScheduler job in `main.py` (gated on credentials present).

### Open questions for v2

- Graph throttling on large libraries — implement delta tokens.
- What to do when a file appears in two report folders (current model assumes 1:1).

## Related pages

- [`domain-page.md`](domain-page.md) — `DocumentIcon` is embedded in each report row
- [`home-page.md`](home-page.md) — sidebar card links to `/docs`
- [`data-model.md`](data-model.md) — `report_documents` table
- [`secondary-pages.md`](secondary-pages.md) — Document Catalog previously listed as deferred
