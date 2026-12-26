# Strategy

**Family:** behavioral (Gang of Four)

## The problem

A checkout works out shipping with one growing `if/elif` chain:

```python
def shipping_cost(parcel, country):
    if country == "US":
        ...  # flat rate, then per kg
    elif country in ("DE", "FR", "NL"):
        ...  # base fee plus per kg
    else:
        ...  # international, with insurance
```

Every new destination means editing the one function that every other
destination depends on, so a new case can quietly break a working one.

## The pattern

Put each variant in its own small class behind one shared interface, and
let a registry (often just a dictionary) choose which one to use. The
caller never changes.

```python
class ShippingStrategy(Protocol):
    def cost(self, parcel: Parcel) -> Decimal: ...

STRATEGIES = {"US": DomesticShipping(), "DE": EuropeShipping(), ...}

def shipping_cost(parcel, country):
    return STRATEGIES.get(country, InternationalShipping()).cost(parcel)
```

Adding Canada is one new class and one dictionary line. The US rule is
never touched.

- [`shipping.py`](shipping.py): class-based strategies behind a `Protocol`.
- [`shipping_functions.py`](shipping_functions.py): the Pythonic form, plain functions in a dict.
- [`test_shipping.py`](test_shipping.py): tests for both, including that they agree.

## Diagram

```mermaid
classDiagram
    direction LR
    class ShippingStrategy {
        <<Protocol>>
        +cost(parcel) Decimal
    }
    class DomesticShipping {
        +cost(parcel) Decimal
    }
    class EuropeShipping {
        +cost(parcel) Decimal
    }
    class InternationalShipping {
        +cost(parcel) Decimal
    }
    class Checkout {
        +shipping_cost(parcel, country)
    }
    ShippingStrategy <|.. DomesticShipping
    ShippingStrategy <|.. EuropeShipping
    ShippingStrategy <|.. InternationalShipping
    Checkout --> ShippingStrategy : picks one from STRATEGIES
```

## The Pythonic form

When a strategy has one method and no state, a function is enough:
`RULES = {"US": domestic, "DE": europe}`. Use classes when a strategy
needs configuration, more than one method, or state of its own.

## When to use it

- A growing `if/elif` or `match` on a type, mode, region or name, especially one that every new case has to edit.
- You want to add variants without retesting the ones that already work.
- The variant is chosen once, by the caller, from outside.

## Look-alikes

- **Strategy vs Factory.** Strategy is the family of interchangeable classes. The factory only decides which one to hand back. They usually travel together, as here.
- **Strategy vs State.** Both put behaviour behind one interface. With Strategy the caller picks once and it stays. With State the object switches itself as things happen to it. See [State](../state/).
- **Strategy vs Router.** When the choice comes from messy input such as free text, a [Router](../router/) turns it into a clean key first, then a Strategy does the work.

## Run it

```bash
python -m patterns.strategy.shipping
pytest patterns/strategy
```
