"""Router pattern (LLM routing): send free-text support messages to the right handler.

A customer writes "I was charged twice this month". There is no category
field to look up, so:

1. A language model classifies the message into a closed list of intents.
2. Code validates the answer (Pydantic ``Literal``) before trusting it.
   Invalid output gets one retry with the error, then falls back to
   ``"unclear"``. The router never guesses.
3. A Strategy (one handler per intent) does the work. ``"unclear"`` asks
   the customer one short clarifying question.

The model call is pluggable (``LanguageModel``), so tests use a fake and
need no API key. ``KeywordModel`` is an offline stand-in for the demo;
``claude_model.ClaudeModel`` plugs in a real model.

Run it:  python -m patterns.router.support_router
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Literal, Protocol, get_args

from pydantic import BaseModel, ConfigDict, ValidationError

Intent = Literal["billing", "technical", "shipping", "account", "unclear"]
INTENTS: tuple[str, ...] = get_args(Intent)


class RouteDecision(BaseModel):
    """The only shape the router accepts from the model."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent
    reason: str = ""


class LanguageModel(Protocol):
    """Anything that turns a prompt into text: a real LLM, a fake, a rules engine."""

    def complete(self, prompt: str) -> str: ...


Handler = Callable[[str], str]


def build_prompt(message: str, previous_error: str | None = None) -> str:
    prompt = (
        "Classify the customer support message into exactly one intent.\n"
        f"Allowed intents: {', '.join(INTENTS)}.\n"
        'Use "unclear" when the message could fit more than one intent or none.\n'
        'Reply with JSON only, like {"intent": "billing", "reason": "short reason"}.\n\n'
        f"Message:\n{message}\n"
    )
    if previous_error:
        prompt += f"\nYour previous reply was rejected: {previous_error}\nTry again.\n"
    return prompt


class SupportRouter:
    def __init__(
        self,
        model: LanguageModel,
        handlers: Mapping[str, Handler],
        max_attempts: int = 2,
    ) -> None:
        missing = set(INTENTS) - set(handlers)
        if missing:
            raise ValueError(f"No handler for intents: {sorted(missing)}")
        self.model = model
        self.handlers = handlers
        self.max_attempts = max_attempts

    def route(self, message: str) -> RouteDecision:
        """Ask the model, validate, retry once with the error, then fall back to unclear."""
        error: str | None = None
        for _ in range(self.max_attempts):
            raw = self.model.complete(build_prompt(message, error))
            try:
                return RouteDecision.model_validate_json(raw)
            except ValidationError as exc:
                error = _short_error(exc)
        return RouteDecision(intent="unclear", reason=f"model output rejected: {error}")

    def handle(self, message: str) -> str:
        decision = self.route(message)
        return self.handlers[decision.intent](message)


def _short_error(exc: ValidationError) -> str:
    first = exc.errors()[0]
    location = ".".join(str(part) for part in first["loc"]) or "reply"
    return f"{location}: {first['msg']}"


# --- Strategies: one handler per intent --------------------------------------

def billing(message: str) -> str:
    return "Billing team: we'll look at your charges and reply within one business day."


def technical(message: str) -> str:
    return "Tech support: here are the first troubleshooting steps for your issue."


def shipping(message: str) -> str:
    return "Shipping desk: we're checking where your parcel is."


def account(message: str) -> str:
    return "Accounts: we'll help you with your login and profile settings."


def ask_to_clarify(message: str) -> str:
    return "Thanks for writing in. Is this about a payment, a delivery, your account, or something not working?"


DEFAULT_HANDLERS: dict[str, Handler] = {
    "billing": billing,
    "technical": technical,
    "shipping": shipping,
    "account": account,
    "unclear": ask_to_clarify,
}


# --- An offline stand-in model for the demo -----------------------------------

class KeywordModel:
    """A toy 'model' that matches keywords and replies in the same JSON shape an LLM would."""

    KEYWORDS: dict[str, tuple[str, ...]] = {
        "billing": ("charge", "charged", "refund", "invoice", "payment"),
        "technical": ("error", "crash", "bug", "not working", "broken"),
        "shipping": ("parcel", "delivery", "tracking", "arrived", "shipped"),
        "account": ("password", "login", "log in", "email address", "profile"),
    }

    def complete(self, prompt: str) -> str:
        message = prompt.split("Message:\n", 1)[-1].lower()
        hits = [intent for intent, words in self.KEYWORDS.items() if any(w in message for w in words)]
        intent = hits[0] if len(hits) == 1 else "unclear"
        return RouteDecision(intent=intent, reason="keyword match").model_dump_json()


if __name__ == "__main__":
    router = SupportRouter(KeywordModel(), DEFAULT_HANDLERS)
    for text in (
        "I was charged twice this month",
        "The app shows an error when I upload a photo",
        "Hi, quick question",
    ):
        decision = router.route(text)
        print(f"{text!r}\n  -> {decision.intent}: {router.handle(text)}\n")
