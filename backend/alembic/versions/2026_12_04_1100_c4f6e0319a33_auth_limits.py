"""Add shared auth rate counters; no account rows changed."""

import sqlalchemy as sa
from alembic import op

revision = 'c4f6e0319a33'
down_revision = 'b3e5d9208f22'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('auth_rate_buckets',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('count', sa.Integer(), nullable=False),
        sa.Column('window_end', sa.BigInteger(), nullable=False))
    op.create_index('ix_auth_rate_buckets_id', 'auth_rate_buckets', ['id'])
    op.create_index('ix_auth_rate_buckets_window_end', 'auth_rate_buckets', ['window_end'])


def downgrade():
    op.drop_table('auth_rate_buckets')
