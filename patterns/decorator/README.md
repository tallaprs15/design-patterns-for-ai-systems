# Decorator

**Family:** structural (Gang of Four)

**In AI systems:** logging token spend, retrying provider timeouts, caching answers, rate limiting, guardrails around model calls

## Why it matters in AI systems

Every model call in production needs the same extras: count the tokens
you pay for, retry when the provider times out, skip the call when the
same prompt was answered a minute ago, and maybe rate-limit or check the
output. Putting all of that inside one client class makes a tangle that
nobody wants to touch. Decorator gives each concern its own small
wrapper, so you can add, remove or reorder them without changing the
client or the code that calls it.

## The problem

The first version bolts everything onto one function:

```python
def generate(prompt):
    if prompt in cache:
        return cache[prompt]
    for attempt in range(3):
        try:
            result = provider.generate(prompt)
            log_tokens(result)
            cache[prompt] = result
            return result
        except ProviderTimeout:
            time.sleep(2 ** attempt)
```

Caching, retrying and logging are knotted together. Turning one off for a
test, or adding rate limiting, means editing all of it.

## The pattern

Each extra is a class with the same interface as the client
(`generate`) that wraps another client. A wrapper does its one job and
passes the call on to whatever it wraps.

```python
class RetryClient(ClientDecorator):
    def generate(self, prompt):
        for attempt in range(1, self.attempts + 1):
            try:
                return self.inner.generate(prompt)
            except ProviderTimeout:
                ...  # back off and try again

client = CachingClient(LoggingClient(RetryClient(provider), usage_log))
client.generate("Summarise the refund policy")
```

The calling code sees an ordinary client. It can't tell how many
wrappers there are, and it doesn't need to.

- [`llm_client.py`](llm_client.py): `LoggingClient`, `RetryClient` and `CachingClient` around any client with `generate(prompt)`, plus an offline fake model.
- [`function_decorators.py`](function_decorators.py): the function-level form, a `@retry` decorator stacked with `functools.lru_cache`.
- [`test_llm_client.py`](test_llm_client.py): tests for each wrapper, the recommended stack, and what goes wrong in the wrong order.

## Diagram

```mermaid
flowchart LR
    A[Your code] --> C[CachingClient]
    C -- hit --> A
    C -- miss --> L[LoggingClient]
    L --> R[RetryClient]
    R --> P[Model provider]
    P -. timeout .-> R
```

## Order matters

The same three wrappers behave differently depending on how you stack
them. The recommended order is cache, then logging, then retry, then the
provider:

- **Cache on the outside.** A hit returns at once: no retries, no log entry for a model call that never happened, and no tokens spent.
- **Logging around retry.** One request is logged once, with the tokens the provider actually charged, however many attempts it took.
- **Retry closest to the provider.** The provider is what times out, so that's what gets retried.

Put logging outside the cache and every cache hit is logged as if the
model ran, so your token spend looks twice as high as it is. The tests
show both orders side by side.

## The Pythonic form

Python's `@decorator` syntax is the same idea for a single function: a
wrapper with the same signature that adds behaviour around the call.

```python
@retry(attempts=3)
@functools.lru_cache(maxsize=256)
def classify(text: str) -> str: ...
```

Use function decorators when you wrap one function. Use wrapper classes
when you wrap an object with several methods, or want to build the stack
at runtime from config.

## When to use it

- Several cross-cutting extras (logging, retries, caching, rate limits, timeouts, output checks) around the same call.
- You want to switch extras on and off per environment, for example no cache in tests.
- The order of the extras matters and should be visible in one line.

## Look-alikes

- **Decorator vs Proxy.** They look the same: a wrapper with the wrapped object's interface. The difference is intent. A decorator *adds behaviour* and is meant to be stacked. A proxy *controls access* to the real object, for example by checking permissions, creating it lazily or standing in for a remote service. If the wrapper can stop or delay the real call, it's a Proxy. See [Proxy](../proxy/) for the full comparison.
- **Decorator vs Strategy.** [Strategy](../strategy/) swaps *which* algorithm runs. Decorator keeps the same algorithm and adds layers *around* it. They combine well: decorate whichever strategy you picked.
- **Decorator vs Chain of Responsibility.** In a chain, a handler may stop the request and handle it alone. Every decorator in a stack passes the call on, except one that can answer itself, like a cache hit.

## Run it

```bash
python -m patterns.decorator.llm_client
pytest patterns/decorator
```
