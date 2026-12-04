from pydantic import BaseModel, Field


class QuoteSnapshot(BaseModel):
    symbol: str
    company_name: str | None = None
    name: str | None = None
    exchange: str | None = None
    price: float = Field(gt=0, allow_inf_nan=False)
    currency: str
    change_percent: float | None = Field(default=None, allow_inf_nan=False)
    volume: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    timestamp: str | None = None
    retrieved_at: str | None = None
    source: str
    data_status: str


class SectorSample(BaseModel):
    sector: str
    average_change_percent: float
    observed: int
    methodology: str = (
        "Equal-weight mean of available tracked-stock session changes; not a sector index"
    )


class MarketOverview(BaseModel):
    provider: str
    retrieved_at: str
    scope: str
    expected_instruments: int
    observed_instruments: int
    indices: list[QuoteSnapshot]
    quotes: list[QuoteSnapshot]
    gainers: list[QuoteSnapshot]
    losers: list[QuoteSnapshot]
    most_active: list[QuoteSnapshot]
    breadth: dict[str, int] | None
    sectors: list[SectorSample]
    unavailable: dict[str, str]
    notice: str
