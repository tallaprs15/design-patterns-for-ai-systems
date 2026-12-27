"""Decorator pattern: stackable wrappers around an LLM client.

Every production LLM call needs the same extras: log token counts, retry
when the provider times out, and skip the call entirely when the same
prompt was answered before. Each extra is a small class that has the
same interface as the client (``generate``) and wraps another client.
Stack them in any order you like, and the calling code never knows.

Order matters. The recommended stack is:

    CachingClient(LoggingClient(RetryClient(provider)))

- Cache on the outside, so a hit returns at once: no retries, no log
  entry for a model call that never happened, no tokens spent.
- Logging around retry, so one request is logged once with the tokens
  the provider actually charged, however many attempts it took.
- Retry closest to the provider, because the provider is what times out.

Run it:  python -m patterns.decorator.llm_client
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class Completion:
    text: str
    input_tokens: int
    output_tokens: int


class ProviderTimeout(Exception):
    """The model provider didn't answer in time. Usually worth retrying."""


class LLMClient(Protocol):
    def generate(self, prompt: str) -> Completion: ...


# --- The wrappers -------------------------------------------------------------

class ClientDecorator:
    """Base wrapper: same interface as the client, passes calls through to ``inner``."""

    def __init__(self, inner: LLMClient) -> None:
        self.inner = inner

    def generate(self, prompt: str) -> Completion:
        return self.inner.generate(prompt)


@dataclass
class UsageLog:
    entries: list[str] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0


class LoggingClient(ClientDecorator):
    """Record each request and add up the tokens it used."""

    def __init__(self, inner: LLMClient, log: UsageLog) -> None:
        super().__init__(inner)
        self.log = log

    def generate(self, prompt: str) -> Completion:
        completion = self.inner.generate(prompt)
        self.log.input_tokens += completion.input_tokens
        self.log.output_tokens += completion.output_tokens
        self.log.entries.append(
            f"prompt={prompt[:30]!r} in={completion.input_tokens} out={completion.output_tokens}"
        )
        return completion


class RetryClient(ClientDecorator):
    """Retry on provider timeouts, waiting a little longer each time."""

    def __init__(
        self,
        inner: LLMClient,
        attempts: int = 3,
        base_delay: float = 0.5,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        super().__init__(inner)
        self.attempts = attempts
        self.base_delay = base_delay
        self.sleep = sleep

    def generate(self, prompt: str) -> Completion:
        for attempt in range(1, self.attempts + 1):
            try:
                return self.inner.generate(prompt)
            except ProviderTimeout:
                if attempt == self.attempts:
                    raise
                self.sleep(self.base_delay * 2 ** (attempt - 1))
        raise AssertionError("unreachable")


class CachingClient(ClientDecorator):
    """Return the stored answer when the exact same prompt comes again."""

    def __init__(self, inner: LLMClient, cache: dict[str, Completion] | None = None) -> None:
        super().__init__(inner)
        self.cache = {} if cache is None else cache

    def generate(self, prompt: str) -> Completion:
        if prompt in self.cache:
            return self.cache[prompt]
        completion = self.inner.generate(prompt)
        self.cache[prompt] = completion
        return completion


def build_client(provider: LLMClient, log: UsageLog, sleep: Callable[[float], None] = time.sleep) -> LLMClient:
    """The recommended order: cache outside logging, logging outside retry."""
    return CachingClient(LoggingClient(RetryClient(provider, sleep=sleep), log))


# --- An offline stand-in provider ---------------------------------------------

class FlakyFakeModel:
    """Answers by echoing, and times out on the first ``timeouts`` calls."""

    def __init__(self, timeouts: int = 0) -> None:
        self.timeouts = timeouts
        self.calls = 0

    def generate(self, prompt: str) -> Completion:
        self.calls += 1
        if self.calls <= self.timeouts:
            raise ProviderTimeout("provider took too long")
        words = len(prompt.split())
        return Completion(text=f"Answer to: {prompt}", input_tokens=words, output_tokens=words + 3)


if __name__ == "__main__":
    model = FlakyFakeModel(timeouts=1)
    usage = UsageLog()
    client = build_client(model, usage, sleep=lambda _: None)
    for prompt in ("Summarise the refund policy", "Summarise the refund policy"):
        print(client.generate(prompt).text)
    print(f"provider calls: {model.calls}, logged requests: {len(usage.entries)}, "
          f"tokens: {usage.input_tokens} in / {usage.output_tokens} out")
