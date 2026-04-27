# Running ABI Launchpad locally

**Purpose:** local-dev quickstart.
**Status:** shipped.
**Last reviewed:** 2026-04-27.

## Prereqs

- Python 3.12 with `venv` available (install via `uv python install 3.12` if needed)
- Node 20+, `npm`
- An `.env` file in `api/` populated from the required fields in [`api/src/abi_launchpad/settings.py`](../../api/src/abi_launchpad/settings.py) (Entra app, Fabric SQL conn, etc.)
- Local SQLite is used for tests; prod uses the Fabric SQL endpoint

## First run

```bash
cd api
python3.12 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -e ".[dev]"
cd ../web && npm install
```

## Run both servers

```bash
./scripts/dev.sh
```

Visit http://localhost:5173. The Vite dev server proxies `/api/*` to http://localhost:8000.

## Tests

```bash
( cd api && .venv/bin/pytest )
( cd web && npm test )
( cd fabric && .venv/bin/pytest )
```

## Run Alembic migrations (once, against your Fabric SQL endpoint)

```bash
cd api
FABRIC_SQL_CONN="<your-odbc-connection-string>" .venv/bin/alembic upgrade head
```

## Manual smoke checklist

With `.env` populated and migrations applied:

1. Hit `/`. Expect a redirect to Entra. Sign in.
2. After redirect home, expect:
   - Search input, top-10 row (empty on first run), catalog list populated from `catalog_sync`.
3. Click any catalog row. Expect to land on `/domain/<id>?from=<report_id>`. Confirm the matching row is tinted yellow and scrolled into view.
4. Click a report-name link in the domain page. Expect a 302 to Power BI; a `launch_click` row appears in `log_events_daily`.
5. Test the rollup manually:

```bash
cd api && .venv/bin/python -c "
import asyncio
from abi_launchpad.main import _run_rollup_now
asyncio.run(_run_rollup_now())
"
```

Confirm `log_events_daily` is empty and `log_events_archive` has rows.

## Related pages

- [`architecture.md`](architecture.md) — full stack overview
- [`security-and-it.md`](security-and-it.md) — prod security checklist
