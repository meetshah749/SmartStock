"""Additive virtual-order policy, intents and immutable observations."""

from typing import Any

from sqlalchemy import JSON, BigInteger, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class SimulationFeeSchedule(BaseModel):
    __tablename__ = "simulation_fee_schedules"
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    version: Mapped[int] = mapped_column(Integer, default=1)
    flat_paise: Mapped[int] = mapped_column(BigInteger, default=0)
    basis_points: Mapped[int] = mapped_column(Integer, default=0)


class ExecutionSnapshot(BaseModel):
    __tablename__ = "execution_snapshots"
    order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("orders.id", ondelete="CASCADE"), unique=True
    )
    instrument_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("instruments.id"))
    fee_paise: Mapped[int] = mapped_column(BigInteger)
    cash_delta_paise: Mapped[int] = mapped_column(BigInteger)
    fee_schedule: Mapped[dict[str, Any]] = mapped_column(JSON)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON)


class LimitIntent(BaseModel):
    __tablename__ = "limit_intents"
    __table_args__ = (UniqueConstraint("user_id", "client_key", name="uq_limit_user_key"),)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    instrument_id: Mapped[str] = mapped_column(String(36), ForeignKey("instruments.id"))
    symbol: Mapped[str] = mapped_column(String(80))
    side: Mapped[str] = mapped_column(String(10))
    quantity: Mapped[int] = mapped_column(Integer)
    limit_price_paise: Mapped[int] = mapped_column(BigInteger)
    reserved_paise: Mapped[int] = mapped_column(BigInteger)
    fee_schedule: Mapped[dict[str, Any]] = mapped_column(JSON)
    client_key: Mapped[str] = mapped_column(String(100))
    status: Mapped[str] = mapped_column(String(20), default="PENDING")
    order_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("orders.id"))


class EquitySnapshot(BaseModel):
    __tablename__ = "equity_snapshots"
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    data: Mapped[dict[str, Any]] = mapped_column(JSON)


class HoldingIdentity(BaseModel):
    __tablename__ = "holding_identities"
    __table_args__ = (
        UniqueConstraint("portfolio_id", "instrument_id", name="uq_holding_canonical_instrument"),
    )
    holding_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("holdings.id", ondelete="CASCADE"), unique=True
    )
    portfolio_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("portfolios.id", ondelete="CASCADE")
    )
    instrument_id: Mapped[str] = mapped_column(String(36), ForeignKey("instruments.id"))
