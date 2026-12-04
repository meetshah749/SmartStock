from dataclasses import replace
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from smartstock_ml.fundamentals import (
    Statement,
    available_as_of,
    margins,
    return_on_average_equity,
    year_over_year,
)


def fixture(**overrides):
    values = dict(
        instrument_id="canonical-fixture-instrument",
        kind="income",
        period_type="annual",
        period_start=date(2025, 4, 1),
        period_end=date(2026, 3, 31),
        published_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
        currency="INR",
        scale=Decimal("10000000"),
        scope="consolidated",
        provider="Labelled test fixture",
        source_url="https://example.com/explicit-fixture-report",
        version="fixture-v1",
        values={"revenue": "120", "operating_profit": "30", "net_income": "12"},
    )
    return Statement(**(values | overrides))


def test_decimal_scale_and_independently_computed_margins():
    statement = fixture()
    assert statement.amount("revenue") == Decimal("1200000000")
    assert margins(statement) == {
        "operating_margin_percent": Decimal("25"),
        "net_margin_percent": Decimal("10"),
    }
    assert return_on_average_equity("30", "100", "200") == Decimal("20")
    assert return_on_average_equity("30", None, "200") is None
    assert (
        margins(fixture(values={"revenue": "0", "net_income": "12"}))["net_margin_percent"] is None
    )
    assert margins(fixture(values={"revenue": "100"}))["net_margin_percent"] is None


def test_growth_normalizes_scale_and_requires_comparable_periods():
    current = fixture()
    previous = fixture(
        period_start=date(2024, 4, 1),
        period_end=date(2025, 3, 31),
        published_at=datetime(2025, 5, 1, tzinfo=timezone.utc),
        scale=Decimal("1"),
        values={"revenue": "1000000000"},
    )
    assert year_over_year(current, previous, "revenue") == Decimal("20")
    assert year_over_year(current, replace(previous, values={"revenue": "0"}), "revenue") is None
    assert year_over_year(current, replace(previous, values={"revenue": "-1"}), "revenue") is None
    for change in [
        dict(scope="standalone"),
        dict(currency="USD"),
        dict(instrument_id="other"),
        dict(period_start=date(2025, 4, 1), period_end=date(2026, 3, 31)),
    ]:
        with pytest.raises(ValueError):
            year_over_year(current, replace(previous, **change), "revenue")


def test_historical_cutoff_excludes_future_restatements_and_preserves_snapshot():
    original = fixture()
    revised = replace(
        original,
        published_at=datetime(2026, 8, 1, tzinfo=timezone.utc),
        version="fixture-v2",
        values={"revenue": "130"},
    )
    assert available_as_of([revised, original], datetime(2026, 4, 1, tzinfo=timezone.utc)) == []
    assert available_as_of([revised, original], datetime(2026, 6, 1, tzinfo=timezone.utc)) == [
        original
    ]
    assert available_as_of([original, revised], datetime(2026, 9, 1, tzinfo=timezone.utc)) == [
        revised
    ]
    source = {"revenue": "120"}
    snapshot = fixture(values=source)
    source["revenue"] = "999"
    assert snapshot.amount("revenue") == Decimal("1200000000")
    with pytest.raises(TypeError):
        snapshot.values["revenue"] = Decimal("1")
    conflict = replace(original, values={"revenue": "999"})
    with pytest.raises(ValueError):
        available_as_of([original, conflict], datetime(2026, 9, 1, tzinfo=timezone.utc))


@pytest.mark.parametrize(
    "change",
    [
        dict(values={"revenue": "NaN"}),
        dict(scale=0),
        dict(published_at=datetime(2026, 5, 1)),
        dict(currency=""),
        dict(source_url="javascript:fixture"),
        dict(period_start=date(2026, 4, 1)),
        dict(values={"revenue": True}),
    ],
)
def test_invalid_source_period_and_values_are_rejected(change):
    with pytest.raises(ValueError):
        fixture(**change)
