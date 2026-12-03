import uuid
from typing import Optional
from datetime import datetime, timezone
from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseModel


class ConsentRecord(BaseModel):
    __tablename__ = "consent_records"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    terms_of_service: Mapped[bool] = mapped_column(Boolean, nullable=False)
    privacy_policy: Mapped[bool] = mapped_column(Boolean, nullable=False)
    risk_disclaimer: Mapped[bool] = mapped_column(Boolean, nullable=False)
    ip_address: Mapped[str] = mapped_column(String(50), nullable=True)
    user_agent: Mapped[str] = mapped_column(String(500), nullable=True)


