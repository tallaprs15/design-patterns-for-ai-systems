"""The lightweight form of State: an Enum and a transition table.

When stages only differ in *which* moves are allowed and carry no
behaviour of their own, a table is clearer than a class per stage. It is
also easy to persist: store the status string, reload it, and the table
still tells you what is allowed. Move to the class form when stages start
doing different work (running tools, logging a rejection), because that
logic otherwise creeps back into if/elif branches around the table.

Run it:  python -m patterns.state.agent_run_table
"""

from __future__ import annotations

from enum import StrEnum


class Status(StrEnum):
    PLANNING = "planning"
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class Event(StrEnum):
    PLAN_READY = "plan_ready"
    NEEDS_APPROVAL = "needs_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    LAST_STEP_DONE = "last_step_done"
    TOOL_ERROR = "tool_error"
    CANCEL = "cancel"


TRANSITIONS: dict[tuple[Status, Event], Status] = {
    (Status.PLANNING, Event.PLAN_READY): Status.RUNNING,
    (Status.RUNNING, Event.NEEDS_APPROVAL): Status.AWAITING_APPROVAL,
    (Status.RUNNING, Event.LAST_STEP_DONE): Status.COMPLETED,
    (Status.RUNNING, Event.TOOL_ERROR): Status.FAILED,
    (Status.AWAITING_APPROVAL, Event.APPROVED): Status.RUNNING,
    (Status.AWAITING_APPROVAL, Event.REJECTED): Status.CANCELLED,
}
for _status in (Status.PLANNING, Status.RUNNING, Status.AWAITING_APPROVAL):
    TRANSITIONS[(_status, Event.CANCEL)] = Status.CANCELLED


class InvalidTransition(Exception):
    pass


def next_status(current: Status, event: Event) -> Status:
    try:
        return TRANSITIONS[(current, event)]
    except KeyError:
        raise InvalidTransition(f"{event} isn't allowed when a run is {current}") from None


def allowed_events(current: Status) -> set[Event]:
    return {event for (status, event) in TRANSITIONS if status == current}


if __name__ == "__main__":
    status = Status.PLANNING
    for event in (Event.PLAN_READY, Event.NEEDS_APPROVAL, Event.APPROVED, Event.LAST_STEP_DONE):
        status = next_status(status, event)
        print(f"{event} -> {status}")
