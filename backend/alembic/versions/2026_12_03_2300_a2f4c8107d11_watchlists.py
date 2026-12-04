"""Persistent venue-aware instruments and user-owned watchlists.

Revision ID: a2f4c8107d11
Revises: fd4253453fb4
"""
from alembic import op
import sqlalchemy as sa

revision = "a2f4c8107d11"
down_revision = "fd4253453fb4"
branch_labels = None
depends_on = None


def common():
    return [sa.Column("id", sa.String(36), primary_key=True), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False)]


def upgrade():
    op.create_table("instruments", *common(), sa.Column("exchange", sa.String(20), nullable=False), sa.Column("symbol", sa.String(80), nullable=False), sa.Column("company_name", sa.String(255), nullable=False), sa.Column("isin", sa.String(12)), sa.Column("provider_key", sa.String(150)), sa.Column("metadata_source", sa.String(255), nullable=False), sa.UniqueConstraint("exchange", "symbol", name="uq_instruments_venue_symbol"))
    op.create_index("ix_instruments_id", "instruments", ["id"])
    op.create_table("watchlists", *common(), sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("name", sa.String(80), nullable=False), sa.UniqueConstraint("user_id", "name", name="uq_watchlists_user_name"))
    op.create_index("ix_watchlists_id", "watchlists", ["id"])
    op.create_index("ix_watchlists_user_id", "watchlists", ["user_id"])
    op.create_table("watchlist_items", *common(), sa.Column("watchlist_id", sa.String(36), sa.ForeignKey("watchlists.id", ondelete="CASCADE"), nullable=False), sa.Column("instrument_id", sa.String(36), sa.ForeignKey("instruments.id"), nullable=False), sa.UniqueConstraint("watchlist_id", "instrument_id", name="uq_watchlist_membership"))
    op.create_index("ix_watchlist_items_id", "watchlist_items", ["id"])
    op.create_index("ix_watchlist_items_watchlist_id", "watchlist_items", ["watchlist_id"])


def downgrade():
    op.drop_table("watchlist_items")
    op.drop_table("watchlists")
    op.drop_table("instruments")
