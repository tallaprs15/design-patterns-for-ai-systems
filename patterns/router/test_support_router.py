import pytest

from patterns.router.support_router import (
    DEFAULT_HANDLERS,
    KeywordModel,
    RouteDecision,
    SupportRouter,
    ask_to_clarify,
    billing,
)


class FakeModel:
    """Replays scripted replies and records every prompt it was sent."""

    def __init__(self, *replies: str) -> None:
        self.replies = list(replies)
        self.prompts: list[str] = []

    def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.replies.pop(0)


def test_valid_reply_routes_to_matching_strategy():
    model = FakeModel('{"intent": "billing", "reason": "double charge"}')
    router = SupportRouter(model, DEFAULT_HANDLERS)
    assert router.handle("I was charged twice") == billing("")
    assert len(model.prompts) == 1


def test_prompt_lists_the_closed_set_of_intents():
    model = FakeModel('{"intent": "shipping"}')
    SupportRouter(model, DEFAULT_HANDLERS).route("Where is my parcel?")
    prompt = model.prompts[0]
    for intent in ("billing", "technical", "shipping", "account", "unclear"):
        assert intent in prompt
    assert "Where is my parcel?" in prompt


def test_label_outside_the_list_is_retried_with_the_error():
    model = FakeModel('{"intent": "payments"}', '{"intent": "billing"}')
    decision = SupportRouter(model, DEFAULT_HANDLERS).route("Refund please")
    assert decision.intent == "billing"
    assert len(model.prompts) == 2
    assert "previous reply was rejected" in model.prompts[1]


def test_not_json_is_retried():
    model = FakeModel("Sure! This looks like billing.", '{"intent": "billing"}')
    assert SupportRouter(model, DEFAULT_HANDLERS).route("Refund please").intent == "billing"


def test_extra_fields_are_rejected():
    with pytest.raises(ValueError):
        RouteDecision.model_validate_json('{"intent": "billing", "priority": "urgent"}')


def test_repeated_bad_output_falls_back_to_unclear():
    model = FakeModel('{"intent": "Billing"}', '{"intent": "money stuff"}')
    router = SupportRouter(model, DEFAULT_HANDLERS)
    decision = router.route("hmm")
    assert decision.intent == "unclear"
    assert "rejected" in decision.reason
    assert len(model.prompts) == 2


def test_unclear_asks_a_clarifying_question():
    model = FakeModel('{"intent": "unclear", "reason": "too vague"}')
    reply = SupportRouter(model, DEFAULT_HANDLERS).handle("Hi, quick question")
    assert reply == ask_to_clarify("")
    assert reply.endswith("?")


def test_router_refuses_missing_handlers():
    handlers = {k: v for k, v in DEFAULT_HANDLERS.items() if k != "unclear"}
    with pytest.raises(ValueError, match="unclear"):
        SupportRouter(FakeModel(), handlers)


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("I was charged twice this month", "billing"),
        ("The app shows an error on upload", "technical"),
        ("My parcel never arrived", "shipping"),
        ("I forgot my password", "account"),
        ("Hi, quick question", "unclear"),
        ("Refund my parcel, it arrived broken", "unclear"),
    ],
)
def test_keyword_demo_model(message, expected):
    assert SupportRouter(KeywordModel(), DEFAULT_HANDLERS).route(message).intent == expected


def test_claude_model_adapter_with_a_stub_client():
    from types import SimpleNamespace

    from patterns.router.claude_model import ClaudeModel

    calls = {}

    def create(**kwargs):
        calls.update(kwargs)
        block = SimpleNamespace(type="text", text='{"intent": "account"}')
        return SimpleNamespace(stop_reason="end_turn", content=[block])

    client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(create=create)))
    router = SupportRouter(ClaudeModel(client=client), DEFAULT_HANDLERS)
    assert router.route("I can't log in").intent == "account"
    assert "I can't log in" in calls["messages"][0]["content"]
