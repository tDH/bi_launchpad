"""add certification_status to report_metadata

Revision ID: 8d4e1f7a2c90
Revises: 3c7f2a91e4d5
Create Date: 2026-04-27 22:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '8d4e1f7a2c90'
down_revision: Union[str, Sequence[str], None] = '3c7f2a91e4d5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'report_metadata',
        sa.Column('certification_status', sa.String(length=64), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('report_metadata', 'certification_status')
