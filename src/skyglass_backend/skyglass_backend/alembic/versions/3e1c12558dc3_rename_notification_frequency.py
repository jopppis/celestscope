"""Rename notification frequency.

Revision ID: 3e1c12558dc3
Revises: f6a21aaf790b
Create Date: 2026-01-15 11:49:57.086402

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "3e1c12558dc3"
down_revision = "f6a21aaf790b"
branch_labels = None
depends_on = None


def upgrade():
    # Rename the enum type in PostgreSQL
    op.execute("ALTER TYPE notificationfrequency RENAME TO emailnotificationfrequency")

    # Rename the columns
    op.alter_column(
        "monitorings",
        "notification_frequency",
        new_column_name="email_notification_frequency",
    )
    op.alter_column(
        "users",
        "notification_frequency",
        new_column_name="email_notification_frequency",
    )


def downgrade():
    # Rename columns back
    op.alter_column(
        "monitorings",
        "email_notification_frequency",
        new_column_name="notification_frequency",
    )
    op.alter_column(
        "users",
        "email_notification_frequency",
        new_column_name="notification_frequency",
    )

    # Rename enum type back
    op.execute("ALTER TYPE emailnotificationfrequency RENAME TO notificationfrequency")
