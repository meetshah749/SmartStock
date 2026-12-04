from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class WatchlistInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if not value or any(ord(char) < 32 for char in value):
            raise ValueError("Enter a non-empty name without control characters")
        return value


class WatchlistMemberInput(BaseModel):
    symbol: str = Field(min_length=1, max_length=80, pattern=r"^[A-Za-z0-9&._ -]+$")
    exchange: Literal["NSE", "BSE"] = "NSE"


class InstrumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    exchange: str
    symbol: str
    company_name: str
    isin: str | None
    provider_key: str | None
    metadata_source: str


class MemberOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    instrument: InstrumentOut
    created_at: datetime


class WatchlistOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    created_at: datetime
    items: list[MemberOut]
