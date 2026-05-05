# Secondary pages

**Purpose:** track the supporting pages that exist as route stubs in iter 1. Full builds are deferred until individually brainstormed.
**Status:** stubs shipped.
**Last reviewed:** 2026-04-28.

These pages have working routes and stub components. They appear as sidebar section cards on the home page. Their content is placeholder until each receives its own design session.

## Pages

| Page | Route | Sidebar title | Status |
|---|---|---|---|
| **Blog** | `/blog` | Blog | Deferred — flagged off (`FEATURES.blog` in `web/src/features.ts`) |
| **MDP Lineage** | `/about` | MDP Lineage | Deferred — flagged off (`FEATURES.mdpLineage` in `web/src/features.ts`) |
| **Document Catalog** | `/docs` | Document Catalog | [Shipped — see `document-catalog.md`](document-catalog.md) |
| **Repair** | `/repair` | Repair | Deferred |

> Note: the route `/about` intentionally retains its original path while the sidebar label has been updated to "MDP Lineage". The route can be renamed when the page is built out.

> Blog and MDP Lineage are gated behind boolean flags in `web/src/features.ts`. While their flag is `false`, the route does not register, the sidebar card is hidden, and the marquee announcement message about that feature is dropped. Flip the flag to `true` to restore all three surfaces in one edit.

## Page intentions

### Blog
Latest updates and articles about the BI platform and report catalog. No post storage or author flow in scope yet.

### MDP Lineage
A dedicated view for exploring data lineage across the platform — showing what source systems feed which reports and how data flows. Connected to the `lineage_sources` and `report_lineage` tables. This will replace the per-report lineage chips with a richer, cross-domain view.

### Document Catalog
Shipped in iter 3. See [`document-catalog.md`](document-catalog.md) for full detail.

### Repair
A register of reports currently being updated or fixed — "reports in for a refurb." The domain page's red FAILED refresh status will eventually link to `/repair?report=<report_id>`. Full design later.

## Deferred technical pieces

- **Documentation deep-linking from the video "see all"** — the domain page video overflow link uses `${docs_url}?report=<id>`; `docs_url` on `domain_metadata` must be set to `/docs` for this to work. The `DocumentIcon` on each report row already deep-links correctly without `docs_url`.
- **Approval workflow for new domains** — `domain_metadata.approved = 1` is the current gate; no UI/workflow around it.
- **Search ranking / fuzzy matching** — current scope is plain substring filter. Fuzzy / typo tolerance is a future enhancement.
- **Admin / metadata editor** — T-SQL edits on `domain_metadata` / `report_metadata` / `report_videos` / `report_lineage` are sufficient at current scale. Build an in-app editor when curation volume grows.

## How to promote one of these to in-scope

1. Run a fresh brainstorming session for that page.
2. Move its row out of this file into its own `docs/wiki/<page>.md`.
3. Add an ADR under `docs/wiki/decisions/` if the design involves a notable choice.
4. Update `docs/wiki/README.md` index.

## Related pages

- [`home-page.md`](home-page.md) — sidebar section cards link to all secondary pages
- [`domain-page.md`](domain-page.md) — points at `/repair` and `/docs`
