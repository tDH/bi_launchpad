"""add mdp status log

Revision ID: 3c7f2a91e4d5
Revises: e95c4e4fafbe
Create Date: 2026-04-27 21:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '3c7f2a91e4d5'
down_revision: Union[str, Sequence[str], None] = 'e95c4e4fafbe'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mdp_status_log',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('session_name', sa.String(length=255), nullable=False),
        sa.Column('session_status', sa.String(length=32), nullable=False),
        sa.Column('is_operational', sa.Boolean(), nullable=False),
        sa.Column('built_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_mdp_status_log_built_at', 'mdp_status_log', ['built_at'])


def downgrade() -> None:
    op.drop_index('ix_mdp_status_log_built_at', table_name='mdp_status_log')
    op.drop_table('mdp_status_log')
