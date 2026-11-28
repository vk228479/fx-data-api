"""add a source column: where each price came from

Existing rows get 'dukascopy' (the default), so no data is lost and no existing query breaks.

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-28
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "gbpusd_1min",
        sa.Column("source", sa.Text, nullable=False, server_default="dukascopy"),
    )


def downgrade() -> None:
    op.drop_column("gbpusd_1min", "source")
