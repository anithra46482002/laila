"""add listener payout details and activity history

Revision ID: lstpayact001
Revises: adm2fa000001
"""
from alembic import op
import sqlalchemy as sa

revision = "lstpayact001"
down_revision = "adm2fa000001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "listeners",
        sa.Column("audio_call_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "listeners",
        sa.Column("audio_call_disabled_by_admin", sa.Boolean(), nullable=False, server_default=sa.false()),
    )

    op.create_table(
        "listener_payment_details",
        sa.Column("listener_id", sa.Integer(), sa.ForeignKey("listeners.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("real_name", sa.String(length=150), nullable=True),
        sa.Column("bank_account_holder", sa.String(length=150), nullable=True),
        sa.Column("bank_name", sa.String(length=150), nullable=True),
        sa.Column("bank_branch", sa.String(length=150), nullable=True),
        sa.Column("bank_account_number", sa.String(length=34), nullable=True),
        sa.Column("bank_ifsc", sa.String(length=11), nullable=True),
        sa.Column("upi_id", sa.String(length=254), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "listener_activities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("listener_id", sa.Integer(), sa.ForeignKey("listeners.id", ondelete="CASCADE"), nullable=False),
        sa.Column("is_online", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.String(length=64), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_listener_activities_id", "listener_activities", ["id"])
    op.create_index("ix_listener_activities_listener_id", "listener_activities", ["listener_id"])
    op.create_index("ix_listener_activities_occurred_at", "listener_activities", ["occurred_at"])
    op.create_index(
        "ix_listener_activities_listener_time",
        "listener_activities",
        ["listener_id", "occurred_at", "id"],
    )


def downgrade() -> None:
    op.drop_index("ix_listener_activities_listener_time", table_name="listener_activities")
    op.drop_index("ix_listener_activities_occurred_at", table_name="listener_activities")
    op.drop_index("ix_listener_activities_listener_id", table_name="listener_activities")
    op.drop_index("ix_listener_activities_id", table_name="listener_activities")
    op.drop_table("listener_activities")
    op.drop_table("listener_payment_details")
    # billing_schedule is owned and removed by billingsch001.
    op.drop_column("listeners", "audio_call_disabled_by_admin")
    op.drop_column("listeners", "audio_call_enabled")
