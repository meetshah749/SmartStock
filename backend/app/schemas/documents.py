from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator

from app.schemas.backtesting import StrategyConfig
from app.schemas.research import InstrumentInput


class StrategyDocument(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    strategy: StrategyConfig
    transaction_cost_pct: Decimal = Field(default=Decimal("0.10"), ge=0, le=5, allow_inf_nan=False)
    slippage_pct: Decimal = Field(default=Decimal("0.05"), ge=0, le=5, allow_inf_nan=False)
    position_pct: Decimal = Field(default=Decimal("100"), gt=0, le=100, allow_inf_nan=False)
    version: int | None = Field(default=None, ge=1)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        if not value.strip():
            raise ValueError("Name must not be blank")
        return value.strip()


class ReportInput(InstrumentInput):
    kind: Literal["stock", "portfolio", "risk"]
    name: str = Field(min_length=1, max_length=120)
    notes: str = Field(default="", max_length=5000)


class ShareholdingImport(InstrumentInput):
    period_end: date
    published_at: datetime
    source_url: HttpUrl
    provider: str = Field(min_length=1, max_length=200)
    version: str = Field(min_length=1, max_length=80)
    categories: dict[str, Decimal] = Field(min_length=1, max_length=30)
    rights_confirmed: bool
    is_fixture: bool = False

    @model_validator(mode="after")
    def validate_source(self):
        if not self.rights_confirmed or self.published_at.tzinfo is None:
            raise ValueError("Authorization and timezone-aware publication are required")
        if (
            self.source_url.scheme != "https"
            or self.source_url.username
            or self.source_url.password
        ):
            raise ValueError("Source must be HTTPS without embedded credentials")
        if any(
            not value.is_finite() or value < 0 or value > 100 for value in self.categories.values()
        ):
            raise ValueError("Shareholding percentages must be finite and between 0 and 100")
        if sum(self.categories.values()) > Decimal("100.01"):
            raise ValueError("Disjoint shareholding categories cannot exceed 100 percent")
        if any(not key.strip() or len(key) > 80 for key in self.categories):
            raise ValueError("Category names must be nonempty and bounded")
        return self


class ResearchPreferences(BaseModel):
    home_view: Literal["overview", "watchlists", "portfolio"] = "overview"
    news_sort: Literal["newest", "oldest"] = "newest"
    statement_scope: Literal["consolidated", "standalone"] = "consolidated"
    default_horizon: Literal[1, 5, 20] = 5


class ReportQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
