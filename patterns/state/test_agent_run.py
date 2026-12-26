import pytest

from patterns.state import agent_run_table
from patterns.state.agent_run import AgentRun, InvalidTransition, ToolCall, fake_tools
from patterns.state.agent_run_table import Event, Status, allowed_events, next_status

SEARCH = ToolCall("search", {"q": "flights"})
BOOK = ToolCall("book", {"flight": "TP123"}, needs_approval=True)


class RecordingTools:
    """A fake tool executor that records calls and can be told to fail."""

    def __init__(self, fail_on: str | None = None) -> None:
        self.calls: list[str] = []
        self.fail_on = fail_on

    def __call__(self, call: ToolCall) -> str:
        self.calls.append(call.tool)
        if call.tool == self.fail_on:
            raise RuntimeError("tool timed out")
        return f"{call.tool} ok"


def test_safe_plan_runs_to_completion():
    tools = RecordingTools()
    run = AgentRun(execute_tool=tools)
    run.set_plan([SEARCH, ToolCall("summarise")])
    run.step()
    run.step()
    assert run.status == "completed"
    assert tools.calls == ["search", "summarise"]
    assert run.history == ["planning", "running", "completed"]


def test_risky_tool_pauses_for_approval_and_does_not_run_yet():
    tools = RecordingTools()
    run = AgentRun(execute_tool=tools)
    run.set_plan([BOOK])
    run.step()
    assert run.status == "awaiting_approval"
    assert tools.calls == []


def test_approval_runs_the_tool_and_continues():
    tools = RecordingTools()
    run = AgentRun(execute_tool=tools)
    run.set_plan([BOOK, ToolCall("email_receipt")])
    run.step()
    run.approve()
    assert run.status == "running"
    assert tools.calls == ["book"]
    run.step()
    assert run.status == "completed"


def test_rejection_cancels_without_running_the_tool():
    tools = RecordingTools()
    run = AgentRun(execute_tool=tools)
    run.set_plan([BOOK])
    run.step()
    run.reject("too expensive")
    assert run.status == "cancelled"
    assert tools.calls == []
    assert run.log == ["rejected book: too expensive"]


def test_tool_error_fails_the_run():
    run = AgentRun(execute_tool=RecordingTools(fail_on="search"))
    run.set_plan([SEARCH, ToolCall("summarise")])
    run.step()
    assert run.status == "failed"
    assert "search failed: tool timed out" in run.log


def test_cannot_step_before_planning():
    run = AgentRun(execute_tool=fake_tools)
    with pytest.raises(InvalidTransition, match="Can't step a run that is planning"):
        run.step()


def test_cannot_approve_unless_waiting():
    run = AgentRun(execute_tool=fake_tools)
    run.set_plan([SEARCH])
    with pytest.raises(InvalidTransition):
        run.approve()


def test_empty_plan_is_rejected():
    run = AgentRun(execute_tool=fake_tools)
    with pytest.raises(ValueError):
        run.set_plan([])
    assert run.status == "planning"


@pytest.mark.parametrize("pause_for_approval", [False, True])
def test_cancel_works_from_any_live_stage(pause_for_approval):
    run = AgentRun(execute_tool=fake_tools)
    run.set_plan([BOOK if pause_for_approval else SEARCH, SEARCH])
    if pause_for_approval:
        run.step()
    run.cancel()
    assert run.status == "cancelled"


def test_final_states_refuse_everything():
    run = AgentRun(execute_tool=fake_tools)
    run.set_plan([SEARCH])
    run.step()
    assert run.status == "completed"
    for action in (run.step, run.approve, run.cancel, lambda: run.set_plan([SEARCH])):
        with pytest.raises(InvalidTransition):
            action()


def test_table_form_happy_path_with_approval():
    status = Status.PLANNING
    for event in (Event.PLAN_READY, Event.NEEDS_APPROVAL, Event.APPROVED, Event.LAST_STEP_DONE):
        status = next_status(status, event)
    assert status is Status.COMPLETED


def test_table_form_refuses_invalid_move():
    with pytest.raises(agent_run_table.InvalidTransition):
        next_status(Status.COMPLETED, Event.CANCEL)


def test_table_form_lists_allowed_events():
    assert allowed_events(Status.AWAITING_APPROVAL) == {Event.APPROVED, Event.REJECTED, Event.CANCEL}
    assert allowed_events(Status.FAILED) == set()
