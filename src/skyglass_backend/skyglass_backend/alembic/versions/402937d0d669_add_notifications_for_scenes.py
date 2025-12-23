"""Add notifications for scenes.

Revision ID: 402937d0d669
Revises: 504f59154286
Create Date: 2025-12-23 14:40:16.443186

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "402937d0d669"
down_revision = "504f59154286"
branch_labels = None
depends_on = None


def upgrade():
    # 1. Add column as nullable first
    op.add_column(
        "notifications",
        sa.Column("scene_id", sa.Uuid(), nullable=True),
    )

    # 2. Backfill scene_id via interpretations
    op.execute(
        """
        UPDATE notifications n
        SET scene_id = i.scene_id
        FROM interpretations i
        WHERE n.interpretation_id = i.id
        """
    )

    # 3. Make interpretation_id nullable (as intended)
    op.alter_column(
        "notifications",
        "interpretation_id",
        existing_type=sa.UUID(),
        nullable=True,
    )

    # 4. Enforce NOT NULL after backfill
    op.alter_column(
        "notifications",
        "scene_id",
        existing_type=sa.Uuid(),
        nullable=False,
    )

    # 5. Index + FK
    op.create_index(
        op.f("ix_notifications_scene_id"), "notifications", ["scene_id"], unique=False
    )
    op.create_foreign_key(
        "fk_notifications_scene_id",
        "notifications",
        "scenes",
        ["scene_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade():
    op.drop_constraint("fk_notifications_scene_id", "notifications", type_="foreignkey")
    op.drop_index(op.f("ix_notifications_scene_id"), table_name="notifications")

    op.alter_column(
        "notifications",
        "interpretation_id",
        existing_type=sa.UUID(),
        nullable=False,
    )

    op.drop_column("notifications", "scene_id")
