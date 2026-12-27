# Design patterns for AI systems

Runnable, tested Python examples of the design patterns behind reliable
AI systems: RAG pipelines, agents, model routing and human-in-the-loop
approval.

AI systems fail in new ways (a model returns a label you never allowed,
an agent runs a tool while it should be waiting for a human, a prompt
experiment breaks production), but the fixes are often old, well-tested
design patterns. Each example here starts from a real AI problem, shows
the pattern that solves it, and keeps the model behind a small interface
so everything runs and tests offline.

Each pattern has its own folder with:

- a short write-up: why it matters in AI systems, the problem, the pattern, a diagram, when to use it and the look-alikes people confuse it with
- clean, idiomatic Python, including the Pythonic form where it differs from the textbook one
- pytest tests that use fakes, so no API key is needed

## Patterns

| Pattern | Family | One-line idea | AI example |
|---|---|---|---|
| [Strategy](patterns/strategy/) | Behavioral (GoF) | Swap one algorithm for another behind the same interface. | Keyword, recency and hybrid retrieval for a RAG pipeline |
| [State](patterns/state/) | Behavioral (GoF) | An object changes its behaviour as its internal state changes. | An agent run that plans, calls tools and pauses for human approval |
| [Decorator](patterns/decorator/) | Structural (GoF) | Wrap an object to add behaviour without changing its interface. | Logging, retry and cache wrappers around an LLM client |
| [Proxy](patterns/proxy/) | Structural (GoF) | Stand in for an object to control when, or whether, it runs. | Lazy-loading an embedding model, access and rate limits before a model call |
| [Router](patterns/router/) | AI and agents | A model classifies messy input into a closed set, code validates it, a strategy handles it. | Routing customer support messages |

More patterns are added over time, for example retries and fallbacks
across models, guardrails, tool registries and orchestrator-worker
agents. The look-alike pairs (Strategy vs State, Decorator vs Proxy and so
on) get their own comparison in each write-up.

## How they fit together

```mermaid
flowchart LR
    U[User message] --> R[Router<br/>model picks an intent<br/>from a closed list]
    R --> S[Strategy<br/>handler or retriever<br/>chosen by name]
    R --> A[Agent run]
    A --> ST[State<br/>planning, running,<br/>awaiting approval, done]
    S --> D[Decorator<br/>cache, logging and retry<br/>around every model call]
    ST --> D
    D --> P[Proxy<br/>access, rate limits,<br/>lazy model loading]
```

## Run it

Requires Python 3.11 or later.

```bash
git clone https://github.com/tallaprs15/design-patterns-for-ai-systems
cd design-patterns-for-ai-systems
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

pytest                                     # all tests, no API key needed
python -m patterns.strategy.retrieval      # run one example
```

## Layout

```
patterns/
  strategy/   README.md, retrieval.py, retrieval_functions.py, test_retrieval.py
  state/      README.md, agent_run.py, agent_run_table.py, test_agent_run.py
  decorator/  README.md, llm_client.py, function_decorators.py, test_llm_client.py
  proxy/      README.md, lazy_embedder.py, guarded_llm.py, test_proxy.py
  router/     README.md, support_router.py, claude_model.py, test_support_router.py
```

## Adding a pattern

1. Create `patterns/<pattern_name>/` with an empty `__init__.py`.
2. Add a `README.md` with the same sections: why it matters in AI systems, problem, pattern, diagram, when to use, look-alikes, run it.
3. Add the example module and a `test_*.py` next to it. Put any model call behind an interface and use a fake in tests.
4. Add a row to the table above.
