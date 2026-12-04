from datetime import datetime, timezone
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OrderCreate(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=20)
    quantity: int = Field(
        ..., gt=0, le=1000000, strict=True, description="Quantity of shares to buy or sell"
    )


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    symbol: str
    company_name: str
    order_type: str
    quantity: int
    execution_price_paise: int
    execution_price_rupees: float
    total_amount_paise: int
    total_amount_rupees: float
    status: str
    is_virtual: bool
    created_at: datetime
    fee_paise: int | None = None
    cash_delta_paise: int | None = None
    instrument_id: str | None = None
    fee_schedule: dict[str, Any] | None = None
    provenance: dict[str, Any] | None = None

    @field_validator("created_at")
    @classmethod
    def utc_created_at(cls, value):
        # SQLite strips timezone metadata; application timestamps are stored as UTC.
        return (
            value.replace(tzinfo=timezone.utc)
            if value.tzinfo is None
            else value.astimezone(timezone.utc)
        )


class HoldingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    symbol: str
    company_name: str
    quantity: int
    avg_buy_price_paise: int
    avg_buy_price_rupees: float
    total_invested_paise: int
    total_invested_rupees: float
    current_price_rupees: float
    current_value_rupees: float
    unrealized_pnl_rupees: float
    unrealized_pnl_percent: float
    source: str | None = None
    data_status: str = "UNKNOWN"
    quote_timestamp: str | None = None
    instrument_id: str | None = None
    identity_status: str = "LEGACY_UNRESOLVED"


class PortfolioSummaryOut(BaseModel):
    total_invested_rupees: float
    current_value_rupees: float
    unrealized_pnl_rupees: float
    unrealized_pnl_percent: float
    realized_pnl_rupees: float
    wallet_balance_rupees: float
    holdings_count: int
    valuation_status: str = "NO_HOLDINGS"


class WalletLedgerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    amount_paise: int
    amount_rupees: float
    balance_before_paise: int
    balance_before_rupees: float
    balance_after_paise: int
    balance_after_rupees: float
    transaction_type: str
    reference_id: Optional[str] = None
    created_at: datetime


class SimulationFeesInput(BaseModel):
    flat_paise: int = Field(ge=0, le=1000000, strict=True)
    basis_points: int = Field(ge=0, le=1000, strict=True)


class LimitIntentInput(BaseModel):
    symbol: str = Field(min_length=1, max_length=20, pattern=r"^[A-Za-z0-9&._-]+$")
    exchange: Literal["NSE", "BSE"] = "NSE"
    side: Literal["BUY", "SELL"]
    quantity: int = Field(gt=0, le=1000000, strict=True)
    limit_price_paise: int = Field(gt=0, le=100000000000, strict=True)
    client_key: str = Field(min_length=1, max_length=100, pattern=r"^[\x21-\x7e]+$")


class PaperResetInput(BaseModel):
    confirmation: Literal["RESET VIRTUAL ACCOUNT"]
    client_key: str = Field(min_length=1, max_length=100, pattern=r"^[\x21-\x7e]+$")
