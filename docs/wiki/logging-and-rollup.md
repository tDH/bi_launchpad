# Logging & weekly rollup

**Purpose:** capture how users move through the Launchpad, in a way that survives JS-disabled or scripted clients.
**Status:** shipped (iter 1).
**Last reviewed:** 2026-04-27.

## Two events

| Event | Fired by | When |
|---|---|---|
| `home_view` | `POST /api/log/home-view` from SPA on mount | User loads `/` |
| `launch_click` | `GET /api/launch/{report_id}` (server-side write before 302) | User clicks a report-name hyperlink on a domain page |

`launch_click` writes are unbypassable: the redirect is the response, so the row is committed before the user reaches Power BI.

## `log_events_daily`

Hot table. All event writes go here. Truncated weekly during rollup.

| column | type | notes |
|---|---|---|
| `event_id` | `bigint identity` (PK) | |
| `event_at` | `datetime2` | server time, UTC |
| `event_type` | `varchar` | `home_view` or `launch_click` |
| `user_email` | `nvarchar` | from session |
| `user_display_name` | `nvarchar` | from session |
| `workspace_id` | `uniqueidentifier` | nullable for `home_view` |
| `report_id` | `uniqueidentifier` | nullable for `home_view` |
| `source_page` | `varchar` | `catalog`, `top10`, or `direct_link` (where on Home / direct URL the click came from) |

Indexed on `(user_email, event_at)` for the top-10 query.

## Weekly rollup job

**Schedule:** Sunday 23:30 (server time).

**Logic:**

1. Compute `week_start_date = Monday of the just-finished week`.
2. Aggregate from `log_events_daily` where `event_at` is between `week_start_date` 00:00 and `week_start_date + 7 days`:

```sql
INSERT INTO log_events_archive
  (user_email, workspace_id, week_start_date, home_view_count, launch_count, first_seen_at, last_seen_at)
SELECT
  user_email,
  workspace_id,
  @week_start_date,
  SUM(CASE WHEN event_type = 'home_view'   THEN 1 ELSE 0 END),
  SUM(CASE WHEN event_type = 'launch_click' THEN 1 ELSE 0 END),
  MIN(event_at),
  MAX(event_at)
FROM log_events_daily
WHERE event_at >= @week_start_date AND event_at < DATEADD(day, 7, @week_start_date)
GROUP BY user_email, workspace_id;
```

3. **Hard-delete** the rolled-up rows from `log_events_daily`. No 90-day retention.

Implemented either as APScheduler in the FastAPI process, or as an external cron triggering an authenticated admin endpoint (e.g. `POST /api/admin/rollup`). Decide at implementation time based on what the deploy environment makes easier.

## `log_events_archive`

Compact, grows forever. One row per `(user_email, workspace_id, week_start_date)`.

| column | type |
|---|---|
| `user_email` | `nvarchar` |
| `workspace_id` | `uniqueidentifier` |
| `week_start_date` | `date` |
| `home_view_count` | `int` |
| `launch_count` | `int` |
| `first_seen_at` | `datetime2` |
| `last_seen_at` | `datetime2` |

Composite PK: `(user_email, workspace_id, week_start_date)`.

Note: `home_view` rows in the daily table have `workspace_id = NULL`. Those aggregate to a row keyed `(user_email, NULL, week_start_date)` in the archive.

## "Your Top 10" query

```sql
SELECT TOP 10 report_id, COUNT(*) AS launches
FROM log_events_daily
WHERE user_email = @me
  AND event_type = 'launch_click'
  AND event_at >= DATEADD(day, -14, SYSUTCDATETIME())
GROUP BY report_id
ORDER BY launches DESC;
```

A 14-day window always lives entirely within `log_events_daily` (rollup happens weekly).

## Endpoint protections

- `/api/log/home-view` requires an authenticated session.
- Per-user rate limit (e.g. 60 req/min) — defends against accidental loops.
- `/api/launch/{report_id}` validates the user has access to that report's workspace before redirecting.

## Open questions

- If the rollup ever fails, do we retry automatically or alert? Default: log the failure and surface to ops; do not retry blindly (idempotency is fine since archive PK would conflict).

## Implementation pointers

- Log endpoint: [`api/src/abi_launchpad/routers/log.py`](../../api/src/abi_launchpad/routers/log.py) (rate limited 60/min)
- Launch endpoint: [`api/src/abi_launchpad/routers/launch.py`](../../api/src/abi_launchpad/routers/launch.py)
- Top-10 query: [`api/src/abi_launchpad/repositories/logs.py`](../../api/src/abi_launchpad/repositories/logs.py)
- Rollup job: [`api/src/abi_launchpad/jobs/rollup.py`](../../api/src/abi_launchpad/jobs/rollup.py)
- Scheduler wiring: [`api/src/abi_launchpad/main.py`](../../api/src/abi_launchpad/main.py) (`_start_scheduler`)

## Related pages

- [`architecture.md`](architecture.md) — backend endpoints
- [`data-model.md`](data-model.md) — table positioning in the wider schema
- [`security-and-it.md`](security-and-it.md) — endpoint hardening
