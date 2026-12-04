"""Add simulation policies, reserved intents and immutable observations."""

import sqlalchemy as sa
from alembic import op

revision = "e6b8a2531c55"
down_revision = "d5a7f1420b44"
branch_labels = None
depends_on = None


def table(name, *columns):
    op.create_table(
        name,
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        *columns,
    )
    op.create_index(f"ix_{name}_id", name, ["id"])


def user():
    return sa.Column(
        "user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )


def upgrade():
    table(
        "simulation_fee_schedules",
        user(),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("flat_paise", sa.BigInteger(), nullable=False),
        sa.Column("basis_points", sa.Integer(), nullable=False),
        sa.UniqueConstraint("user_id"),
    )
    table(
        "execution_snapshots",
        sa.Column(
            "order_id",
            sa.String(36),
            sa.ForeignKey("orders.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("instrument_id", sa.String(36), sa.ForeignKey("instruments.id")),
        sa.Column("fee_paise", sa.BigInteger(), nullable=False),
        sa.Column("cash_delta_paise", sa.BigInteger(), nullable=False),
        sa.Column("fee_schedule", sa.JSON(), nullable=False),
        sa.Column("provenance", sa.JSON(), nullable=False),
        sa.UniqueConstraint("order_id"),
    )
    table(
        "limit_intents",
        user(),
        sa.Column("instrument_id", sa.String(36), sa.ForeignKey("instruments.id"), nullable=False),
        sa.Column("symbol", sa.String(80), nullable=False),
        sa.Column("side", sa.String(10), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("limit_price_paise", sa.BigInteger(), nullable=False),
        sa.Column("reserved_paise", sa.BigInteger(), nullable=False),
        sa.Column("fee_schedule", sa.JSON(), nullable=False),
        sa.Column("client_key", sa.String(100), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("order_id", sa.String(36), sa.ForeignKey("orders.id")),
        sa.UniqueConstraint("user_id", "client_key", name="uq_limit_user_key"),
    )
    table("equity_snapshots", user(), sa.Column("data", sa.JSON(), nullable=False))
    for name in ["limit_intents", "equity_snapshots"]:
        op.create_index(f"ix_{name}_user_id", name, ["user_id"])


def downgrade():
    for name in [
        "equity_snapshots",
        "limit_intents",
        "execution_snapshots",
        "simulation_fee_schedules",
    ]:
        op.drop_table(name)
