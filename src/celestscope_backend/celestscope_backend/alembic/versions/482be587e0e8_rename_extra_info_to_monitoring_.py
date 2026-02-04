"""rename extra_info to monitoring_definition.

Revision ID: 482be587e0e8
Revises: e969e03868bf
Create Date: 2025-11-22 08:58:34.173601

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "482be587e0e8"
down_revision = "e969e03868bf"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column(
        "monitorings", "extra_info", new_column_name="monitoring_definition"
    )


def downgrade():
    op.alter_column(
        "monitorings", "monitoring_definition", new_column_name="extra_info"
    )
