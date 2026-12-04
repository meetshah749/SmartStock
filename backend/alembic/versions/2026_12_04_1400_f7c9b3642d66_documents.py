"""Add owned versioned workspace documents; no existing rows modified."""
import sqlalchemy as sa
from alembic import op

revision = "f7c9b3642d66"
down_revision = "e6b8a2531c55"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("holding_identities",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("holding_id", sa.String(36), sa.ForeignKey("holdings.id", ondelete="CASCADE"), nullable=False),
        sa.Column("portfolio_id", sa.String(36), sa.ForeignKey("portfolios.id", ondelete="CASCADE"), nullable=False),
        sa.Column("instrument_id", sa.String(36), sa.ForeignKey("instruments.id"), nullable=False),
        sa.UniqueConstraint("holding_id"), sa.UniqueConstraint("portfolio_id", "instrument_id", name="uq_holding_canonical_instrument"))
    op.create_index("ix_holding_identities_id", "holding_identities", ["id"])
    op.add_column("price_alerts", sa.Column("metric", sa.String(30), nullable=False, server_default="price"))
    op.create_table("saved_documents",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(30), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("digest", sa.String(64)),
        sa.Column("instrument_id", sa.String(36), sa.ForeignKey("instruments.id")),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.UniqueConstraint("user_id", "kind", "digest", name="uq_document_digest"))
    for field in ["id", "user_id", "kind"]:
        op.create_index(f"ix_saved_documents_{field}", "saved_documents", [field])


def downgrade():
    op.drop_table("holding_identities")
    op.drop_table("saved_documents")
    op.drop_column("price_alerts", "metric")
