"""Keep audit logs after user is deleted.

Revision ID: 2e45eaf1a5b5
Revises: 6d636bce609b
Create Date: 2026-01-17 07:24:03.380728

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "2e45eaf1a5b5"
down_revision = "6d636bce609b"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("audit_logs_user_id_fkey", "audit_logs", type_="foreignkey")
    op.create_foreign_key(
        "audit_logs_user_id_fkey",
        "audit_logs",
        "users",
        ["user_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade():
    op.drop_constraint("audit_logs_user_id_fkey", "audit_logs", type_="foreignkey")
    op.create_foreign_key(
        "audit_logs_user_id_fkey",
        "audit_logs",
        "users",
        ["user_id"],
        ["id"],
    )
