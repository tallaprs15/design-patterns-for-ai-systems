# State

**Family:** behavioral (Gang of Four)

## The problem

An order moves through stages: pending, paid, shipped, delivered, or
cancelled along the way. What you can do depends on the stage: you can
only ship a paid order, and you can't cancel one that has shipped. The
usual first version checks a status field everywhere:

```python
def ship(self, tracking):
    if self.status == "pending":
        raise ValueError("Not paid yet")
    elif self.status in ("shipped", "delivered", "cancelled"):
        raise ValueError(f"Already {self.status}")
    ...
```

Every new stage or rule adds a branch to every method.

## The pattern

Each stage is its own class with the same methods. The order hands every
action to its current state, and a state moves the order on to the next
one.

```python
class Paid(OrderState):
    def ship(self, order, tracking_number):
        order.tracking_number = tracking_number
        order.transition_to(Shipped())

class Order:
    def ship(self, tracking_number):
        self.state.ship(self, tracking_number)
```

Anything a state doesn't allow falls through to the base class, which
refuses it with a clear error.

- [`order.py`](order.py): the class-per-state form.
- [`order_table.py`](order_table.py): the lightweight form, an `Enum` and a transition table.
- [`test_order.py`](test_order.py): tests for both.

## Diagram

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Pending
    Pending --> Paid : pay
    Pending --> Cancelled : cancel
    Paid --> Shipped : ship
    Paid --> Cancelled : cancel (refund)
    Shipped --> Delivered : deliver
    Delivered --> [*]
    Cancelled --> [*]
```

Any arrow that isn't drawn is refused with `InvalidTransition`.

## Class form or table form?

If states only differ in which moves are allowed, a transition table is
shorter and easy to read. Once states start doing different work (a
refund on cancel, a notification on ship), use classes, or that logic
drifts back into `if/elif` around the table.

## When to use it

- A status field that many methods check before doing anything.
- A growing list of "can't do X when status is Y" rules.
- The object moves through a lifecycle, and its behaviour should change as it does.

## Look-alikes

- **State vs Strategy.** Both are classes behind one interface. The difference is who switches. With [Strategy](../strategy/), the caller picks once, from outside, and it stays. With State, the object switches itself as things happen to it.
- **State vs Router.** A [Router](../router/) is for messy input, such as free text, that has to be classified first. Clean actions like "ship" go straight to the current state's method. No router needed.

## Run it

```bash
python -m patterns.state.order
pytest patterns/state
```
