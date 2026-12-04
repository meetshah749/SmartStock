from sqlalchemy import BigInteger, Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class AuthRateBucket(BaseModel):
    __tablename__ = "auth_rate_buckets"

    count: Mapped[int] = mapped_column(Integer, nullable=False)
    window_end: Mapped[int] = mapped_column(BigInteger, nullable=False, index=True)
