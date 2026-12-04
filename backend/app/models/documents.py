from sqlalchemy import JSON, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class SavedDocument(BaseModel):
    """Owned, validated documents. Reports/imports immutable; strategies versioned."""

    __tablename__ = "saved_documents"
    __table_args__ = (UniqueConstraint("user_id", "kind", "digest", name="uq_document_digest"),)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[str] = mapped_column(String(30), index=True)
    name: Mapped[str] = mapped_column(String(120))
    version: Mapped[int] = mapped_column(Integer, default=1)
    digest: Mapped[str | None] = mapped_column(String(64))
    instrument_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("instruments.id"))
    data: Mapped[dict] = mapped_column(JSON)
