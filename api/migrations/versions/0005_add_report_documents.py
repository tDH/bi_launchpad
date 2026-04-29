"""add report_documents and sharepoint_folder_id columns

Revision ID: a1b2c3d4e5f6
Revises: 8d4e1f7a2c90
Create Date: 2026-04-28 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = '8d4e1f7a2c90'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'domain_metadata',
        sa.Column('sharepoint_folder_id', sa.String(length=255), nullable=True),
    )
    op.add_column(
        'report_metadata',
        sa.Column('sharepoint_folder_id', sa.String(length=255), nullable=True),
    )

    op.create_table(
        'report_documents',
        sa.Column('doc_id', sa.Uuid(), nullable=False),
        sa.Column('report_id', sa.Uuid(), nullable=False),
        sa.Column('document_name', sa.String(length=512), nullable=False),
        sa.Column('sharepoint_url', sa.String(length=2048), nullable=False),
        sa.Column('doc_type', sa.String(length=16), nullable=False),
        sa.Column('modified_at', sa.DateTime(), nullable=False),
        sa.Column('synced_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['report_id'], ['catalog_sync.report_id']),
        sa.PrimaryKeyConstraint('doc_id'),
        sa.UniqueConstraint('report_id', 'sharepoint_url', name='uq_doc_report_url'),
    )
    op.create_index(
        'ix_report_documents_report_id', 'report_documents', ['report_id']
    )
    op.create_index(
        'ix_report_documents_modified_at', 'report_documents', ['modified_at']
    )


def downgrade() -> None:
    op.drop_index('ix_report_documents_modified_at', table_name='report_documents')
    op.drop_index('ix_report_documents_report_id', table_name='report_documents')
    op.drop_table('report_documents')
    op.drop_column('report_metadata', 'sharepoint_folder_id')
    op.drop_column('domain_metadata', 'sharepoint_folder_id')
