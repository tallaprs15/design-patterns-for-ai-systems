# Design patterns for AI systems

Runnable, tested Python examples of the design patterns behind reliable
AI systems. The classic Gang of Four patterns come first, because the AI
and agent patterns are built on them: a [Router](patterns/router/) is a
language model choosing from a closed list, with a
[Strategy](patterns/strategy/) doing the work once the choice is made.

Each pattern has its own folder with:

- a short write-up: the problem, the pattern, a diagram, when to use it and the look-alikes people confuse it with
- clean, idiomatic code, including the Pythonic form where it differs from the textbook one
- pytest tests you can read as examples

Everything runs offline. The LLM examples put the model behind a small
interface and use a fake in tests, so no API key is needed.

## Patterns

| Pattern | Family | One-line idea | Example |
|---|---|---|---|
| [Strategy](patterns/strategy/) | Behavioral | Swap one algorithm for another behind the same interface. | Shipping cost per destination |
| [State](patterns/state/) | Behavioral | An object changes its behaviour as its internal state changes. | Order lifecycle |
| [Router](patterns/router/) | AI and agents | A model classifies messy input into a closed set, code validates it, a strategy handles it. | Support message routing |

More patterns are added over time. The look-alike pairs (Strategy vs
State, Decorator vs Proxy, Adapter vs Facade, and so on) get their own
comparison in each write-up.

## How they fit together

```mermaid
flowchart LR
    I[Messy input<br/>free text, email] --> R[Router]
    C[Clean input<br/>a field, a button] --> S
    R --> S[Strategy<br/>chosen once, from outside]
    C --> ST[State<br/>switches itself over time]
```

## Run it

Requires Python 3.11 or later.

```bash
git clone <this repo>
cd design-patterns-for-ai-systems
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

pytest                                     # all tests
python -m patterns.strategy.shipping       # run one example
```

## Layout

```
patterns/
  strategy/   README.md, shipping.py, shipping_functions.py, test_shipping.py
  state/      README.md, order.py, order_table.py, test_order.py
  router/     README.md, support_router.py, claude_model.py, test_support_router.py
```

## Adding a pattern

1. Create `patterns/<pattern_name>/` with an empty `__init__.py`.
2. Add a `README.md` following the same sections: problem, pattern, diagram, when to use, look-alikes, run it.
3. Add the example module and a `test_*.py` next to it.
4. Add a row to the table above.
