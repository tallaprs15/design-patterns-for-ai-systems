"""The Pythonic form of Strategy: plain functions in a dict.

When a strategy has one method and no state, a class adds ceremony and
nothing else. Python functions are first-class objects, so a function
*is* a strategy. Reach for classes again when a strategy needs
configuration, several methods or its own state.

Run it:  python -m patterns.strategy.shipping_functions
"""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal

from patterns.strategy.shipping import Parcel, money

ShippingRule = Callable[[Parcel], Decimal]


def domestic(parcel: Parcel) -> Decimal:
    extra_kg = max(Decimal(0), parcel.weight_kg - Decimal("5"))
    return money(Decimal("6.00") + extra_kg * Decimal("1.20"))


def europe(parcel: Parcel) -> Decimal:
    return money(Decimal("12.00") + parcel.weight_kg * Decimal("2.50"))


def international(parcel: Parcel) -> Decimal:
    insurance = parcel.declared_value * Decimal("0.01")
    return money(Decimal("20.00") + parcel.weight_kg * Decimal("4.00") + insurance)


RULES: dict[str, ShippingRule] = {
    "US": domestic,
    "DE": europe,
    "FR": europe,
    "NL": europe,
}


def shipping_cost(parcel: Parcel, country_code: str) -> Decimal:
    rule = RULES.get(country_code.upper(), international)
    return rule(parcel)


if __name__ == "__main__":
    parcel = Parcel(weight_kg=Decimal("7"), declared_value=Decimal("150"))
    for country in ("US", "DE", "JP"):
        print(f"{country}: {shipping_cost(parcel, country)}")
