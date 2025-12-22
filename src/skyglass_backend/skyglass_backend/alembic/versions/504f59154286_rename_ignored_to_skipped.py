"""Rename ignored to skipped.

Revision ID: 504f59154286
Revises: ffbecc6a16ed
Create Date: 2025-12-22 22:04:03.926673

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "504f59154286"
down_revision = "ffbecc6a16ed"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("scenes", "ignored", new_column_name="skipped")
    op.drop_index(op.f("ix_scenes_ignored"), table_name="scenes")
    op.create_index(op.f("ix_scenes_skipped"), "scenes", ["skipped"], unique=False)


def downgrade():
    op.alter_column("scenes", "skipped", new_column_name="ignored")
    op.drop_index(op.f("ix_scenes_skipped"), table_name="scenes")
    op.create_index(op.f("ix_scenes_ignored"), "scenes", ["ignored"], unique=False)
