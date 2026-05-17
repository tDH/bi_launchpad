"""One-time script: populate domain_metadata.app_id from Power BI REST API.

Two modes:

  1. --from-file <path>   Load apps from a local JSON file (no auth required).
                          The file must be the raw GET /apps response body, e.g.:
                              {"value": [{"id": "...", "workspaceId": "...", ...}]}

  2. (default)            Live call via MSAL device-code flow.
                          Requires "Allow public client flows" enabled on the
                          Entra app registration.

Run once; the app_id then lives in the table permanently and is read by the
nightly sync to build correct app deep-link URLs.

Usage (from api/):
    python scripts/seed_app_ids.py --from-file path\\to\\apps.json
    python scripts/seed_app_ids.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

# Load .env from repo root (two levels above this file: api/scripts/ → api/ → repo root).
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent.parent / ".env")

import httpx
import msal
import pyodbc  # type: ignore[import]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _build_pyodbc_conn(sqlalchemy_url: str) -> str:
    """Convert a SQLAlchemy mssql+aioodbc:// URL to a pyodbc connection string."""
    # Swap scheme so urlparse can parse user/pass/host correctly.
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


def get_user_token(tenant_id: str, client_id: str) -> str:
    """Acquire a Power BI delegated token via MSAL device-code flow."""
    app = msal.PublicClientApplication(
        client_id=client_id,
        authority=f"https://login.microsoftonline.com/{tenant_id}",
    )
    scopes = ["https://analysis.windows.net/powerbi/api/App.Read.All"]
    flow = app.initiate_device_flow(scopes=scopes)
    if "message" not in flow:
        raise RuntimeError(f"Device flow initiation failed: {flow}")
    print(flow["message"])
    result = app.acquire_token_by_device_flow(flow)
    if "access_token" not in result:
        raise RuntimeError(f"Auth failed: {result.get('error_description', result)}")
    return result["access_token"]


def fetch_apps(token: str) -> list[dict]:
    """GET /v1.0/myorg/apps — all Power BI Apps the authenticated user can see."""
    resp = httpx.get(
        "https://api.powerbi.com/v1.0/myorg/apps",
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json().get("value", [])


def update_app_ids(apps: list[dict], pyodbc_conn: str) -> None:
    """Match apps by workspaceId and write app_id into domain_metadata."""
    matched = [
        (a["id"], a["workspaceId"], a.get("name", ""))
        for a in apps
        if a.get("workspaceId") and a.get("id")
    ]

    print(f"\nFound {len(apps)} app(s), {len(matched)} have workspaceId.\n")

    updated = 0
    with pyodbc.connect(pyodbc_conn, autocommit=False) as cn:
        cur = cn.cursor()
        for app_id, workspace_id, name in matched:
            cur.execute(
                "UPDATE domain_metadata SET app_id = ? WHERE workspace_id = ?",
                (app_id, workspace_id),
            )
            count = cur.rowcount
            if count > 0:
                print(f"  ✓  {name!r:<40}  workspace={workspace_id}  app_id={app_id}")
                updated += count
            else:
                print(f"  -  {name!r:<40}  workspace={workspace_id}  (not in domain_metadata, skipped)")
        cn.commit()

    print(f"\n{updated} row(s) updated in domain_metadata.")
    if updated == 0:
        print(
            "\nTip: if 0 rows updated but you expected matches, check that the workspace IDs\n"
            "in domain_metadata match the workspaceId values above (case-insensitive UUID)."
        )


def load_apps_from_file(path: str) -> list[dict]:
    """Load the apps list from a local JSON file.

    Accepts either the full GET /apps response body:
        {"value": [...]}
    or a bare list:
        [{"id": "...", "workspaceId": "...", ...}]
    """
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "value" in data:
        return data["value"]
    raise ValueError(
        f"Unrecognised JSON shape in {path!r}. "
        "Expected {\"value\": [...]} or a bare list."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed domain_metadata.app_id")
    parser.add_argument(
        "--from-file",
        metavar="PATH",
        help="Path to a JSON file containing the GET /apps response body.",
    )
    args = parser.parse_args()

    sql_url = os.environ.get("FABRIC_SQL_CONN", "")
    if not sql_url:
        print("ERROR: FABRIC_SQL_CONN must be set in .env")
        sys.exit(1)

    pyodbc_conn = _build_pyodbc_conn(sql_url)

    if args.from_file:
        print(f"Loading apps from {args.from_file} ...")
        apps = load_apps_from_file(args.from_file)
    else:
        tenant_id = os.environ.get("TENANT_ID", "")
        client_id = os.environ.get("CLIENT_ID", "")
        if not all([tenant_id, client_id]):
            print("ERROR: TENANT_ID and CLIENT_ID must be set in .env")
            sys.exit(1)
        print("Authenticating with Power BI REST API (device-code flow)...")
        token = get_user_token(tenant_id, client_id)
        print("\nFetching published apps...")
        apps = fetch_apps(token)

    update_app_ids(apps, pyodbc_conn)


if __name__ == "__main__":
    main()
