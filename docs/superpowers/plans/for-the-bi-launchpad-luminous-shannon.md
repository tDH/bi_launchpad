# ABI Launchpad — close the Fabric-dependent gaps

## Context

Iter 1–3 shipped a complete UI and backend that runs end-to-end against a local SQLite DB, but four areas were deferred because the original developer machine had no access to the Aggreko Entra tenant or the Fabric REST API:

1. **Live Fabric REST sync** — `fabric/sync_catalog.py::fetch_fabric_catalog` is a `NotImplementedError` stub. The row-builder and DB writer are complete and unit-tested.
2. **Prod Fabric SQL connection** — `FABRIC_SQL_CONN` is wired through the codebase but `pyodbc` is commented out in `api/pyproject.toml` and migrations have never been run against a real SQL Server / Fabric SQL endpoint.
3. **Entra OBO → Fabric verification** — login flow uses Fabric scopes but no API endpoint actually calls Fabric REST, so the OBO path has never been exercised live.
4. **Nightly notebook scheduling** — `fabric/notebooks/sync_catalog.ipynb` exists but has no Fabric Data Pipeline schedule, secret bindings, or failure alerting.

The user is moving development to a machine with Aggreko Entra/Fabric access, so this plan is everything needed to close those gaps and graduate the app from "demoable on SQLite" to "running against the real tenant."

Living wiki pages should be updated alongside the code (per the project's wiki-as-spec convention).

---

## Pre-work on the new machine (one-time setup)

Before any code changes, the new dev machine needs:

- **Microsoft ODBC Driver 18 for SQL Server** installed (Windows: MSI; macOS: `brew tap microsoft/mssql-release && brew install msodbcsql18`; Linux: Microsoft's apt/yum repo).
- **Network reachability** to the target Fabric SQL endpoint (test with `sqlcmd -S <endpoint> -G -U <user>@<tenant> -P <pw>` or equivalent — Fabric SQL uses Entra auth, not SQL auth, in normal use).
- **Entra app registration values** in hand:
  - `tenant_id`, `client_id`, `client_secret`
  - Confirmed delegated permissions on the app: `User.Read` (Graph) plus the Fabric/Power BI scopes the team uses (typically `https://api.fabric.microsoft.com/.default` for Fabric REST, or `https://analysis.windows.net/powerbi/api/.default` if the team is still on the Power BI REST API surface — confirm with the platform team).
  - **Admin consent granted** for those scopes (no user-level grant possible for `.default`).
- **A confirmed list of approved workspace IDs** (the GUIDs that go into `domain_metadata` with `approved=1`).
- **Fabric workspace** where the sync notebook will live, with permissions to create a Data Pipeline.

Treat these as inputs, not deliverables — if any are missing, the corresponding step below blocks.

---

## Open decision before code (one question to resolve)

The plan currently assumes nightly sync runs as a **user (OBO)** because that's how `fabric/notebooks/sync_catalog.ipynb` is wired today (it pulls a `FABRIC_TOKEN` secret). For a scheduled nightly job that's not ideal — there's no logged-in user. The two clean options:

- **Service principal in the notebook** (recommended): the Fabric notebook authenticates as the app registration directly using `client_credentials` — no user in the loop, no OBO. Requires `Tenant.Read.All` (or the equivalent application permission) granted on the app registration with admin consent. The FastAPI backend continues to use OBO for live per-user calls (separate concern).
- **Keep OBO**: a designated service account user logs in once a year, the refresh token is stored in Key Vault. Fragile and creates an audit identity that confuses logs. Avoid unless the platform team has a hard rule against application permissions on Fabric.

Phase 1 below assumes service principal for the nightly sync. If the platform team forces OBO, swap the auth helper in step 1.3 only — the rest of the plan is unchanged.

---

## Phase 1 — Live Fabric REST sync

Implement `fetch_fabric_catalog` and supporting helpers so the nightly notebook produces a real catalog.

### 1.1 Confirm endpoint surface

The sync needs four pieces of data per workspace:

| What | Endpoint | Notes |
|---|---|---|
| List workspaces | `GET https://api.fabric.microsoft.com/v1/workspaces` | Filter to approved IDs client-side |
| List reports in a workspace | `GET https://api.fabric.microsoft.com/v1/workspaces/{id}/items?type=Report` | Paginated via `continuationToken` |
| List apps in a workspace | `GET https://api.powerbi.com/v1.0/myorg/groups/{id}/apps` | **Power BI REST**, not Fabric REST — Fabric REST does not yet expose Apps. Skip workspace if no app is published. |
| Latest refresh per dataset/semantic model | `GET https://api.powerbi.com/v1.0/myorg/groups/{id}/datasets/{ds}/refreshes?$top=1` | Map dataset → report via the report's `datasetId` |

**Action:** validate this list against the platform team before implementing. The `apps` and `refreshes` endpoints are the most likely to differ per tenant config. Update [`docs/wiki/architecture.md`](docs/wiki/architecture.md) "Request flow" diagram to name the two distinct REST hosts (`api.fabric.microsoft.com` and `api.powerbi.com`).

### 1.2 New module: `fabric/fabric_client.py`

Thin HTTP client wrapping the four endpoints. Pure functions, no global state.

- `list_workspaces(token) -> list[dict]`
- `list_reports(token, workspace_id) -> list[dict]` — handles `continuationToken` pagination internally
- `get_published_app(token, workspace_id) -> dict | None`
- `get_latest_refresh(token, workspace_id, dataset_id) -> dict | None`

Use `httpx.Client` (sync — the notebook is synchronous). Surface 429/5xx as exceptions with one retry on 429 honoring `Retry-After`. Don't build a generic retry framework — just one targeted retry where the API documents it.

### 1.3 New module: `fabric/auth.py`

Service-principal token acquisition for the notebook:

```python
def acquire_app_token(tenant_id: str, client_id: str, client_secret: str) -> str:
    app = msal.ConfidentialClientApplication(
        client_id, authority=f"https://login.microsoftonline.com/{tenant_id}",
        client_credential=client_secret,
    )
    # Request both surfaces — they share auth but different scope strings
    result = app.acquire_token_for_client(scopes=["https://api.fabric.microsoft.com/.default"])
    if "access_token" not in result:
        raise RuntimeError(f"token acquisition failed: {result.get('error_description')}")
    return result["access_token"]
```

Power BI REST accepts the Fabric token for read scenarios in most tenants. If the platform team confirms otherwise, acquire a second token for `https://analysis.windows.net/powerbi/api/.default` and pass it to the Power BI calls only.

### 1.4 Implement `fetch_fabric_catalog`

Replace the `NotImplementedError` in [`fabric/sync_catalog.py`](fabric/sync_catalog.py) with an orchestrator that calls `fabric_client` and shapes results into the dict shape `build_upsert_rows` already expects:

```python
{
  "workspaces": [
    {"id": "...", "name": "...", "app_id": "...", "app_url": "...",
     "reports": [{"id": "...", "name": "...", "report_url": "...",
                  "last_refresh_at": "...", "last_refresh_status": "..."}, ...]},
    ...
  ]
}
```

Skip workspaces with no app (already enforced in `build_upsert_rows`, but skipping early avoids per-report API calls). Map Power BI refresh statuses (`Completed`/`Failed`/`Disabled`/`Unknown`) onto the four-value enum the UI expects.

### 1.5 Tests

- `fabric/tests/test_fabric_client.py` — mock `httpx` with `respx`; verify pagination loop, 429 retry, error surfacing.
- Extend `fabric/tests/test_sync_catalog.py` — add a fixture-driven integration test that runs `fetch_fabric_catalog` against a fully mocked HTTP layer end-to-end.
- Keep `build_upsert_rows` unit tests as-is.

### 1.6 Live smoke test

On the new machine, with credentials in `.env`:

```bash
cd fabric
python -m abi_launchpad_fabric.smoke  # new tiny script that prints first 5 rows
```

Log the result. Don't write to the DB yet — only verify the REST → row pipeline.

**Critical files:** [`fabric/sync_catalog.py`](fabric/sync_catalog.py), new [`fabric/fabric_client.py`](fabric/fabric_client.py), new [`fabric/auth.py`](fabric/auth.py), [`fabric/tests/test_sync_catalog.py`](fabric/tests/test_sync_catalog.py).

---

## Phase 2 — Prod Fabric SQL connection

Get migrations and the running API to talk to the Fabric SQL endpoint.

### 2.1 Add the driver back to deps

In [`api/pyproject.toml`](api/pyproject.toml):

- Uncomment `pyodbc>=5.1`.
- Add `aioodbc>=0.5` (async wrapper used by SQLAlchemy's `mssql+aioodbc://` dialect).
- Keep `aiosqlite` in `[dev]` extras for tests.

### 2.2 Engine builder must branch on URL

Update [`api/src/abi_launchpad/db.py:11`](api/src/abi_launchpad/db.py:11) `get_engine`:

- If URL starts with `sqlite`, build as today.
- If URL starts with `mssql+aioodbc`, pass `pool_pre_ping=True`, `pool_recycle=300`, `connect_args={"timeout": 30}`. Fabric SQL drops idle connections aggressively; pre-ping avoids dead-connection 500s on the first request after idle.
- Reject anything else with a clear error rather than silently mis-configuring.

### 2.3 Connection-string format

`FABRIC_SQL_CONN` in `.env` should be a fully-formed SQLAlchemy URL, not a raw ODBC string. Document the canonical form in [`docs/wiki/running-locally.md`](docs/wiki/running-locally.md):

```
mssql+aioodbc://@<server>.datawarehouse.fabric.microsoft.com/<database>?driver=ODBC+Driver+18+for+SQL+Server&authentication=ActiveDirectoryInteractive
```

For headless backend, swap `ActiveDirectoryInteractive` → `ActiveDirectoryServicePrincipal` and pass `UID=<client_id>;PWD=<client_secret>` via `connect_args` rather than the URL.

### 2.4 Run migrations against Fabric SQL

```bash
cd api
alembic upgrade head
```

Watch for failures specific to SQL Server dialect:

- `sa.Uuid()` columns → expect `uniqueidentifier` (verify with `sp_columns`). Existing seed code stores UUIDs as 32-char hex strings without dashes — that's a SQLite-only artifact and **will fail on SQL Server**, which expects canonical UUID format.
- `sa.Boolean()` → `bit`. Should be transparent.
- `sa.DateTime()` → `datetime2`. Should be transparent.
- `sa.Text()` → `nvarchar(max)`. Confirmed.
- Indexes on UUID columns are fine but slightly slower than on `int` PKs — not a blocker at our scale.

If `Uuid` migration fails, the fix is to replace `sa.Uuid()` with the dialect-aware `sqlalchemy.dialects.mssql.UNIQUEIDENTIFIER` / `sqlalchemy.types.Uuid(as_uuid=True)` in a small follow-up migration. Do **not** edit shipped migrations — add a new one.

### 2.5 Fix UUID storage if needed

Audit places that build UUIDs as raw hex strings:

- `api/scripts/seed_dev_db.py` (dev-only — leave alone but note)
- Any router that builds raw SQL strings (none expected — repositories use the ORM, but verify)
- `fabric/sync_catalog.py::build_upsert_rows` already passes UUIDs as `str(UUID)` — that's the canonical 36-char form, so it's fine for SQL Server.

### 2.6 Smoke test the API against Fabric SQL

```bash
cd api && uvicorn abi_launchpad.main:app --reload
curl http://localhost:8000/api/catalog
```

Should return rows synced in Phase 1.6 (assuming you ran `upsert_catalog_sync` once manually with the smoke output) or empty if not yet populated. Either way, **must not 500.**

**Critical files:** [`api/pyproject.toml`](api/pyproject.toml), [`api/src/abi_launchpad/db.py`](api/src/abi_launchpad/db.py), [`docs/wiki/running-locally.md`](docs/wiki/running-locally.md). Possibly a new `0006_*.py` migration if UUID/dialect issues surface.

---

## Phase 3 — Entra OBO → Fabric verification (live)

The OBO code at [`api/src/abi_launchpad/auth/entra.py:20`](api/src/abi_launchpad/auth/entra.py:20) has never been exercised against Fabric. Add one endpoint that uses it so we can confirm the auth chain works.

### 3.1 New endpoint: `GET /api/fabric/whoami`

A trivial auth probe. Calls `GET https://api.fabric.microsoft.com/v1/users/me` (or whichever Fabric REST endpoint the platform team confirms returns the caller identity) using a fresh OBO token derived from the user's session.

Returns the user's Fabric-side identity. If 401, the OBO chain is broken; if 200, we know the entire BFF auth path works end-to-end.

This endpoint exists **only to validate the OBO path** — it's not consumed by the SPA. Mark it admin-only or gate it behind a feature flag so it doesn't ship to general users.

### 3.2 OBO token cache

`acquire_token_on_behalf_of` is currently called once at login and the result discarded. For the whoami probe we need to call it again per request. MSAL has a built-in token cache; bind it to the user's session so we don't hit Entra on every API call:

- Persist the MSAL `SerializableTokenCache` blob in the session store.
- Re-hydrate it on each request, attempt `acquire_token_silent` first, fall back to OBO if cache miss.

This is also the right time to document the cache lifetime: tokens last 60–90 minutes, refresh tokens up to 90 days. The session cookie already expires, so cache eviction is automatic.

### 3.3 Admin consent verification

Run the new endpoint as a real user. If it returns 403/AADSTS65001, the admin consent for the Fabric scope was not granted — fix on the Entra side, no code change needed. Document the consent URL pattern in [`docs/wiki/security-and-it.md`](docs/wiki/security-and-it.md).

### 3.4 Tests

- Unit: mock MSAL, verify the silent-cache-then-OBO order.
- Integration: skip on the test machine (no Entra), but add a `pytest.mark.live` marker so the test exists and can be run with `pytest -m live` on the new machine after env setup.

**Critical files:** new `api/src/abi_launchpad/routers/fabric_probe.py` (or extend an existing router), [`api/src/abi_launchpad/auth/entra.py`](api/src/abi_launchpad/auth/entra.py), [`api/src/abi_launchpad/auth/session.py`](api/src/abi_launchpad/auth/session.py) (wherever the session store is), `api/tests/test_obo.py` (new).

---

## Phase 4 — Notebook scheduling and operational hygiene

### 4.1 Update the notebook to use service-principal auth

Replace the `get_secret('FABRIC_TOKEN')` call in [`fabric/notebooks/sync_catalog.ipynb`](fabric/notebooks/sync_catalog.ipynb) with:

```python
from abi_launchpad_fabric.auth import acquire_app_token

TENANT = get_secret('FABRIC_TENANT_ID')
CLIENT = get_secret('FABRIC_CLIENT_ID')
SECRET = get_secret('FABRIC_CLIENT_SECRET')
TOKEN  = acquire_app_token(TENANT, CLIENT, SECRET)
```

### 4.2 Configure the Fabric Data Pipeline

This is portal work, not code:

- Create a Data Pipeline in the same workspace as the notebook.
- Add a single "Notebook" activity pointing at `sync_catalog.ipynb`.
- Schedule trigger: daily at 02:00 local time (after overnight Fabric model refreshes finish).
- On failure → email the BI ops distribution list.
- Bind secrets via the workspace's Key Vault connection.

Document the steps and the exact Key Vault secret names in a new wiki page **`docs/wiki/fabric-sync.md`** (currently the topic is split between `architecture.md` and the now-stale plan). The page should cover: what the sync does, where it runs, how to monitor it, how to re-run on demand.

### 4.3 Idempotency check

`upsert_catalog_sync` uses `DELETE` then `INSERT`. That's fine when the notebook succeeds, but if it fails halfway through `executemany` we end up with an empty catalog. Wrap the DELETE+INSERT in a single transaction (currently each statement is implicitly its own) — `pyodbc.connect(autocommit=False)` and one `cn.commit()` at the end. This is a small, real correctness issue worth fixing now that the sync is going live.

**Critical files:** [`fabric/sync_catalog.py`](fabric/sync_catalog.py) (transaction wrap), [`fabric/notebooks/sync_catalog.ipynb`](fabric/notebooks/sync_catalog.ipynb) (auth swap), new [`docs/wiki/fabric-sync.md`](docs/wiki/fabric-sync.md).

---

## Phase 5 — Wiki updates

Once Phases 1–4 land and verify, update living docs to match reality:

| File | Change |
|---|---|
| [`docs/wiki/architecture.md`](docs/wiki/architecture.md) | Update "Request flow" to show OBO is now exercised live; name the two REST hosts; update "Implementation pointers" with new module paths. |
| [`docs/wiki/data-model.md`](docs/wiki/data-model.md) | Add "Storage backend" note: tables now live in Fabric SQL; UUID format is canonical 36-char (SQL Server `uniqueidentifier`). |
| [`docs/wiki/security-and-it.md`](docs/wiki/security-and-it.md) | Add the confirmed list of granted Entra permissions; note service-principal usage for nightly sync; document the admin-consent URL. |
| [`docs/wiki/running-locally.md`](docs/wiki/running-locally.md) | Add the new `FABRIC_*` env vars; document the SQL Server connection string format; explain the optional ODBC driver install. |
| **New** [`docs/wiki/fabric-sync.md`](docs/wiki/fabric-sync.md) | Full lifecycle of the nightly job: schedule, secrets, monitoring, manual re-run, troubleshooting. |
| **New** [`docs/wiki/decisions/2026-05-XX-sync-auth.md`](docs/wiki/decisions/2026-05-XX-sync-auth.md) | ADR recording the service-principal vs. OBO choice for the nightly sync. |

Update [`CLAUDE.md`](CLAUDE.md) only if the env-var or run-locally instructions change in a way devs need at-a-glance.

---

## Phase 6 — End-to-end verification

After everything is wired:

1. **Fabric sync** — manually trigger the Data Pipeline. Confirm `catalog_sync` row count matches expected approved-workspace report count. Confirm `last_refresh_at` and `last_refresh_status` are populated.
2. **API against prod DB** — `curl /api/catalog` returns the synced rows. `curl /api/domain/<workspace_id>` returns reports + lineage.
3. **Auth chain** — log in via SSO on the new machine, hit `/api/fabric/whoami`, confirm 200.
4. **UI smoke** — load the SPA, verify home page renders the real catalog, click into a domain page, confirm refresh status pills show real timestamps (not seed data).
5. **Backend tests** — `cd api && pytest` still green (SQLite path untouched).
6. **Fabric tests** — `cd fabric && pytest` green including new `test_fabric_client.py`.

If any step fails, fix at the layer where it broke before moving on. Don't paper over with a try/except.

---

## Out of scope for this plan

- Service principal vs. user OBO for the **API** (the API stays on user OBO — only the nightly sync uses SP).
- SharePoint / Graph integration for the Document Catalog (that's a separate iter, columns are reserved in `domain_metadata` but not used).
- CI/CD for the Fabric notebook (Fabric Data Pipelines have their own deploy story; out of scope until iter 4).
- Production observability (App Insights, log shipping). The Fabric Data Pipeline failure email is the minimum viable monitoring; richer telemetry comes later.
