"""add singleton billing schedule configuration

Revision ID: billingsch001
Revises: lstpayact001
"""
from alembic import op
import sqlalchemy as sa

revision = "billingsch001"
down_revision = "lstpayact001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "billing_schedule",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("day_start", sa.String(length=5), nullable=False, server_default="06:00"),
        sa.Column("day_end", sa.String(length=5), nullable=False, server_default="18:00"),
        sa.Column("night_start", sa.String(length=5), nullable=False, server_default="18:00"),
        sa.Column("night_end", sa.String(length=5), nullable=False, server_default="06:00"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_by_admin_id", sa.Integer(), sa.ForeignKey("admin_users.id", ondelete="SET NULL"), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("billing_schedule")
