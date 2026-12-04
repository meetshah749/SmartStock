"""Persist user-scoped virtual-order idempotency without changing existing rows."""

import sqlalchemy as sa
from alembic import op

revision = 'b3e5d9208f22'
down_revision = 'a2f4c8107d11'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('order_intents',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('key', sa.String(100), nullable=False),
        sa.Column('side', sa.String(10), nullable=False),
        sa.Column('symbol', sa.String(20), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('order_id', sa.String(36), sa.ForeignKey('orders.id', ondelete='CASCADE'), nullable=False),
        sa.UniqueConstraint('user_id', 'key', name='uq_order_intent_user_key'))
    op.create_index('ix_order_intents_id', 'order_intents', ['id'])


def downgrade():
    op.drop_table('order_intents')
