import threading

import pytest

from patterns.proxy.guarded_llm import (
    AccessDenied,
    EchoModel,
    GuardedLLM,
    RateLimited,
    RateLimiter,
    require_access,
    run_expensive_tool,
)
from patterns.proxy.lazy_embedder import LazyEmbedder, LocalEmbeddingModel


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


# --- Lazy (virtual) proxy ------------------------------------------------------

class CountingFactory:
    def __init__(self) -> None:
        self.created = 0

    def __call__(self) -> LocalEmbeddingModel:
        self.created += 1
        return LocalEmbeddingModel(dimensions=4)


def test_lazy_embedder_does_not_load_until_first_use():
    factory = CountingFactory()
    embedder = LazyEmbedder(factory)
    assert factory.created == 0
    assert embedder.loaded is False


def test_lazy_embedder_loads_once_and_reuses_the_model():
    factory = CountingFactory()
    embedder = LazyEmbedder(factory)
    embedder.embed(["a"])
    embedder.embed(["b", "c"])
    assert factory.created == 1
    assert embedder.loaded is True


def test_lazy_embedder_gives_the_same_vectors_as_the_real_model():
    lazy = LazyEmbedder(lambda: LocalEmbeddingModel(dimensions=4))
    real = LocalEmbeddingModel(dimensions=4)
    assert lazy.embed(["refund policy"]) == real.embed(["refund policy"])


def test_lazy_embedder_loads_once_under_concurrent_first_calls():
    factory = CountingFactory()
    embedder = LazyEmbedder(factory)
    threads = [threading.Thread(target=embedder.embed, args=(["x"],)) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert factory.created == 1


# --- Protection proxy ------------------------------------------------------------

def guarded(user: str, limit: int = 2, clock: FakeClock | None = None):
    model = EchoModel()
    limiter = RateLimiter(limit=limit, window=60, clock=clock or FakeClock())
    return model, GuardedLLM(model, user, allowed_users={"ana"}, limiter=limiter)


def test_allowed_user_reaches_the_model():
    model, client = guarded("ana")
    assert client.generate("hi") == "Answer to: hi"
    assert model.calls == 1


def test_user_without_access_never_reaches_the_model():
    model, client = guarded("ben")
    with pytest.raises(AccessDenied):
        client.generate("hi")
    assert model.calls == 0


def test_rate_limit_stops_the_call_before_the_model():
    model, client = guarded("ana", limit=2)
    client.generate("1")
    client.generate("2")
    with pytest.raises(RateLimited):
        client.generate("3")
    assert model.calls == 2


def test_rate_limit_window_slides():
    clock = FakeClock()
    model, client = guarded("ana", limit=1, clock=clock)
    client.generate("first")
    clock.now = 59.0
    with pytest.raises(RateLimited):
        client.generate("too soon")
    clock.now = 60.0
    assert client.generate("later") == "Answer to: later"
    assert model.calls == 2


def test_rate_limits_are_per_user():
    limiter = RateLimiter(limit=1, window=60, clock=FakeClock())
    assert limiter.allow("ana")
    assert limiter.allow("ben")
    assert not limiter.allow("ana")


def test_function_decorator_is_a_proxy_by_intent():
    assert run_expensive_tool("ana", "q3") == "report for q3"
    with pytest.raises(AccessDenied):
        run_expensive_tool("ben", "q3")
    assert run_expensive_tool.__name__ == "run_expensive_tool"


def test_require_access_never_calls_the_function_when_refused():
    calls = []

    @require_access({"ana"})
    def tool(user: str) -> str:
        calls.append(user)
        return "done"

    with pytest.raises(AccessDenied):
        tool("ben")
    assert calls == []
