# Secondary pages (deferred)

**Purpose:** track ideas that are part of the long-term vision but explicitly **out of scope** for the first iteration.
**Status:** deferred.
**Last reviewed:** 2026-04-26.

These exist as nav links and placeholder routes so the iteration-1 build doesn't have dead-end UI, but their behaviour is intentionally minimal until we brainstorm them properly.

## Pages

| Page | Status | Iteration-1 treatment |
|---|---|---|
| **Blog** | Deferred | Nav link to `/blog`; static placeholder page ("coming soon"). No post storage, no author flow. Separate brainstorm before building. |
| **About / Info** | Deferred | Nav link to `/about`; single static page is enough for v1. |
| **Documentation** | Deferred but **partially scaffolded** | Route `/docs` exists; the "see all videos" link from a domain page points here with `?report=<id>`. Real content + structure is its own brainstorm. |
| **Game** | Deferred | Pure unknown — scope when ready. Nav link only. |
| **Repair reports** | Deferred but **referenced** | The "FAILED refresh" red dot on a domain page points to `/repair?report=<id>`. The route renders a placeholder; full design later. |
| **Admin / metadata editor** | Deferred | T-SQL edits on `domain_metadata` / `report_metadata` / `report_videos` / `report_lineage` are sufficient at current scale. Build an in-app editor when curation volume grows. |

## Deferred technical pieces

- **Documentation deep-linking from the video "see all"** — wiki entry exists, code stub exists, the page itself awaits its own spec.
- **Approval workflow for new domains** — `domain_metadata.approved = 1` is the current gate; no UI/workflow around it.
- **Search ranking / fuzzy matching** — current scope is plain substring filter on report + workspace name. Fuzzy / typo tolerance is a future enhancement.
- **Workspace-level launch fallback** — when a workspace has no published App, it currently doesn't appear at all. If that needs to change, revisit.
- **Public anonymous access / external sharing** — not needed; Entra-only.

## How to promote one of these to in-scope

1. Run a fresh brainstorming session for that page.
2. Move its line out of this file into its own `docs/wiki/<page>.md`.
3. Add an ADR under `docs/wiki/decisions/` if the design involves a notable choice.
4. Update `docs/wiki/README.md` index.

## Related pages

- [`home-page.md`](home-page.md) — links to all secondary pages from the top nav
- [`domain-page.md`](domain-page.md) — points at `/repair` and `/docs`
