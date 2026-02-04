"""Convert monitoring type to enum.

Revision ID: e969e03868bf
Revises: e6caf7086c36
Create Date: 2025-11-22 07:32:49.918008

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "e969e03868bf"
down_revision = "e6caf7086c36"
branch_labels = None
depends_on = None


def upgrade():
    # Create the enum type
    monitoring_type_enum = sa.Enum(
        "NATURAL_LANGUAGE",
        "SNOW_DETECTION",
        "WILDFIRE_DETECTION",
        "DEFORESTATION_DETECTION",
        "MILITARY_BUILDUP_DETECTION",
        name="monitoringtype",
    )
    monitoring_type_enum.create(op.get_bind())

    # Add new monitoring_type column as nullable first
    op.add_column(
        "monitorings",
        sa.Column(
            "monitoring_type",
            monitoring_type_enum,
            nullable=False,
        ),
    )

    op.create_index(
        op.f("ix_monitorings_monitoring_type"),
        "monitorings",
        ["monitoring_type"],
        unique=False,
    )

    # Drop old column and constraints
    op.drop_index(op.f("ix_monitorings_monitoring_type_id"), table_name="monitorings")
    op.drop_constraint(
        op.f("monitorings_monitoring_type_id_fkey"), "monitorings", type_="foreignkey"
    )
    op.drop_column("monitorings", "monitoring_type_id")


def downgrade():
    # Add back the old column
    op.add_column(
        "monitorings",
        sa.Column("monitoring_type_id", sa.UUID(), autoincrement=False, nullable=True),
    )

    # Recreate foreign key and index
    op.create_foreign_key(
        op.f("monitorings_monitoring_type_id_fkey"),
        "monitorings",
        "monitoring_types",
        ["monitoring_type_id"],
        ["id"],
        ondelete="RESTRICT",
    )
    op.create_index(
        op.f("ix_monitorings_monitoring_type_id"),
        "monitorings",
        ["monitoring_type_id"],
        unique=False,
    )

    # Drop new column and index
    op.drop_index(op.f("ix_monitorings_monitoring_type"), table_name="monitorings")
    op.drop_column("monitorings", "monitoring_type")

    # Drop the enum type
    sa.Enum(name="monitoringtype").drop(op.get_bind())
