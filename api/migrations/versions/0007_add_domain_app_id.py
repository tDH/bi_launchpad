"""Add app_id to domain_metadata.

Stores the published Power BI App ID per approved workspace.
Populated once by api/scripts/seed_app_ids.py; thereafter lives in the table.
The nightly sync reads this column to build correct app deep-link URLs.

Revision ID: c3d4e5f6a7b8
Revises: f7a3b9c2d1e0
Create Date: 2026-05-17 00:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, Sequence[str], None] = "f7a3b9c2d1e0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "domain_metadata",
        sa.Column("app_id", sa.String(255), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("domain_metadata", "app_id")
