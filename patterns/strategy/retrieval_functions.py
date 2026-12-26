"""The Pythonic form of Strategy: plain functions in a dict.

When a strategy has one method and no settings, a function is enough.
Python functions are first-class objects, so a function *is* a strategy.
Go back to classes when a strategy needs configuration (like
``HybridRetriever``'s weight), more than one method, or state such as a
cached index.

Run it:  python -m patterns.strategy.retrieval_functions
"""

from __future__ import annotations

from collections.abc import Callable

from patterns.strategy.retrieval import SAMPLE_DOCS, Document, tokens

RetrieveFn = Callable[[str, list[Document], int], list[Document]]


def keyword(query: str, docs: list[Document], k: int) -> list[Document]:
    terms = tokens(query)
    scored = [(len(terms & tokens(d.text)), d) for d in docs]
    ranked = sorted(scored, key=lambda pair: (-pair[0], pair[1].doc_id))
    return [d for score, d in ranked if score > 0][:k]


def recent(query: str, docs: list[Document], k: int) -> list[Document]:
    return sorted(docs, key=lambda d: (d.updated, d.doc_id), reverse=True)[:k]


RETRIEVERS: dict[str, RetrieveFn] = {"keyword": keyword, "recent": recent}


def retrieve(query: str, docs: list[Document], strategy: str, k: int = 2) -> list[Document]:
    return RETRIEVERS[strategy](query, docs, k)


if __name__ == "__main__":
    for name in RETRIEVERS:
        ids = [d.doc_id for d in retrieve("refunds days", SAMPLE_DOCS, name)]
        print(f"{name}: {ids}")
