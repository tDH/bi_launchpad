"""Run the full nightly catalog sync locally.

Reads env vars from the repo root .env, acquires an SP token, fetches
the Fabric catalog, loads app_ids from domain_metadata, builds rows,
and upserts to catalog_sync.

Usage (from repo root):
    C:\Repos\bi_launchpad\api\.venv\Scripts\python.exe C:\Repos\bi_launchpad\fabric\run_sync.py
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse
from uuid import UUID

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")

from auth import acquire_app_token
from sync_catalog import build_upsert_rows, fetch_fabric_catalog, load_app_ids, upsert_catalog_sync


def _build_pyodbc_conn(sqlalchemy_url: str) -> str:
    plain = sqlalchemy_url.replace("mssql+aioodbc://", "http://")
    parsed = urlparse(plain)
    uid = unquote(parsed.username or "")
    pwd = unquote(parsed.password or "")
    server = parsed.hostname or ""
    database = (parsed.path or "").lstrip("/")
    return (
        f"Driver={{ODBC Driver 18 for SQL Server}};"
        f"Server={server};Database={database};"
        f"UID={uid};PWD={pwd};"
        f"Authentication=ActiveDirectoryServicePrincipal"
    )


def main() -> None:
    tenant_id = os.environ.get("FABRIC_TENANT_ID", "")
    client_id = os.environ.get("FABRIC_CLIENT_ID", "")
    client_secret = os.environ.get("FABRIC_CLIENT_SECRET", "")
    approved_ids_raw = os.environ.get("FABRIC_APPROVED_WORKSPACE_IDS", "")
    sql_url = os.environ.get("FABRIC_SQL_CONN", "")

    missing = [k for k, v in [
        ("FABRIC_TENANT_ID", tenant_id),
        ("FABRIC_CLIENT_ID", client_id),
        ("FABRIC_CLIENT_SECRET", client_secret),
        ("FABRIC_SQL_CONN", sql_url),
    ] if not v]
    if missing:
        print(f"ERROR: missing required env vars: {', '.join(missing)}", file=sys.stderr)
        sys.exit(1)

    approved: set[UUID] = set()
    for raw in approved_ids_raw.split(","):
        raw = raw.strip()
        if raw:
            try:
                approved.add(UUID(raw))
            except ValueError:
                print(f"WARNING: skipping invalid workspace UUID {raw!r}", file=sys.stderr)

    pyodbc_conn = _build_pyodbc_conn(sql_url)

    print("Step 1/4  Acquiring service-principal token...")
    token = acquire_app_token(tenant_id, client_id, client_secret)
    print("          Token acquired.")

    print("Step 2/4  Loading app_ids from domain_metadata...")
    app_ids = load_app_ids(pyodbc_conn)
    print(f"          {len(app_ids)} workspace(s) have a known app_id.")

    print("Step 3/4  Fetching catalog from Fabric REST API...")
    catalog = fetch_fabric_catalog(token, app_ids=app_ids)
    rows = build_upsert_rows(catalog, approved, now=datetime.now(timezone.utc))
    print(f"          {len(rows)} report row(s) ready to upsert.")

    print("Step 4/4  Upserting into catalog_sync...")
    upsert_catalog_sync(rows, pyodbc_conn)
    print(f"          Done — {len(rows)} row(s) written.")


if __name__ == "__main__":
    main()
