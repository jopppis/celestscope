"""Rename user and item tables to plural form.

Revision ID: 95d1b0211a2f
Revises: 3f8a9b5c2d1e
Create Date: 2025-11-10 22:49:33.533109

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "95d1b0211a2f"
down_revision = "3f8a9b5c2d1e"
branch_labels = None
depends_on = None


def upgrade():
    # Rename 'user' table to 'users'
    op.rename_table("user", "users")

    # Rename 'item' table to 'items'
    op.rename_table("item", "items")


def downgrade():
    # Revert 'items' back to 'item'
    op.rename_table("items", "item")

    # Revert 'users' back to 'user'
    op.rename_table("users", "user")
