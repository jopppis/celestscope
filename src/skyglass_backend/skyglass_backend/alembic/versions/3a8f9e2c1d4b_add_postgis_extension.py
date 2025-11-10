"""Add PostGIS extension.

Revision ID: 3a8f9e2c1d4b
Revises: 210fdedb865b
Create Date: 2025-11-10 04:58:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "3a8f9e2c1d4b"
down_revision = "210fdedb865b"
branch_labels = None
depends_on = None


def upgrade():
    """Enable PostGIS extension."""
    # Enable PostGIS extension
    op.execute('CREATE EXTENSION IF NOT EXISTS postgis')

    # Enable PostGIS topology extension (optional but useful)
    op.execute('CREATE EXTENSION IF NOT EXISTS postgis_topology')


def downgrade():
    """Disable PostGIS extension."""
    # Drop topology extension first
    op.execute('DROP EXTENSION IF EXISTS postgis_topology')

    # Drop PostGIS extension
    op.execute('DROP EXTENSION IF EXISTS postgis')
