"""unify_image_notifications_with_interpretations.

Revision ID: 1660bb14040c
Revises: a7d8e9f0b1c2
Create Date: 2026-01-12 07:35:24.407275

"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "1660bb14040c"
down_revision = "a7d8e9f0b1c2"
branch_labels = None
depends_on = None


def upgrade():
    # 1. Add new column with default value (nullable initially for existing data)
    op.add_column(
        "interpretations",
        sa.Column(
            "is_image_notification",
            sa.Boolean(),
            nullable=False,
            server_default="false",
        ),
    )
    op.alter_column(
        "interpretations",
        "model_name",
        existing_type=sa.VARCHAR(length=100),
        nullable=True,
    )
    op.alter_column(
        "interpretations",
        "prompt_version",
        existing_type=sa.VARCHAR(length=50),
        nullable=True,
    )
    op.create_index(
        op.f("ix_interpretations_is_image_notification"),
        "interpretations",
        ["is_image_notification"],
        unique=False,
    )

    # 2. Create interpretations for existing notifications without one
    conn = op.get_bind()
    conn.execute(
        sa.text("""
        INSERT INTO interpretations (id, scene_id, model_name, prompt_version, interpretation_text, alert_triggered, confidence, is_image_notification, created_at)
        SELECT
            gen_random_uuid(),
            n.scene_id,
            NULL,
            NULL,
            'New satellite imagery available',
            TRUE,
            NULL,
            TRUE,
            n.created_at
        FROM notifications n
        WHERE n.interpretation_id IS NULL
          AND NOT EXISTS (
              SELECT 1 FROM interpretations i WHERE i.scene_id = n.scene_id
          )
    """)
    )

    # 3. Update notifications to link to new interpretations
    conn.execute(
        sa.text("""
        UPDATE notifications n
        SET interpretation_id = i.id
        FROM interpretations i
        WHERE i.scene_id = n.scene_id
          AND n.interpretation_id IS NULL
          AND i.is_image_notification = TRUE
    """)
    )

    # Remove server default after migration
    op.alter_column(
        "interpretations",
        "is_image_notification",
        existing_type=sa.Boolean(),
        server_default=None,
    )


def downgrade():
    # Unlink notifications from image-only interpretations
    conn = op.get_bind()
    conn.execute(
        sa.text("""
        UPDATE notifications n
        SET interpretation_id = NULL
        FROM interpretations i
        WHERE n.interpretation_id = i.id
          AND i.is_image_notification = TRUE
    """)
    )

    # Delete image-only interpretations
    conn.execute(
        sa.text("""
        DELETE FROM interpretations WHERE is_image_notification = TRUE
    """)
    )

    op.drop_index(
        op.f("ix_interpretations_is_image_notification"), table_name="interpretations"
    )
    op.alter_column(
        "interpretations",
        "prompt_version",
        existing_type=sa.VARCHAR(length=50),
        nullable=False,
    )
    op.alter_column(
        "interpretations",
        "model_name",
        existing_type=sa.VARCHAR(length=100),
        nullable=False,
    )
    op.drop_column("interpretations", "is_image_notification")
