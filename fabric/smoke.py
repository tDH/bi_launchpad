"""Manual smoke test for the Fabric REST → row pipeline.

Run on a machine with real Entra credentials in environment variables.
Does NOT write to the database — prints the first 5 rows only.

Usage:
    cd fabric
    python smoke.py
    # or via module invocation:
    python -m smoke

Required environment variables:
    FABRIC_TENANT_ID
    FABRIC_CLIENT_ID
    FABRIC_CLIENT_SECRET
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from uuid import UUID

from auth import acquire_app_token
from sync_catalog import build_upsert_rows, fetch_fabric_catalog


def main() -> None:
    tenant_id = os.environ.get("FABRIC_TENANT_ID", "")
    client_id = os.environ.get("FABRIC_CLIENT_ID", "")
    client_secret = os.environ.get("FABRIC_CLIENT_SECRET", "")
    approved_ids_raw = os.environ.get("FABRIC_APPROVED_WORKSPACE_IDS", "")

    missing = [k for k, v in [
        ("FABRIC_TENANT_ID", tenant_id),
        ("FABRIC_CLIENT_ID", client_id),
        ("FABRIC_CLIENT_SECRET", client_secret),
    ] if not v]
    if missing:
        print(f"ERROR: missing required env vars: {', '.join(missing)}", file=sys.stderr)
        sys.exit(1)

    # Parse optional comma-separated approved workspace IDs.
    approved: set[UUID] = set()
    if approved_ids_raw:
        for raw in approved_ids_raw.split(","):
            raw = raw.strip()
            if raw:
                try:
                    approved.add(UUID(raw))
                except ValueError:
                    print(f"WARNING: skipping invalid UUID {raw!r}", file=sys.stderr)

    print("Acquiring service-principal token...")
    token = acquire_app_token(tenant_id, client_id, client_secret)
    print("Token acquired.")

    print("Fetching catalog from Fabric REST API...")
    catalog = fetch_fabric_catalog(token)

    workspace_count = len(catalog.get("workspaces", []))
    print(f"Raw workspaces returned: {workspace_count}")

    if approved:
        rows = build_upsert_rows(catalog, approved, now=datetime.now(timezone.utc))
        print(f"Rows after approved-workspace filter: {len(rows)}")
    else:
        # Without a filter, show raw workspace/report summary only.
        rows = []
        for ws in catalog.get("workspaces", []):
            for rpt in ws.get("reports", []):
                rows.append({
                    "workspace_name": ws.get("name", ""),
                    "report_name": rpt.get("name", ""),
                    "last_refresh_status": rpt.get("last_refresh_status", ""),
                    "last_refresh_at": rpt.get("last_refresh_at", ""),
                })
        print(f"Total reports (no approval filter): {len(rows)}")

    print("\n--- First 5 rows ---")
    for row in rows[:5]:
        print(json.dumps(row, default=str, indent=2))


if __name__ == "__main__":
    main()
