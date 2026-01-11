"""Add scheduled_send_at to notifications.

Revision ID: a7d8e9f0b1c2
Revises: 155912e29094
Create Date: 2026-01-11 12:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

revision = "a7d8e9f0b1c2"
down_revision = "155912e29094"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "notifications",
        sa.Column("scheduled_send_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_notifications_scheduled_send_at",
        "notifications",
        ["scheduled_send_at"],
    )


def downgrade():
    op.drop_index("ix_notifications_scheduled_send_at", "notifications")
    op.drop_column("notifications", "scheduled_send_at")
