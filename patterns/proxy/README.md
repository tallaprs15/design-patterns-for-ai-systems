# Proxy

**Family:** structural (Gang of Four)

**In AI systems:** lazy-loading local models, access control for models and tools, rate limits and budgets, stand-ins for remote model servers

## Why it matters in AI systems

Model calls are slow, expensive and sometimes risky. A local embedding
model can take seconds and gigabytes to load. A call to a frontier model
costs money every time. Some tools, like sending email or running code,
should only be open to some users. A Proxy stands in front of the real
model or tool with exactly the same interface and decides *whether and
when* the real thing runs: load it only when needed, or refuse the call
before a single token is spent.

## The problem

Two common versions of the same mistake:

```python
# Every process pays to load the model at start-up, even if it never searches.
embedder = LocalEmbeddingModel()          # seconds and gigabytes

# Every call site has to remember the checks, and one forgotten check costs money.
def answer(user, prompt):
    if user not in allowed_users:
        raise AccessDenied(user)
    if over_limit(user):
        raise RateLimited(user)
    return llm.generate(prompt)
```

## The pattern

Give callers an object with the real thing's interface, and let it
control access to the real thing.

**Virtual (lazy) proxy.** `LazyEmbedder` creates the real model on the
first `embed` call and reuses it after that.

```python
class LazyEmbedder:
    def embed(self, texts):
        if self._real is None:
            self._real = self._factory()   # loaded once, on first use
        return self._real.embed(texts)
```

**Protection proxy.** `GuardedLLM` checks access and the rate limit
first, and only then calls the model.

```python
class GuardedLLM:
    def generate(self, prompt):
        if self.user not in self.allowed_users:
            raise AccessDenied(...)
        if not self.limiter.allow(self.user):
            raise RateLimited(...)
        return self._real.generate(prompt)
```

- [`lazy_embedder.py`](lazy_embedder.py): a virtual proxy that loads a heavy embedding model on first use, safely across threads.
- [`guarded_llm.py`](guarded_llm.py): a protection proxy with access control and a sliding-window rate limit, plus the same idea as an `@require_access` function decorator.
- [`test_proxy.py`](test_proxy.py): tests that check the real model is loaded once, and never called for refused users.

## Diagram

```mermaid
flowchart LR
    A[Your code] --> G{GuardedLLM<br/>access and rate limit}
    G -- refused --> X[AccessDenied or<br/>RateLimited, no tokens spent]
    G -- allowed --> M[Real model]
    A2[Your code] --> L[LazyEmbedder]
    L -- first call only --> F[Load model weights]
    F --> E[Real embedder]
    L -- later calls --> E
```

## Decorator vs Proxy: decided by intent

The two look identical in code: a wrapper with the wrapped object's
interface. What separates them is what the wrapper is *for*.

- **Proxy:** the wrapper can *stop or delay* the real call. It controls access, creates the real object lazily, or stands in for something remote.
- **[Decorator](../decorator/):** the real call *always happens*, with something added around it, like logging or retries. Decorators are meant to be stacked.

Python's `@` syntax says nothing either way. `@require_access` in
[`guarded_llm.py`](guarded_llm.py) is written as a function decorator,
but by intent it's a protection Proxy, because it can refuse to call the
function at all.

A cache is the classic borderline case. It can skip the real call, which
makes it a "caching proxy" in some books. In the
[Decorator](../decorator/) lesson it's one layer in a stack of
behaviours, which is how it's used most often in LLM clients. Name it by
what you want readers to understand it does.

## Kinds of proxy you'll meet in AI systems

- **Virtual:** lazy-load a local model, tokenizer or vector index.
- **Protection:** access by user or plan, rate limits, spending budgets, approval for risky tools.
- **Remote:** a local object that stands in for a model server or a tool on another machine.
- **Smart reference:** count usage, or release a GPU-backed model when nobody has used it for a while.

## When to use it

- The real object is expensive to create, and many runs never need it.
- Every call has to pass the same checks before it runs, and forgetting one costs money or causes harm.
- Callers should keep using the same interface, without knowing the real object is remote, lazy or guarded.

## Look-alikes

- **Proxy vs Decorator.** Covered above: stop or delay the call (Proxy) versus always make it and add something (Decorator).
- **Proxy vs Adapter.** An adapter *changes* the interface to fit what the caller expects. A proxy *keeps* the same interface.
- **Proxy vs State.** A [State](../state/) object switches behaviour as a lifecycle moves on. A protection proxy applies the same rule to every call.

## Run it

```bash
python -m patterns.proxy.lazy_embedder
python -m patterns.proxy.guarded_llm
pytest patterns/proxy
```
