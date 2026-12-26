"""State pattern: the lifecycle of an AI agent run.

An agent run moves through stages:

    planning -> running -> (awaiting_approval -> running)* -> completed
                       \\-> failed        any non-final stage -> cancelled

What the run may do depends on the stage. It can only execute tools
while running. A risky tool call (sending an email, spending money)
pauses the run until a human approves or rejects it. Once completed,
failed or cancelled, nothing else is allowed.

Each stage is its own class with the same methods. The run hands every
action to its current state, and the state decides whether the action is
allowed and which state comes next. No method on ``AgentRun`` checks a
status field.

Run it:  python -m patterns.state.agent_run
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field


class InvalidTransition(Exception):
    """Raised when an action isn't allowed in the run's current state."""


@dataclass(frozen=True)
class ToolCall:
    tool: str
    args: dict[str, str] = field(default_factory=dict)
    needs_approval: bool = False


ToolExecutor = Callable[[ToolCall], str]


class RunState:
    """Base state: every action is refused unless a state allows it."""

    name = "base"

    def set_plan(self, run: AgentRun, steps: list[ToolCall]) -> None:
        self._refuse("set a plan for")

    def step(self, run: AgentRun) -> None:
        self._refuse("step")

    def approve(self, run: AgentRun) -> None:
        self._refuse("approve")

    def reject(self, run: AgentRun, reason: str) -> None:
        self._refuse("reject")

    def cancel(self, run: AgentRun) -> None:
        run.transition_to(Cancelled())

    def _refuse(self, action: str) -> None:
        raise InvalidTransition(f"Can't {action} a run that is {self.name}")


class Planning(RunState):
    name = "planning"

    def set_plan(self, run: AgentRun, steps: list[ToolCall]) -> None:
        if not steps:
            raise ValueError("A plan needs at least one step")
        run.pending = list(steps)
        run.transition_to(Running())


class Running(RunState):
    name = "running"

    def step(self, run: AgentRun) -> None:
        call = run.pending[0]
        if call.needs_approval:
            run.transition_to(AwaitingApproval())
            return
        run.execute_next()


class AwaitingApproval(RunState):
    """A human has to look at the next tool call before it runs."""

    name = "awaiting_approval"

    def approve(self, run: AgentRun) -> None:
        run.transition_to(Running())
        run.execute_next()

    def reject(self, run: AgentRun, reason: str) -> None:
        run.log.append(f"rejected {run.pending[0].tool}: {reason}")
        run.transition_to(Cancelled())


class _Final(RunState):
    def cancel(self, run: AgentRun) -> None:
        self._refuse("cancel")


class Completed(_Final):
    name = "completed"


class Failed(_Final):
    name = "failed"


class Cancelled(_Final):
    name = "cancelled"


@dataclass
class AgentRun:
    execute_tool: ToolExecutor
    state: RunState = field(default_factory=Planning)
    pending: list[ToolCall] = field(default_factory=list)
    results: list[str] = field(default_factory=list)
    log: list[str] = field(default_factory=list)
    history: list[str] = field(default_factory=lambda: ["planning"])

    # Public actions only delegate. The current state does the deciding.
    def set_plan(self, steps: list[ToolCall]) -> None:
        self.state.set_plan(self, steps)

    def step(self) -> None:
        self.state.step(self)

    def approve(self) -> None:
        self.state.approve(self)

    def reject(self, reason: str) -> None:
        self.state.reject(self, reason)

    def cancel(self) -> None:
        self.state.cancel(self)

    @property
    def status(self) -> str:
        return self.state.name

    def transition_to(self, new_state: RunState) -> None:
        self.state = new_state
        self.history.append(new_state.name)

    def execute_next(self) -> None:
        """Run the next tool. Called by states, never by the outside world."""
        call = self.pending.pop(0)
        try:
            self.results.append(self.execute_tool(call))
        except Exception as exc:  # a tool failure ends the run, it doesn't crash the app
            self.log.append(f"{call.tool} failed: {exc}")
            self.transition_to(Failed())
            return
        if not self.pending:
            self.transition_to(Completed())


def fake_tools(call: ToolCall) -> str:
    """Stand-in tools so the demo runs offline."""
    return f"{call.tool}({', '.join(f'{k}={v}' for k, v in call.args.items())}) ok"


if __name__ == "__main__":
    run = AgentRun(execute_tool=fake_tools)
    run.set_plan([
        ToolCall("search_flights", {"to": "Lisbon"}),
        ToolCall("book_flight", {"flight": "TP123"}, needs_approval=True),
    ])
    run.step()            # search runs
    run.step()            # booking pauses for a human
    print("status:", run.status)
    run.approve()         # human says yes, booking runs
    print(" -> ".join(run.history))
    print(run.results)
