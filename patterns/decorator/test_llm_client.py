import pytest

from patterns.decorator.function_decorators import retry
from patterns.decorator.llm_client import (
    CachingClient,
    Completion,
    FlakyFakeModel,
    LoggingClient,
    ProviderTimeout,
    RetryClient,
    UsageLog,
    build_client,
)

NO_WAIT = lambda _seconds: None  # noqa: E731


def test_wrappers_share_the_client_interface():
    model = FlakyFakeModel()
    wrapped = CachingClient(LoggingClient(RetryClient(model, sleep=NO_WAIT), UsageLog()))
    direct = FlakyFakeModel().generate("hello there")
    assert wrapped.generate("hello there") == direct


def test_logging_adds_up_tokens():
    log = UsageLog()
    client = LoggingClient(FlakyFakeModel(), log)
    client.generate("one two")
    client.generate("one two three")
    assert (log.input_tokens, log.output_tokens) == (5, 11)
    assert len(log.entries) == 2


def test_retry_recovers_from_timeouts_with_backoff():
    waits = []
    model = FlakyFakeModel(timeouts=2)
    client = RetryClient(model, attempts=3, base_delay=0.5, sleep=waits.append)
    assert client.generate("hi").text == "Answer to: hi"
    assert model.calls == 3
    assert waits == [0.5, 1.0]


def test_retry_gives_up_after_the_last_attempt():
    client = RetryClient(FlakyFakeModel(timeouts=5), attempts=3, sleep=NO_WAIT)
    with pytest.raises(ProviderTimeout):
        client.generate("hi")


def test_retry_does_not_retry_other_errors():
    class Broken:
        calls = 0

        def generate(self, prompt):
            self.calls += 1
            raise ValueError("bad request")

    broken = Broken()
    with pytest.raises(ValueError):
        RetryClient(broken, sleep=NO_WAIT).generate("hi")
    assert broken.calls == 1


def test_cache_hit_skips_the_model():
    model = FlakyFakeModel()
    client = CachingClient(model)
    first = client.generate("same prompt")
    second = client.generate("same prompt")
    assert first is second
    assert model.calls == 1


def test_recommended_stack_end_to_end():
    model = FlakyFakeModel(timeouts=1)
    log = UsageLog()
    client = build_client(model, log, sleep=NO_WAIT)
    client.generate("refund policy please")
    client.generate("refund policy please")
    assert model.calls == 2          # one timeout plus one success, then a cache hit
    assert len(log.entries) == 1     # one request logged, not one per attempt or per hit
    assert log.input_tokens == 3


def test_order_matters_logging_outside_the_cache_counts_hits_as_spend():
    log = UsageLog()
    client = LoggingClient(CachingClient(FlakyFakeModel()), log)
    client.generate("same prompt")
    client.generate("same prompt")
    assert len(log.entries) == 2     # the cache hit was logged as if the model ran
    assert log.input_tokens == 4     # double the tokens actually paid for


def test_order_matters_logging_inside_retry_sees_only_successes():
    log = UsageLog()
    model = FlakyFakeModel(timeouts=2)
    client = RetryClient(LoggingClient(model, log), sleep=NO_WAIT)
    client.generate("hi")
    assert model.calls == 3
    assert len(log.entries) == 1     # failed attempts raised before logging


def test_function_decorator_retries_and_keeps_the_name():
    calls = {"n": 0}

    @retry(attempts=2, sleep=NO_WAIT)
    def flaky() -> str:
        calls["n"] += 1
        if calls["n"] == 1:
            raise ProviderTimeout("slow")
        return "ok"

    assert flaky() == "ok"
    assert calls["n"] == 2
    assert flaky.__name__ == "flaky"


def test_completion_is_immutable():
    with pytest.raises(AttributeError):
        Completion("x", 1, 1).text = "y"
