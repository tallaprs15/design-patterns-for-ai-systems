"""State pattern: an order that changes behaviour as it moves through its lifecycle.

pending -> paid -> shipped -> delivered, and cancelled from pending or paid.

Each stage is its own class with the same methods. The order hands every
action to its current state, and the state decides whether the action is
allowed and which state comes next. No method on ``Order`` checks a
status field.

Run it:  python -m patterns.state.order
"""

from __future__ import annotations

from dataclasses import dataclass, field


class InvalidTransition(Exception):
    """Raised when an action isn't allowed in the order's current state."""


class OrderState:
    """Base state: every action is refused unless a state allows it."""

    name = "base"

    def pay(self, order: Order) -> None:
        self._refuse("pay")

    def ship(self, order: Order, tracking_number: str) -> None:
        self._refuse("ship")

    def deliver(self, order: Order) -> None:
        self._refuse("deliver")

    def cancel(self, order: Order) -> None:
        self._refuse("cancel")

    def _refuse(self, action: str) -> None:
        raise InvalidTransition(f"Can't {action} an order that is {self.name}")

    def __repr__(self) -> str:
        return f"<{type(self).__name__}>"


class Pending(OrderState):
    name = "pending"

    def pay(self, order: Order) -> None:
        order.transition_to(Paid())

    def cancel(self, order: Order) -> None:
        order.transition_to(Cancelled())


class Paid(OrderState):
    name = "paid"

    def ship(self, order: Order, tracking_number: str) -> None:
        if not tracking_number:
            raise ValueError("A shipped order needs a tracking number")
        order.tracking_number = tracking_number
        order.transition_to(Shipped())

    def cancel(self, order: Order) -> None:
        order.refunded = True
        order.transition_to(Cancelled())


class Shipped(OrderState):
    name = "shipped"

    def deliver(self, order: Order) -> None:
        order.transition_to(Delivered())


class Delivered(OrderState):
    name = "delivered"


class Cancelled(OrderState):
    name = "cancelled"


@dataclass
class Order:
    order_id: str
    state: OrderState = field(default_factory=Pending)
    tracking_number: str | None = None
    refunded: bool = False
    history: list[str] = field(default_factory=lambda: ["pending"])

    # Public actions only delegate. The current state does the deciding.
    def pay(self) -> None:
        self.state.pay(self)

    def ship(self, tracking_number: str) -> None:
        self.state.ship(self, tracking_number)

    def deliver(self) -> None:
        self.state.deliver(self)

    def cancel(self) -> None:
        self.state.cancel(self)

    def transition_to(self, new_state: OrderState) -> None:
        self.state = new_state
        self.history.append(new_state.name)

    @property
    def status(self) -> str:
        return self.state.name


if __name__ == "__main__":
    order = Order("A-1001")
    order.pay()
    order.ship("TRACK-42")
    order.deliver()
    print(" -> ".join(order.history))
    try:
        order.cancel()
    except InvalidTransition as exc:
        print(exc)
