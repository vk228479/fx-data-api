"""create the gbpusd_1min table

One row per minute of GBP/USD: the bid and ask candles for that minute. ts is the START of the minute, in UTC.

Revision ID: 0001
Revises:
Create Date: 2026-11-28
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def price() -> sa.Numeric:
    return sa.Numeric(10, 5)  # exact decimals, 5 after the point (1.32150)


def upgrade() -> None:
    op.create_table(
        "gbpusd_1min",
        sa.Column("ts", sa.DateTime(timezone=True), primary_key=True),  # primary key: unique and indexed
        *(sa.Column(f"{side}_{part}", price(), nullable=False)
          for side in ("bid", "ask") for part in ("open", "high", "low", "close")),
        sa.Column("volume", sa.REAL),  # Dukascopy tick volume for the minute
        comment="GBP/USD 1-minute bid/ask candles, ts = minute start (UTC)",
    )


def downgrade() -> None:
    op.drop_table("gbpusd_1min")
