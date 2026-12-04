from typing import Any, Optional

from pydantic import BaseModel, Field


class AdminUserOut(BaseModel):
    id: str
    email: str
    full_name: str
    is_active: bool
    is_verified: bool
    is_admin: bool
    created_at: Any
    wallet_balance_rupees: float | None


class WalletAdjustRequest(BaseModel):
    amount_rupees: float = Field(
        ...,
        allow_inf_nan=False,
        ge=-1000000000,
        le=1000000000,
        description="Amount in Rupees to set or credit/debit",
    )
    mode: str = Field("set", description="'set' to overwrite balance, or 'add' to credit balance")
    reason: Optional[str] = Field("Admin balance adjustment", description="Audit log reason")


class SystemAnalyticsOut(BaseModel):
    total_users: int
    active_users: int
    admin_users: int
    total_orders_executed: int
    total_platform_trading_volume_rupees: float
    total_demo_wallets_issued_rupees: float


class SystemOrderOut(BaseModel):
    order_id: str
    user_id: str
    user_email: str
    ticker_symbol: str
    order_type: str
    side: str
    quantity: int
    price_rupees: float
    status: str
    created_at: Any
