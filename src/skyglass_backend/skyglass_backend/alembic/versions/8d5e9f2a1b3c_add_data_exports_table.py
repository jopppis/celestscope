"""Add data_exports table for GDPR audit trail.

Revision ID: 8d5e9f2a1b3c
Revises: 4b16ca5f43a0
Create Date: 2025-01-25 12:00:00.000000

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "8d5e9f2a1b3c"
down_revision = "4b16ca5f43a0"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "data_exports",
        sa.Column(
            "id",
            sa.Uuid(),
            nullable=False,
            default=sa.text("uuid_generate_v4()"),
            primary_key=True,
        ),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "export_type",
            sa.Enum("USER_FULL", "MONITORING", name="exporttype"),
            nullable=False,
        ),
        sa.Column("monitoring_id", sa.Uuid(), nullable=True),
        sa.Column("monitorings_count", sa.Integer(), nullable=False),
        sa.Column("aois_count", sa.Integer(), nullable=False),
        sa.Column("scenes_count", sa.Integer(), nullable=False),
        sa.Column("interpretations_count", sa.Integer(), nullable=False),
        sa.Column("notifications_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            ondelete="CASCADE",
        ),
    )
    op.create_index(
        op.f("ix_data_exports_export_type"),
        "data_exports",
        ["export_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_data_exports_monitoring_id"),
        "data_exports",
        ["monitoring_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_data_exports_user_id"), "data_exports", ["user_id"], unique=False
    )


def downgrade():
    op.drop_index(op.f("ix_data_exports_user_id"), table_name="data_exports")
    op.drop_index(op.f("ix_data_exports_monitoring_id"), table_name="data_exports")
    op.drop_index(op.f("ix_data_exports_export_type"), table_name="data_exports")
    op.drop_table("data_exports")
    sa.Enum(name="exporttype").drop(op.get_bind(), checkfirst=True)
