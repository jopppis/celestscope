"""Add image model for satellite imagery.

Revision ID: 4a5b6c7d8e9f
Revises: 151d41d3528b
Create Date: 2025-11-10 22:23:00.000000

"""

import sqlalchemy as sa
from alembic import op
from geoalchemy2 import Geometry

# revision identifiers, used by Alembic.
revision = "4a5b6c7d8e9f"
down_revision = "151d41d3528b"
branch_labels = None
depends_on = None


def upgrade():
    # Create images table
    op.create_table(
        "images",
        sa.Column(
            "id",
            sa.Uuid(),
            nullable=False,
            default=sa.text("uuid_generate_v4()"),
            primary_key=True,
        ),
        sa.Column("product_id", sa.String(length=255), nullable=False),
        sa.Column("acquisition_date", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cloud_cover", sa.Float(), nullable=False),
        sa.Column("snow_cover", sa.Float(), nullable=True),
        sa.Column(
            "geometry",
            Geometry(geometry_type="GEOMETRY", srid=4326, from_text="ST_GeomFromEWKT"),
            nullable=False,
        ),
        sa.Column("download_url", sa.String(length=1000), nullable=False),
        sa.Column(
            "downloaded", sa.Boolean(), nullable=False, server_default="false"
        ),
        sa.Column("processed", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("processing_baseline", sa.String(length=50), nullable=True),
        sa.Column("relative_orbit_number", sa.Integer(), nullable=True),
        sa.Column("satellite_platform", sa.String(length=50), nullable=True),
        sa.Column("instrument", sa.String(length=50), nullable=True),
        sa.Column("tile_id", sa.String(length=10), nullable=True),
        sa.Column("data_coverage", sa.Float(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )

    # Create indexes
    op.create_index(
        op.f("ix_images_product_id"), "images", ["product_id"], unique=True
    )
    op.create_index(
        op.f("ix_images_acquisition_date"), "images", ["acquisition_date"], unique=False
    )
    op.create_index(
        op.f("ix_images_downloaded"), "images", ["downloaded"], unique=False
    )
    op.create_index(
        op.f("ix_images_processed"), "images", ["processed"], unique=False
    )
    op.create_index(op.f("ix_images_tile_id"), "images", ["tile_id"], unique=False)
    op.create_index(
        op.f("ix_images_cloud_cover"), "images", ["cloud_cover"], unique=False
    )
    op.create_index(
        op.f("ix_images_snow_cover"), "images", ["snow_cover"], unique=False
    )

    # Create spatial index on geometry column
    op.execute(
        "CREATE INDEX idx_images_geometry ON images USING GIST (geometry);"
    )

    # Add check constraint for cloud_cover (0-100)
    op.create_check_constraint(
        "check_images_cloud_cover_range",
        "images",
        "cloud_cover >= 0 AND cloud_cover <= 100",
    )

    # Add check constraint for data_coverage (0-100 or NULL)
    op.create_check_constraint(
        "check_images_data_coverage_range",
        "images",
        "data_coverage IS NULL OR (data_coverage >= 0 AND data_coverage <= 100)",
    )

    # Add check constraint for snow_cover (0-100 or NULL)
    op.create_check_constraint(
        "check_images_snow_cover_range",
        "images",
        "snow_cover IS NULL OR (snow_cover >= 0 AND snow_cover <= 100)",
    )


def downgrade():
    # Drop check constraints
    op.drop_constraint("check_images_snow_cover_range", "images", type_="check")
    op.drop_constraint("check_images_data_coverage_range", "images", type_="check")
    op.drop_constraint("check_images_cloud_cover_range", "images", type_="check")

    # Drop spatial index
    op.execute("DROP INDEX IF EXISTS idx_images_geometry")

    # Drop indexes
    op.drop_index(op.f("ix_images_snow_cover"), table_name="images")
    op.drop_index(op.f("ix_images_cloud_cover"), table_name="images")
    op.drop_index(op.f("ix_images_tile_id"), table_name="images")
    op.drop_index(op.f("ix_images_processed"), table_name="images")
    op.drop_index(op.f("ix_images_downloaded"), table_name="images")
    op.drop_index(op.f("ix_images_acquisition_date"), table_name="images")
    op.drop_index(op.f("ix_images_product_id"), table_name="images")

    # Drop table
    op.drop_table("images")
