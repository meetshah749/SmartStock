from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class StatementSnapshot(BaseModel):
    __tablename__ = "statement_snapshots"
    __table_args__ = (
        UniqueConstraint("user_id", "instrument_id", "digest", name="uq_statement_import"),
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    instrument_id: Mapped[str] = mapped_column(String(36), ForeignKey("instruments.id"), index=True)
    digest: Mapped[str] = mapped_column(String(64), nullable=False)
    data: Mapped[dict] = mapped_column(JSON, nullable=False)
    is_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class NewsArticle(BaseModel):
    __tablename__ = "research_articles"
    __table_args__ = (UniqueConstraint("user_id", "dedup_key", name="uq_article_user_dedup"),)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    dedup_key: Mapped[str] = mapped_column(String(64), nullable=False)
    cluster_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    excerpt: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(200), nullable=False)
    url: Mapped[str] = mapped_column(String(2000), nullable=False)
    published_at: Mapped[str] = mapped_column(String(40), nullable=False)
    sentiment: Mapped[dict | None] = mapped_column(JSON)
    is_fixture: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class ArticleInstrument(BaseModel):
    __tablename__ = "article_instruments"
    __table_args__ = (
        UniqueConstraint("article_id", "instrument_id", name="uq_article_instrument"),
    )
    article_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("research_articles.id", ondelete="CASCADE"), index=True
    )
    instrument_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("instruments.id"), nullable=False
    )


class SavedScreen(BaseModel):
    __tablename__ = "saved_screens"
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    filters: Mapped[dict] = mapped_column(JSON, nullable=False)


class PriceAlert(BaseModel):
    __tablename__ = "price_alerts"
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    instrument_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("instruments.id"), nullable=False
    )
    direction: Mapped[str] = mapped_column(String(10), nullable=False)
    metric: Mapped[str] = mapped_column(
        String(30), default="price", server_default="price", nullable=False
    )
    threshold_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_condition: Mapped[bool | None] = mapped_column(Boolean)
    last_quote_timestamp: Mapped[str | None] = mapped_column(String(60))
    generation: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class NotificationPreference(BaseModel):
    __tablename__ = "notification_preferences"
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    in_app: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    email: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Notification(BaseModel):
    __tablename__ = "notifications"
    __table_args__ = (UniqueConstraint("alert_id", "generation", name="uq_alert_generation"),)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    alert_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("price_alerts.id", ondelete="CASCADE")
    )
    generation: Mapped[int] = mapped_column(Integer, nullable=False)
    message: Mapped[str] = mapped_column(String(1000), nullable=False)
    seen: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    email_status: Mapped[str] = mapped_column(String(30), default="NOT_REQUESTED", nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
