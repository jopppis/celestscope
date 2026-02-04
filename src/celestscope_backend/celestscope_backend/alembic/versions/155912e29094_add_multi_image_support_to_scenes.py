"""Add multi-image support to scenes.

Revision ID: 155912e29094
Revises: c7c18081c059
Create Date: 2026-01-02 15:29:10.179646

"""

import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from alembic import op

# revision identifiers, used by Alembic.
revision = "155912e29094"
down_revision = "c7c18081c059"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "scene_images",
        sa.Column("scene_id", sa.Uuid(), nullable=False),
        sa.Column("image_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["image_id"], ["images.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["scene_id"], ["scenes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("scene_id", "image_id"),
    )
    op.add_column(
        "images",
        sa.Column(
            "datatake_id", sqlmodel.sql.sqltypes.AutoString(length=255), nullable=True
        ),
    )
    op.create_index(
        op.f("ix_images_datatake_id"), "images", ["datatake_id"], unique=False
    )
    op.add_column(
        "scenes",
        sa.Column(
            "datatake_id", sqlmodel.sql.sqltypes.AutoString(length=255), nullable=False
        ),
    )
    op.drop_index(op.f("ix_scenes_image_id"), table_name="scenes")
    op.drop_constraint(op.f("uq_scene_image_aoi"), "scenes", type_="unique")
    op.create_index(
        op.f("ix_scenes_datatake_id"), "scenes", ["datatake_id"], unique=False
    )
    op.create_unique_constraint(
        "uq_scene_datatake_aoi", "scenes", ["datatake_id", "monitoring_aoi_id"]
    )
    op.drop_constraint(op.f("fk_scenes_image_id_images"), "scenes", type_="foreignkey")
    op.drop_column("scenes", "image_id")
    op.drop_column("images", "scl_url")

    # Create trigger function to delete scene when any of its images is removed
    op.execute("""
        CREATE OR REPLACE FUNCTION delete_scene_on_image_removal()
        RETURNS TRIGGER AS $$
        BEGIN
            DELETE FROM scenes WHERE id = OLD.scene_id;
            RETURN OLD;
        END;
        $$ LANGUAGE plpgsql;
    """)

    # Create trigger on scene_images table
    op.execute("""
        CREATE TRIGGER trigger_delete_scene_on_image_removal
        AFTER DELETE ON scene_images
        FOR EACH ROW
        EXECUTE FUNCTION delete_scene_on_image_removal();
    """)


def downgrade():
    # Drop trigger and function first
    op.execute(
        "DROP TRIGGER IF EXISTS trigger_delete_scene_on_image_removal ON scene_images;"
    )
    op.execute("DROP FUNCTION IF EXISTS delete_scene_on_image_removal();")

    op.add_column(
        "images",
        sa.Column(
            "scl_url", sqlmodel.sql.sqltypes.AutoString(length=1000), nullable=True
        ),
    )
    op.add_column(
        "scenes", sa.Column("image_id", sa.UUID(), autoincrement=False, nullable=False)
    )
    op.create_foreign_key(
        op.f("fk_scenes_image_id_images"),
        "scenes",
        "images",
        ["image_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.drop_constraint("uq_scene_datatake_aoi", "scenes", type_="unique")
    op.drop_index(op.f("ix_scenes_datatake_id"), table_name="scenes")
    op.create_unique_constraint(
        op.f("uq_scene_image_aoi"),
        "scenes",
        ["image_id", "monitoring_aoi_id"],
        postgresql_nulls_not_distinct=False,
    )
    op.create_index(op.f("ix_scenes_image_id"), "scenes", ["image_id"], unique=False)
    op.drop_column("scenes", "datatake_id")
    op.drop_index(op.f("ix_images_datatake_id"), table_name="images")
    op.drop_column("images", "datatake_id")
    op.drop_table("scene_images")
