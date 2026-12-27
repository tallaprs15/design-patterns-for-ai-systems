"""Protection Proxy: check access and rate limits before the model is called.

Model calls cost money, and some models or tools should only be used by
certain users or plans. ``GuardedLLM`` has the same ``generate``
interface as the real client, but it decides whether the call happens
at all. A user without access, or over their rate limit, is refused
before a single token is spent.

That is what makes it a Proxy rather than a Decorator: it can *stop*
the real call. A decorator always lets the call through and adds
something around it.

Run it:  python -m patterns.proxy.guarded_llm
"""

from __future__ import annotations

import functools
import time
from collections import defaultdict, deque
from collections.abc import Callable
from typing import Concatenate, ParamSpec, Protocol, TypeVar

P = ParamSpec("P")
R = TypeVar("R")


class AccessDenied(Exception):
    pass


class RateLimited(Exception):
    pass


class LLMClient(Protocol):
    def generate(self, prompt: str) -> str: ...


class RateLimiter:
    """Allow at most ``limit`` calls per user in any ``window`` seconds."""

    def __init__(self, limit: int, window: float, clock: Callable[[], float] = time.monotonic) -> None:
        self.limit = limit
        self.window = window
        self.clock = clock
        self._calls: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, user: str) -> bool:
        now = self.clock()
        recent = self._calls[user]
        while recent and now - recent[0] >= self.window:
            recent.popleft()
        if len(recent) >= self.limit:
            return False
        recent.append(now)
        return True


class GuardedLLM:
    """Protection proxy for one user's session with a model."""

    def __init__(self, real: LLMClient, user: str, allowed_users: set[str], limiter: RateLimiter) -> None:
        self._real = real
        self.user = user
        self.allowed_users = allowed_users
        self.limiter = limiter

    def generate(self, prompt: str) -> str:
        if self.user not in self.allowed_users:
            raise AccessDenied(f"{self.user} doesn't have access to this model")
        if not self.limiter.allow(self.user):
            raise RateLimited(f"{self.user} is over the limit, try again shortly")
        return self._real.generate(prompt)


# --- The same protection proxy as a function decorator -------------------------

def require_access(allowed_users: set[str]) -> Callable[[Callable[Concatenate[str, P], R]], Callable[Concatenate[str, P], R]]:
    """Python's @ syntax, but a Proxy by intent: it can refuse to call the function."""

    def wrap(fn: Callable[Concatenate[str, P], R]) -> Callable[Concatenate[str, P], R]:
        @functools.wraps(fn)
        def wrapper(user: str, *args: P.args, **kwargs: P.kwargs) -> R:
            if user not in allowed_users:
                raise AccessDenied(f"{user} doesn't have access to {fn.__name__}")
            return fn(user, *args, **kwargs)

        return wrapper

    return wrap


class EchoModel:
    def __init__(self) -> None:
        self.calls = 0

    def generate(self, prompt: str) -> str:
        self.calls += 1
        return f"Answer to: {prompt}"


@require_access({"ana"})
def run_expensive_tool(user: str, query: str) -> str:
    return f"report for {query}"


if __name__ == "__main__":
    model = EchoModel()
    limiter = RateLimiter(limit=2, window=60)
    ana = GuardedLLM(model, "ana", allowed_users={"ana"}, limiter=limiter)
    ben = GuardedLLM(model, "ben", allowed_users={"ana"}, limiter=limiter)
    for client, prompt in ((ana, "hi"), (ana, "again"), (ana, "third"), (ben, "hi")):
        try:
            print(client.user, "->", client.generate(prompt))
        except (AccessDenied, RateLimited) as exc:
            print(client.user, "-> refused:", exc)
    print("model calls:", model.calls)
