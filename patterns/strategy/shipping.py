"""Strategy pattern: shipping cost rules per destination.

Each destination's pricing rule lives in its own small class behind one
interface (``ShippingStrategy``). A registry (a plain dict) picks the
strategy, so adding a destination means adding one class and one entry,
without touching the rules that already work.

Run it:  python -m patterns.strategy.shipping
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Protocol

CENT = Decimal("0.01")


def money(value: Decimal) -> Decimal:
    """Round to cents the way a till would."""
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Parcel:
    weight_kg: Decimal
    declared_value: Decimal


class ShippingStrategy(Protocol):
    """Every shipping rule answers one question: what does this parcel cost?"""

    def cost(self, parcel: Parcel) -> Decimal: ...


class DomesticShipping:
    """Flat rate up to 5 kg, then a per-kg charge."""

    FLAT = Decimal("6.00")
    FLAT_LIMIT_KG = Decimal("5")
    PER_EXTRA_KG = Decimal("1.20")

    def cost(self, parcel: Parcel) -> Decimal:
        extra_kg = max(Decimal(0), parcel.weight_kg - self.FLAT_LIMIT_KG)
        return money(self.FLAT + extra_kg * self.PER_EXTRA_KG)


class EuropeShipping:
    """Base fee plus a per-kg charge."""

    BASE = Decimal("12.00")
    PER_KG = Decimal("2.50")

    def cost(self, parcel: Parcel) -> Decimal:
        return money(self.BASE + parcel.weight_kg * self.PER_KG)


class InternationalShipping:
    """Base fee, per-kg charge and insurance at 1% of the declared value."""

    BASE = Decimal("20.00")
    PER_KG = Decimal("4.00")
    INSURANCE_RATE = Decimal("0.01")

    def cost(self, parcel: Parcel) -> Decimal:
        insurance = parcel.declared_value * self.INSURANCE_RATE
        return money(self.BASE + parcel.weight_kg * self.PER_KG + insurance)


# The "factory" is just a dictionary. Strategies here hold no state,
# so one shared instance per rule is enough.
_EUROPE = EuropeShipping()
STRATEGIES: dict[str, ShippingStrategy] = {
    "US": DomesticShipping(),
    "DE": _EUROPE,
    "FR": _EUROPE,
    "NL": _EUROPE,
}
DEFAULT_STRATEGY: ShippingStrategy = InternationalShipping()


def strategy_for(country_code: str) -> ShippingStrategy:
    """Pick the rule for a destination. Anything unlisted ships internationally."""
    return STRATEGIES.get(country_code.upper(), DEFAULT_STRATEGY)


def shipping_cost(parcel: Parcel, country_code: str) -> Decimal:
    """The caller never changes when a new destination is added."""
    return strategy_for(country_code).cost(parcel)


if __name__ == "__main__":
    parcel = Parcel(weight_kg=Decimal("7"), declared_value=Decimal("150"))
    for country in ("US", "DE", "JP"):
        print(f"{country}: {shipping_cost(parcel, country)}")
