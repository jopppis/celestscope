"""Add IMAGE_ONLY monitoring type.

Revision ID: a1b2c3d4e5f6
Revises: 402937d0d669
Create Date: 2025-12-23 16:40:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "a1b2c3d4e5f6"
down_revision = "402937d0d669"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("ALTER TYPE monitoringtype ADD VALUE 'IMAGE_ONLY'")


def downgrade():
    # PostgreSQL doesn't support removing enum values directly.
    # To fully downgrade, you'd need to recreate the enum type.
    # For safety, we leave this as a no-op warning.
    pass
