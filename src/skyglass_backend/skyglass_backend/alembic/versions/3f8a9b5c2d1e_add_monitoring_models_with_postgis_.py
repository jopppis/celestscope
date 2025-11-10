"""Add monitoring models with PostGIS support.

Revision ID: 3f8a9b5c2d1e
Revises: 210fdedb865b
Create Date: 2025-11-10 06:42:00.000000

"""

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op
from geoalchemy2 import Geometry
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "3f8a9b5c2d1e"
down_revision = "210fdedb865b"
branch_labels = None
depends_on = None


def upgrade():
    # Create monitoring_types table
    op.create_table(
        "monitoring_types",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            default=sa.text("uuid_generate_v4()"),
            primary_key=True,
        ),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index(
        op.f("ix_monitoring_types_name"), "monitoring_types", ["name"], unique=True
    )

    # Create monitorings table
    op.create_table(
        "monitorings",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            default=sa.text("uuid_generate_v4()"),
            primary_key=True,
        ),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("monitoring_type_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.String(length=1000), nullable=True),
        sa.Column("extra_info", sa.String(length=2000), nullable=True),
        sa.Column("active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["user.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["monitoring_type_id"],
            ["monitoring_types.id"],
        ),
    )
    op.create_index(
        op.f("ix_monitorings_user_id"), "monitorings", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_monitorings_monitoring_type_id"),
        "monitorings",
        ["monitoring_type_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_monitorings_active"), "monitorings", ["active"], unique=False
    )

    # Create trigger on monitorings table for updated_at
    op.execute("""
        CREATE TRIGGER update_monitorings_updated_at
            BEFORE UPDATE ON monitorings
            FOR EACH ROW
            EXECUTE FUNCTION update_updated_at_column();
    """)

    # Create monitoring_aois table with PostGIS geometry
    op.create_table(
        "monitoring_aois",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            nullable=False,
            default=sa.text("uuid_generate_v4()"),
            primary_key=True,
        ),
        sa.Column("monitoring_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("geometry", Geometry(geometry_type="GEOMETRY", srid=4326), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(
            ["monitoring_id"],
            ["monitorings.id"],
            ondelete="CASCADE",
        ),
    )
    op.create_index(
        op.f("ix_monitoring_aois_monitoring_id"),
        "monitoring_aois",
        ["monitoring_id"],
        unique=False,
    )

    # Create spatial index on geometry column
    op.execute(
        "CREATE INDEX idx_monitoring_aois_geometry ON monitoring_aois USING GIST (geometry)"
    )


def downgrade():
    # Drop spatial index
    op.execute("DROP INDEX IF EXISTS idx_monitoring_aois_geometry")

    # Drop tables in reverse order
    op.drop_index(op.f("ix_monitoring_aois_monitoring_id"), table_name="monitoring_aois")
    op.drop_table("monitoring_aois")

    # Drop trigger
    op.execute('DROP TRIGGER IF EXISTS update_monitorings_updated_at ON monitorings')

    # Drop monitorings indexes and table
    op.drop_index(op.f("ix_monitorings_active"), table_name="monitorings")
    op.drop_index(op.f("ix_monitorings_monitoring_type_id"), table_name="monitorings")
    op.drop_index(op.f("ix_monitorings_user_id"), table_name="monitorings")
    op.drop_table("monitorings")

    # Drop monitoring_types indexes and table
    op.drop_index(op.f("ix_monitoring_types_name"), table_name="monitoring_types")
    op.drop_table("monitoring_types")
