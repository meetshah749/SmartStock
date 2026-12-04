"""Add user-owned research, screens, alerts and notifications. Existing rows untouched."""

import sqlalchemy as sa
from alembic import op

revision = 'd5a7f1420b44'
down_revision = 'c4f6e0319a33'
branch_labels = None
depends_on = None


def common():
    return [sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False)]


def user():
    return sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)


def instrument():
    return sa.Column('instrument_id', sa.String(36), sa.ForeignKey('instruments.id'), nullable=False)


def table(name, *columns):
    op.create_table(name, *common(), *columns)
    op.create_index(f'ix_{name}_id', name, ['id'])


def upgrade():
    table('statement_snapshots', user(), instrument(),
        sa.Column('digest', sa.String(64), nullable=False), sa.Column('data', sa.JSON(), nullable=False),
        sa.Column('is_fixture', sa.Boolean(), nullable=False),
        sa.UniqueConstraint('user_id', 'instrument_id', 'digest', name='uq_statement_import'))
    table('research_articles', user(), sa.Column('dedup_key', sa.String(64), nullable=False),
        sa.Column('cluster_key', sa.String(64), nullable=False), sa.Column('title', sa.String(500), nullable=False),
        sa.Column('excerpt', sa.Text(), nullable=False), sa.Column('source', sa.String(200), nullable=False),
        sa.Column('url', sa.String(2000), nullable=False), sa.Column('published_at', sa.String(40), nullable=False),
        sa.Column('sentiment', sa.JSON()), sa.Column('is_fixture', sa.Boolean(), nullable=False),
        sa.UniqueConstraint('user_id', 'dedup_key', name='uq_article_user_dedup'))
    table('article_instruments', sa.Column('article_id', sa.String(36), sa.ForeignKey('research_articles.id', ondelete='CASCADE'), nullable=False), instrument(),
        sa.UniqueConstraint('article_id', 'instrument_id', name='uq_article_instrument'))
    table('saved_screens', user(), sa.Column('name', sa.String(80), nullable=False), sa.Column('filters', sa.JSON(), nullable=False))
    table('price_alerts', user(), instrument(), sa.Column('direction', sa.String(10), nullable=False),
        sa.Column('threshold_paise', sa.BigInteger(), nullable=False), sa.Column('enabled', sa.Boolean(), nullable=False),
        sa.Column('last_condition', sa.Boolean()), sa.Column('last_quote_timestamp', sa.String(60)),
        sa.Column('generation', sa.Integer(), nullable=False))
    table('notification_preferences', user(), sa.Column('in_app', sa.Boolean(), nullable=False), sa.Column('email', sa.Boolean(), nullable=False), sa.UniqueConstraint('user_id'))
    table('notifications', user(), sa.Column('alert_id', sa.String(36), sa.ForeignKey('price_alerts.id', ondelete='CASCADE'), nullable=False),
        sa.Column('generation', sa.Integer(), nullable=False), sa.Column('message', sa.String(1000), nullable=False),
        sa.Column('seen', sa.Boolean(), nullable=False), sa.Column('email_status', sa.String(30), nullable=False),
        sa.Column('attempts', sa.Integer(), nullable=False), sa.UniqueConstraint('alert_id', 'generation', name='uq_alert_generation'))
    for name in ['statement_snapshots', 'research_articles', 'saved_screens', 'price_alerts', 'notifications']:
        op.create_index(f'ix_{name}_user_id', name, ['user_id'])
    op.create_index('ix_statement_snapshots_instrument_id', 'statement_snapshots', ['instrument_id'])
    op.create_index('ix_research_articles_cluster_key', 'research_articles', ['cluster_key'])
    op.create_index('ix_article_instruments_article_id', 'article_instruments', ['article_id'])


def downgrade():
    for name in ['notifications', 'notification_preferences', 'price_alerts', 'saved_screens', 'article_instruments', 'research_articles', 'statement_snapshots']:
        op.drop_table(name)
