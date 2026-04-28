# MDP Status panel

**Purpose:** show the current operational state of the MDP (Modern Data Platform) at a glance, without leaving the Launchpad.
**Status:** shipped (iter 2 session).
**Last reviewed:** 2026-04-28.

## Where it lives

Top-right corner of the hero section on the home page. It is a small dark card (`bg-slate-900/90`) that floats over the orange gradient background using `backdrop-blur-sm`.

## What it displays

| Field | Source | Notes |
|---|---|---|
| **Live / Offline** label | `is_operational` | Green text if true, red if false |
| **Refresh Session** name | `session_name` | The name of the last completed refresh session |
| **Completed** date/time | `built_at` | Formatted as `dd Mon yyyy, HH:mm` |
| **Status** | `session_status` | Green dot = `Successful`; amber dot = `Warning` |

The panel title ("MDP Status") is always white. The Live/Offline label is the primary health signal — rendered as `text-sm font-semibold` next to the title.

If no rows exist in `mdp_status_log` the panel renders the text "No status data" instead of the detail block.

## Data source

`GET /api/mdp/status` — returns the single most-recent row from `mdp_status_log` ordered by `built_at DESC`, or `null` if the table is empty.

## `mdp_status_log` table

| column | type | notes |
|---|---|---|
| `id` | `int` (PK, autoincrement) | |
| `session_name` | `varchar(255)` | Human-readable name of the refresh session |
| `session_status` | `varchar(32)` | `Successful` or `Warning` |
| `is_operational` | `boolean` | Overall platform health flag |
| `built_at` | `datetime` (indexed) | Timestamp of the status reading |

Migration: `api/migrations/versions/0003_add_mdp_status_log.py`

## How to update the status

Insert a new row into `mdp_status_log` (via T-SQL or an admin script) after each MDP refresh run. The API always reads the latest row, so new rows automatically supersede old ones. Old rows are retained for history.

Example:

```sql
INSERT INTO mdp_status_log (session_name, session_status, is_operational, built_at)
VALUES ('Funky Monkey', 'Successful', 1, GETUTCDATE());
```

## Implementation pointers

- Panel component: [`web/src/pages/HomePage.tsx`](../../web/src/pages/HomePage.tsx) — `MdpStatusPanel` function
- API router: [`api/src/abi_launchpad/routers/mdp.py`](../../api/src/abi_launchpad/routers/mdp.py)
- ORM model: [`api/src/abi_launchpad/models.py`](../../api/src/abi_launchpad/models.py) — `MdpStatusLog`
- Tests: [`api/tests/test_mdp.py`](../../api/tests/test_mdp.py)

## Related pages

- [`home-page.md`](home-page.md) — where the panel is rendered
- [`data-model.md`](data-model.md) — full table reference
- [`architecture.md`](architecture.md) — `/api/mdp/status` endpoint listing
