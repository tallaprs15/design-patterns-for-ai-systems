from decimal import Decimal

import pytest

from patterns.strategy import shipping, shipping_functions
from patterns.strategy.shipping import (
    DomesticShipping,
    EuropeShipping,
    InternationalShipping,
    Parcel,
    shipping_cost,
    strategy_for,
)

PARCEL = Parcel(weight_kg=Decimal("7"), declared_value=Decimal("150"))


def test_domestic_flat_rate_under_limit():
    light = Parcel(weight_kg=Decimal("2"), declared_value=Decimal("40"))
    assert DomesticShipping().cost(light) == Decimal("6.00")


def test_domestic_charges_extra_weight():
    assert DomesticShipping().cost(PARCEL) == Decimal("8.40")


def test_europe_rule():
    assert EuropeShipping().cost(PARCEL) == Decimal("29.50")


def test_international_includes_insurance():
    assert InternationalShipping().cost(PARCEL) == Decimal("49.50")


@pytest.mark.parametrize(
    ("country", "expected_type"),
    [("US", DomesticShipping), ("de", EuropeShipping), ("JP", InternationalShipping)],
)
def test_registry_picks_the_right_strategy(country, expected_type):
    assert isinstance(strategy_for(country), expected_type)


def test_adding_a_destination_does_not_touch_existing_rules(monkeypatch):
    class FlatRateCanada:
        def cost(self, parcel: Parcel) -> Decimal:
            return Decimal("15.00")

    monkeypatch.setitem(shipping.STRATEGIES, "CA", FlatRateCanada())
    assert shipping_cost(PARCEL, "CA") == Decimal("15.00")
    assert shipping_cost(PARCEL, "US") == Decimal("8.40")


@pytest.mark.parametrize("country", ["US", "DE", "FR", "NL", "JP", "BR"])
def test_function_form_matches_class_form(country):
    assert shipping_functions.shipping_cost(PARCEL, country) == shipping_cost(PARCEL, country)
