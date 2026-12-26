import pytest

from patterns.state import order_table
from patterns.state.order import InvalidTransition, Order
from patterns.state.order_table import Action, Status, allowed_actions, next_status


def test_happy_path():
    order = Order("A-1")
    order.pay()
    order.ship("TRACK-1")
    order.deliver()
    assert order.status == "delivered"
    assert order.history == ["pending", "paid", "shipped", "delivered"]
    assert order.tracking_number == "TRACK-1"


def test_cancel_before_payment_needs_no_refund():
    order = Order("A-2")
    order.cancel()
    assert order.status == "cancelled"
    assert order.refunded is False


def test_cancel_after_payment_refunds():
    order = Order("A-3")
    order.pay()
    order.cancel()
    assert order.status == "cancelled"
    assert order.refunded is True


def test_cannot_ship_before_payment():
    order = Order("A-4")
    with pytest.raises(InvalidTransition, match="Can't ship an order that is pending"):
        order.ship("TRACK-4")
    assert order.status == "pending"


def test_cannot_cancel_once_shipped():
    order = Order("A-5")
    order.pay()
    order.ship("TRACK-5")
    with pytest.raises(InvalidTransition):
        order.cancel()


def test_terminal_states_refuse_everything():
    order = Order("A-6")
    order.cancel()
    for action in (order.pay, order.deliver, order.cancel):
        with pytest.raises(InvalidTransition):
            action()


def test_ship_requires_tracking_number():
    order = Order("A-7")
    order.pay()
    with pytest.raises(ValueError):
        order.ship("")
    assert order.status == "paid"


def test_table_form_happy_path():
    status = Status.PENDING
    for action in (Action.PAY, Action.SHIP, Action.DELIVER):
        status = next_status(status, action)
    assert status is Status.DELIVERED


def test_table_form_refuses_invalid_move():
    with pytest.raises(order_table.InvalidTransition):
        next_status(Status.SHIPPED, Action.CANCEL)


def test_table_form_lists_allowed_actions():
    assert allowed_actions(Status.PAID) == {Action.SHIP, Action.CANCEL}
    assert allowed_actions(Status.DELIVERED) == set()
