from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator


class InstrumentInput(BaseModel):
    symbol: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9&._ -]+$")
    exchange: Literal["NSE", "BSE"] = "NSE"


class StatementImport(InstrumentInput):
    kind: Literal["income", "balance_sheet", "cash_flow"]
    period_type: Literal["annual", "quarterly"]
    period_start: date
    period_end: date
    published_at: datetime
    currency: str = Field(min_length=3, max_length=3)
    scale: Decimal = Field(gt=0, allow_inf_nan=False)
    scope: Literal["consolidated", "standalone"]
    provider: str = Field(min_length=1, max_length=200)
    source_url: HttpUrl
    version: str = Field(min_length=1, max_length=80)
    values: dict[str, Decimal | None] = Field(max_length=100)
    rights_confirmed: bool
    is_fixture: bool = False

    @model_validator(mode="after")
    def rights(self):
        if not self.rights_confirmed:
            raise ValueError("Confirm authorization to import this source")
        return self


class ArticleImport(BaseModel):
    instruments: list[InstrumentInput] = Field(min_length=1, max_length=10)
    title: str = Field(min_length=5, max_length=500)
    excerpt: str = Field(default="", max_length=2000)
    source: str = Field(min_length=1, max_length=200)
    url: HttpUrl
    published_at: datetime
    rights_confirmed: bool
    is_fixture: bool = False

    @model_validator(mode="after")
    def validate_source(self):
        if not self.rights_confirmed or self.published_at.tzinfo is None:
            raise ValueError("Authorization and timezone-aware publication are required")
        return self


class ScreenFilters(BaseModel):
    query: str = Field(default="", max_length=80)
    sector: str | None = Field(default=None, max_length=80)
    exchange: Literal["NSE", "BSE"] = "NSE"
    min_price: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    max_price: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    min_change: float | None = Field(default=None, allow_inf_nan=False)
    max_change: float | None = Field(default=None, allow_inf_nan=False)
    min_volume: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    min_rsi: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    max_rsi: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    above_sma20: bool = False
    min_revenue: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    financial_period: Literal["annual", "quarterly"] = "annual"
    financial_scope: Literal["consolidated", "standalone"] = "consolidated"
    min_profit_margin: float | None = Field(default=None, allow_inf_nan=False)
    min_roe: float | None = Field(default=None, allow_inf_nan=False)
    min_sentiment: float | None = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    limit: int = Field(default=20, ge=1, le=40)

    @model_validator(mode="after")
    def ranges(self):
        for low, high in [
            (self.min_price, self.max_price),
            (self.min_change, self.max_change),
            (self.min_rsi, self.max_rsi),
        ]:
            if low is not None and high is not None and low > high:
                raise ValueError("Minimum filter must not exceed maximum")
        return self


class SavedScreenInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    filters: ScreenFilters

    @field_validator("name")
    @classmethod
    def clean(cls, value):
        if not value.strip():
            raise ValueError("Name must not be blank")
        return value.strip()


class AlertInput(InstrumentInput):
    metric: Literal["price", "rsi14", "volume", "change_percent"] = "price"
    direction: Literal["above", "below"]
    threshold: Decimal = Field(ge=-100, le=Decimal("1000000000"), allow_inf_nan=False)

    @model_validator(mode="after")
    def metric_range(self):
        if self.metric in {"price", "volume"} and self.threshold <= 0:
            raise ValueError("Price/volume thresholds must be positive")
        if self.metric == "rsi14" and not 0 <= self.threshold <= 100:
            raise ValueError("RSI threshold must be between 0 and 100")
        return self


class PreferenceInput(BaseModel):
    in_app: bool = True
    email: bool = False
