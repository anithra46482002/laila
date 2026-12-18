"""add optional admin rating override to listeners

Revision ID: lstattrs001
Revises: billingsch001
"""
from alembic import op
import sqlalchemy as sa

revision = "lstattrs001"
down_revision = "billingsch001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("listeners", sa.Column("admin_rating", sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column("listeners", "admin_rating")
