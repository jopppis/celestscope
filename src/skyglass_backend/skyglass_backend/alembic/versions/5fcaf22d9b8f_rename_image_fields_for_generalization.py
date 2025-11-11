"""Rename image fields for generalization.

Revision ID: 5fcaf22d9b8f
Revises: 4a5b6c7d8e9f
Create Date: 2025-11-11 22:16:17.046648

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "5fcaf22d9b8f"
down_revision = "4a5b6c7d8e9f"
branch_labels = None
depends_on = None


def upgrade():
    # Rename columns
    op.alter_column(
        "images", "acquisition_date", new_column_name="acquisition_datetime"
    )
    op.alter_column("images", "download_url", new_column_name="url")
    op.alter_column("images", "downloaded", new_column_name="stored")
    op.alter_column(
        "images", "processing_baseline", new_column_name="processing_version"
    )

    # Make cloud_cover nullable (it was NOT NULL before)
    op.alter_column("images", "cloud_cover", nullable=True)

    # Drop old indexes and recreate with new column names where applicable
    op.drop_index("ix_images_acquisition_date", table_name="images")
    op.create_index(
        op.f("ix_images_acquisition_datetime"),
        "images",
        ["acquisition_datetime"],
        unique=False,
    )

    # Drop indexes that are no longer needed in the new model
    op.drop_index("ix_images_downloaded", table_name="images")
    op.drop_index("ix_images_cloud_cover", table_name="images")
    op.drop_index("ix_images_snow_cover", table_name="images")


def downgrade():
    # Recreate old indexes
    op.create_index(
        op.f("ix_images_snow_cover"), "images", ["snow_cover"], unique=False
    )
    op.create_index(
        op.f("ix_images_cloud_cover"), "images", ["cloud_cover"], unique=False
    )
    op.create_index(op.f("ix_images_downloaded"), "images", ["stored"], unique=False)

    # Recreate acquisition_date index
    op.drop_index(op.f("ix_images_acquisition_datetime"), table_name="images")
    op.create_index(
        op.f("ix_images_acquisition_date"),
        "images",
        ["acquisition_datetime"],
        unique=False,
    )

    # Make cloud_cover NOT NULL again
    op.alter_column("images", "cloud_cover", nullable=False)

    # Rename columns back
    op.alter_column(
        "images", "processing_version", new_column_name="processing_baseline"
    )
    op.alter_column("images", "stored", new_column_name="downloaded")
    op.alter_column("images", "url", new_column_name="download_url")
    op.alter_column(
        "images", "acquisition_datetime", new_column_name="acquisition_date"
    )
