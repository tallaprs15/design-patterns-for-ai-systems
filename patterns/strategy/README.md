# Strategy

**Family:** behavioral (Gang of Four)

**In AI systems:** swappable retrieval methods, model providers, prompt templates and output parsers

## Why it matters in AI systems

AI systems change their moving parts constantly. You try a new retrieval
method, A/B test two prompts, switch model providers to cut cost, or fall
back to a cheaper model when one is down. Strategy keeps each option in
its own box behind one interface, so swapping one is a config change, not
a rewrite of the pipeline.

## The problem

A RAG pipeline picks which documents go into the model's context with one
growing `if/elif` chain:

```python
def build_context(query, docs, mode):
    if mode == "keyword":
        ...  # count shared words
    elif mode == "recent":
        ...  # newest first
    elif mode == "hybrid":
        ...  # blend both
```

Every new retrieval idea means editing the function every other mode
depends on, and an experiment can quietly break what works in production.

## The pattern

Put each retrieval method in its own small class behind one shared
interface, and let a registry (often just a dictionary) choose which one
to use. The pipeline never changes.

```python
class Retriever(Protocol):
    def retrieve(self, query: str, docs: list[Document], k: int) -> list[Document]: ...

RETRIEVERS = {"keyword": KeywordRetriever(), "recent": RecencyRetriever(), "hybrid": HybridRetriever()}

def build_context(query, docs, strategy="hybrid", k=2):
    return format(RETRIEVERS[strategy].retrieve(query, docs, k))
```

Adding a vector search retriever is one new class and one dictionary
line. The keyword retriever is never touched.

- [`retrieval.py`](retrieval.py): keyword, recency and hybrid retrievers behind a `Protocol`.
- [`retrieval_functions.py`](retrieval_functions.py): the Pythonic form, plain functions in a dict.
- [`test_retrieval.py`](test_retrieval.py): tests for both, including that they agree.

## Diagram

```mermaid
classDiagram
    direction LR
    class Retriever {
        <<Protocol>>
        +retrieve(query, docs, k) list
    }
    class KeywordRetriever {
        +retrieve(query, docs, k) list
    }
    class RecencyRetriever {
        +retrieve(query, docs, k) list
    }
    class HybridRetriever {
        +recency_weight float
        +retrieve(query, docs, k) list
    }
    class RAGPipeline {
        +build_context(query, docs, strategy)
    }
    Retriever <|.. KeywordRetriever
    Retriever <|.. RecencyRetriever
    Retriever <|.. HybridRetriever
    RAGPipeline --> Retriever : picks one from RETRIEVERS
```

## The Pythonic form

When a strategy has one method and no settings, a function is enough:
`RETRIEVERS = {"keyword": keyword, "recent": recent}`. Use classes when a
strategy needs configuration (the hybrid weight), more than one method,
or state such as a cached index.

## Where else it shows up in AI systems

- **Model providers:** one `complete(prompt)` interface, with a class per provider or model size. The [Router](../router/) example uses exactly this to make its model pluggable.
- **Prompt templates:** one template per task or per model family, chosen by name.
- **Output parsers:** JSON, XML or a regex, picked by what the model was asked to return.

## When to use it

- A growing `if/elif` or `match` on a mode, model name or provider, especially one every new option has to edit.
- You want to add or test options without retesting the ones already in production.
- The option is chosen once, by the caller or by config, from outside.

## Look-alikes

- **Strategy vs Factory.** Strategy is the family of interchangeable classes. The factory only decides which one to hand back. They usually travel together, as here.
- **Strategy vs State.** Both put behaviour behind one interface. With Strategy the caller picks once and it stays. With State the object switches itself as things happen to it. See [State](../state/).
- **Strategy vs Router.** When the choice comes from messy input such as free text, a [Router](../router/) turns it into a clean key first, then a Strategy does the work.

## Run it

```bash
python -m patterns.strategy.retrieval
pytest patterns/strategy
```
