"""The lightweight form of State: an Enum and a transition table.

When states only differ in *which* moves are allowed, and carry no
behaviour of their own, a table is clearer than a class per state. Move
to the class form when states start doing different work (refunds,
notifications, validation), because that logic would otherwise creep
back into if/elif branches around the table.

Run it:  python -m patterns.state.order_table
"""

from __future__ import annotations

from enum import StrEnum


class Status(StrEnum):
    PENDING = "pending"
    PAID = "paid"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class Action(StrEnum):
    PAY = "pay"
    SHIP = "ship"
    DELIVER = "deliver"
    CANCEL = "cancel"


TRANSITIONS: dict[tuple[Status, Action], Status] = {
    (Status.PENDING, Action.PAY): Status.PAID,
    (Status.PENDING, Action.CANCEL): Status.CANCELLED,
    (Status.PAID, Action.SHIP): Status.SHIPPED,
    (Status.PAID, Action.CANCEL): Status.CANCELLED,
    (Status.SHIPPED, Action.DELIVER): Status.DELIVERED,
}


class InvalidTransition(Exception):
    pass


def next_status(current: Status, action: Action) -> Status:
    try:
        return TRANSITIONS[(current, action)]
    except KeyError:
        raise InvalidTransition(f"Can't {action} an order that is {current}") from None


def allowed_actions(current: Status) -> set[Action]:
    return {action for (status, action) in TRANSITIONS if status == current}


if __name__ == "__main__":
    status = Status.PENDING
    for action in (Action.PAY, Action.SHIP, Action.DELIVER):
        status = next_status(status, action)
        print(f"{action} -> {status}")
