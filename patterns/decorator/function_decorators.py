"""The function-level form: Python's ``@decorator`` syntax.

Python's decorators are the same idea applied to a single function: a
wrapper with the same signature that adds behaviour around the call.
Use them when the thing you wrap is a function. Use wrapper classes, as
in ``llm_client.py``, when you wrap an object with several methods or
want to swap wrappers at runtime from config.

Run it:  python -m patterns.decorator.function_decorators
"""

from __future__ import annotations

import functools
import time
from collections.abc import Callable
from typing import ParamSpec, TypeVar

from patterns.decorator.llm_client import ProviderTimeout

P = ParamSpec("P")
R = TypeVar("R")


def retry(
    attempts: int = 3,
    base_delay: float = 0.5,
    on: tuple[type[Exception], ...] = (ProviderTimeout,),
    sleep: Callable[[float], None] = time.sleep,
) -> Callable[[Callable[P, R]], Callable[P, R]]:
    """Retry the wrapped function on the given errors, backing off each time."""

    def wrap(fn: Callable[P, R]) -> Callable[P, R]:
        @functools.wraps(fn)
        def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
            for attempt in range(1, attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except on:
                    if attempt == attempts:
                        raise
                    sleep(base_delay * 2 ** (attempt - 1))
            raise AssertionError("unreachable")

        return wrapper

    return wrap


_calls = {"n": 0}


@retry(attempts=3, sleep=lambda _: None)
@functools.lru_cache(maxsize=256)  # the standard library's caching decorator
def classify(text: str) -> str:
    """A stand-in model call that times out once, then answers."""
    _calls["n"] += 1
    if _calls["n"] == 1:
        raise ProviderTimeout("slow provider")
    return "positive" if "great" in text.lower() else "neutral"


if __name__ == "__main__":
    print(classify("This product is great"))
    print(classify.__name__, "keeps its name thanks to functools.wraps")
