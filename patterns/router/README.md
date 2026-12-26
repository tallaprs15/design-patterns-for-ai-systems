# Router (LLM routing)

**Family:** AI and agent patterns

**In AI systems:** intent routing, picking a tool or agent, choosing a model by task, triaging support messages

## Why it matters in AI systems

Language models are good at reading messy input and bad at staying inside
the lines. The Router uses the model for the part it's good at, deciding
what a message is about, and keeps everything after that in plain,
testable code. It's the safest first step from "if/elif on a field" to
"let the model decide", and the building block for multi-agent systems
that hand each request to a specialist.

## The problem

A customer writes into a support box: "I was charged twice this month and
the app keeps logging me out." There is no category field, so a
[Strategy](../strategy/) registry has nothing to look up. Keyword rules
break on the first message phrased in a new way.

## The pattern

1. **Classify.** A language model turns the messy text into one choice from a closed list: `billing`, `technical`, `shipping`, `account` or `unclear`.
2. **Validate.** Code checks the answer before trusting it. A model may reply "Billing", "payments" or a paragraph of prose. A Pydantic `Literal` rejects all of those.
3. **Recover.** On a rejected reply, ask the model once more with the error. If it still fails, fall back to `unclear`. Never guess.
4. **Handle.** A Strategy (one handler per intent) does the work. `unclear` asks the customer one short clarifying question, because a wrong guess costs more than a quick question.

The model chooses, but only from options you control.

```python
class RouteDecision(BaseModel):
    intent: Literal["billing", "technical", "shipping", "account", "unclear"]
    reason: str = ""

decision = RouteDecision.model_validate_json(model.complete(prompt))
reply = HANDLERS[decision.intent](message)
```

## Diagram

```mermaid
flowchart LR
    A[Free-text message] --> B[Model picks an intent]
    B --> C{Valid choice<br/>from the list?}
    C -- yes --> D{unclear?}
    C -- "no, retry once" --> B
    C -- still no --> E[Ask a clarifying question]
    D -- no --> F[Strategy for that intent]
    D -- yes --> E
```

## The files

- [`support_router.py`](support_router.py): the router, the handlers and `KeywordModel`, an offline stand-in so the demo runs without an API key.
- [`claude_model.py`](claude_model.py): an optional adapter that plugs a real model in.
- [`test_support_router.py`](test_support_router.py): tests with a scripted fake model, covering valid replies, labels outside the list, non-JSON replies, retries and the `unclear` fallback. No API key needed.

The model sits behind a one-method interface, `complete(prompt) -> str`.
That keeps the router testable and lets you swap providers without
touching the routing logic.

## When to use it

- Free text, an email or a chat message decides which code path runs.
- The set of paths is known and small enough to list.
- You can afford one model call per message, and a wrong path is worse than a clarifying question.

## When not to

Clean, structured input (a button press, a dropdown, an API field) needs
no model. Send it straight to the Strategy or [State](../state/) method.
Reaching for an LLM there adds cost, latency and a new way to fail.

## Look-alikes

- **Router vs Strategy.** The router *identifies* the request. The Strategy *handles* it. They work as a pair.
- **Router vs Chain of Responsibility.** A chain passes the request along handlers until one accepts it. A router decides up front, in one step.
- **Router vs agent.** An agent lets the model keep choosing tools in a loop. A router lets the model make one choice from a closed list, and code takes it from there.

## Run it

```bash
python -m patterns.router.support_router
pytest patterns/router
```

To try a real model, see the docstring at the top of [`claude_model.py`](claude_model.py).
