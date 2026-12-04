"""Publication-aware statement normalization; no provider or invented data fallback."""

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from types import MappingProxyType
from typing import Literal, Mapping
from urllib.parse import urlparse


def decimal_value(value) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise ValueError("Boolean is not a financial amount")
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError) as error:
        raise ValueError("Invalid financial amount") from error
    if not amount.is_finite():
        raise ValueError("Financial amount must be finite")
    return amount


@dataclass(frozen=True)
class Statement:
    instrument_id: str
    kind: Literal["income", "balance_sheet", "cash_flow"]
    period_type: Literal["annual", "quarterly"]
    period_start: date
    period_end: date
    published_at: datetime
    currency: str
    scale: Decimal
    scope: Literal["consolidated", "standalone"]
    provider: str
    source_url: str
    version: str
    values: Mapping[str, Decimal | None]

    def __post_init__(self):
        if self.kind not in {"income", "balance_sheet", "cash_flow"} or self.period_type not in {
            "annual",
            "quarterly",
        }:
            raise ValueError("Unsupported statement or period type")
        if self.scope not in {"consolidated", "standalone"}:
            raise ValueError("Statement scope is required")
        if not all(
            isinstance(value, str) and value.strip()
            for value in [self.instrument_id, self.provider, self.version]
        ):
            raise ValueError("Instrument identity, provider and version are required")
        if self.period_start > self.period_end:
            raise ValueError("Invalid statement period")
        days = (self.period_end - self.period_start).days + 1
        if not (330 <= days <= 380 if self.period_type == "annual" else 75 <= days <= 105):
            raise ValueError("Unsupported fiscal period duration")
        if self.published_at.tzinfo is None or self.published_at.date() < self.period_end:
            raise ValueError("Publication must be timezone-aware and follow the period")
        if len(self.currency) != 3 or not self.currency.isalpha() or not self.currency.isupper():
            raise ValueError("Explicit currency code is required")
        scale = decimal_value(self.scale)
        if scale is None or scale <= 0:
            raise ValueError("Positive statement scale is required")
        parsed = urlparse(self.source_url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Explicit HTTPS source URL is required")
        object.__setattr__(self, "scale", scale)
        # Copy and normalize input so later caller mutation cannot alter the snapshot.
        object.__setattr__(
            self,
            "values",
            MappingProxyType({key: decimal_value(value) for key, value in self.values.items()}),
        )

    def amount(self, field: str) -> Decimal | None:
        value = self.values.get(field)
        return value * self.scale if value is not None else None


def percent(numerator: Decimal | None, denominator: Decimal | None) -> Decimal | None:
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return numerator / denominator * 100


def margins(statement: Statement) -> dict[str, Decimal | None]:
    if statement.kind != "income":
        raise ValueError("Margins require an income statement")
    revenue = statement.amount("revenue")
    return {
        name: percent(statement.amount(field), revenue)
        for name, field in [
            ("operating_margin_percent", "operating_profit"),
            ("net_margin_percent", "net_income"),
        ]
    }


def year_over_year(current: Statement, previous: Statement, field: str) -> Decimal | None:
    identity = ("instrument_id", "kind", "period_type", "scope", "currency")
    if any(getattr(current, key) != getattr(previous, key) for key in identity):
        raise ValueError("Incompatible statements cannot be compared")
    gap = (current.period_end - previous.period_end).days
    duration_difference = abs(
        (current.period_end - current.period_start).days
        - (previous.period_end - previous.period_start).days
    )
    if not 350 <= gap <= 380 or duration_difference > 7:
        raise ValueError("Growth requires matching year-over-year fiscal periods")
    now, before = current.amount(field), previous.amount(field)
    return percent(now - before, before) if now is not None and before is not None else None


def return_on_average_equity(net_income, opening_equity, closing_equity) -> Decimal | None:
    income, opening, closing = map(decimal_value, (net_income, opening_equity, closing_equity))
    if opening is None or closing is None or opening <= 0 or closing <= 0:
        return None
    return percent(income, (opening + closing) / 2)


def available_as_of(statements: list[Statement], as_of: datetime) -> list[Statement]:
    if as_of.tzinfo is None:
        raise ValueError("Historical cutoff must be timezone-aware")
    # Select the latest published revision per period only from records known by cutoff.
    selected = {}
    for statement in statements:
        if statement.published_at > as_of:
            continue
        key = (
            statement.instrument_id,
            statement.kind,
            statement.period_type,
            statement.period_start,
            statement.period_end,
            statement.scope,
            statement.currency,
        )
        previous = selected.get(key)
        if (
            previous is not None
            and statement.published_at == previous.published_at
            and statement != previous
        ):
            raise ValueError("Conflicting statement revisions have the same publication time")
        if previous is None or statement.published_at > previous.published_at:
            selected[key] = statement
    return sorted(selected.values(), key=lambda row: (row.period_end, row.instrument_id, row.kind))
