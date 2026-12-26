# State

**Family:** behavioral (Gang of Four)

**In AI systems:** agent run lifecycles, human-in-the-loop approval, long-running LLM jobs, conversation flows

## Why it matters in AI systems

Agents don't answer in one shot. A run plans, calls tools, pauses for a
human to approve a risky step, and finishes, fails or gets cancelled.
What the run is allowed to do depends on where it is: it must never run
a "send payment" tool while waiting for approval, and a finished run must
never wake up again. State makes those rules part of the design, not a
pile of `if status == ...` checks spread through the code.

## The problem

The first version of an agent loop checks a status field everywhere:

```python
def step(self):
    if self.status == "planning":
        raise ValueError("No plan yet")
    elif self.status == "awaiting_approval":
        raise ValueError("Waiting for a human")
    elif self.status in ("completed", "failed", "cancelled"):
        raise ValueError(f"Run is {self.status}")
    ...
```

Every new stage (retrying, paused, budget exceeded) adds a branch to
every method, and a missed branch is how an agent runs a tool it
shouldn't.

## The pattern

Each stage is its own class with the same methods. The run hands every
action to its current state, and a state moves the run on to the next
one.

```python
class Running(RunState):
    def step(self, run):
        if run.pending[0].needs_approval:
            run.transition_to(AwaitingApproval())
        else:
            run.execute_next()

class AwaitingApproval(RunState):
    def approve(self, run):
        run.transition_to(Running())
        run.execute_next()

class AgentRun:
    def step(self):
        self.state.step(self)
```

Anything a state doesn't allow falls through to the base class, which
refuses it with a clear error. That is the safety property: a tool only
runs from a state that explicitly allows it.

- [`agent_run.py`](agent_run.py): the class-per-state form, with a pluggable tool executor.
- [`agent_run_table.py`](agent_run_table.py): the lightweight form, an `Enum` and a transition table.
- [`test_agent_run.py`](test_agent_run.py): tests for both, using a fake tool executor.

## Diagram

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Planning
    Planning --> Running : plan ready
    Running --> AwaitingApproval : risky tool next
    AwaitingApproval --> Running : approved
    AwaitingApproval --> Cancelled : rejected
    Running --> Completed : last step done
    Running --> Failed : tool error
    Planning --> Cancelled : cancel
    Running --> Cancelled : cancel
    Completed --> [*]
    Failed --> [*]
    Cancelled --> [*]
```

Any arrow that isn't drawn is refused with `InvalidTransition`.

## Class form or table form?

If stages only differ in which moves are allowed, a transition table is
shorter, easy to read and easy to persist: store the status string,
reload the run, and the table still says what's allowed. Once stages do
different work (running tools, logging a rejection), use classes, or that
logic drifts back into `if/elif` around the table.

## When to use it

- A status field that many methods check before doing anything.
- A growing list of "can't do X while status is Y" rules, especially safety rules around tools.
- The object moves through a lifecycle, and its behaviour should change as it does.

## Look-alikes

- **State vs Strategy.** Both are classes behind one interface. The difference is who switches. With [Strategy](../strategy/), the caller picks once, from outside, and it stays (which retriever to use). With State, the object switches itself as things happen to it (the run moves on after each tool call).
- **State vs Router.** A [Router](../router/) is for messy input, such as free text, that has to be classified first. Clean actions like "approve" go straight to the current state's method. No model needed.

## Run it

```bash
python -m patterns.state.agent_run
pytest patterns/state
```
