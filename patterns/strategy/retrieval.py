"""Strategy pattern: swappable retrieval strategies for a RAG system.

A retrieval-augmented generation (RAG) pipeline has to pick which
documents go into the model's context window. How it picks changes
often: keyword matching for exact product names, recency for chat
memory, a blend of both for a support bot. Each way of picking lives in
its own class behind one interface (``Retriever``). A registry (a plain
dict) chooses one by name, so the pipeline never changes when a new
retrieval method is added or an A/B test swaps one in.

Run it:  python -m patterns.strategy.retrieval
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from typing import Protocol

_WORD = re.compile(r"[a-z0-9]+")


def tokens(text: str) -> set[str]:
    return set(_WORD.findall(text.lower()))


@dataclass(frozen=True)
class Document:
    doc_id: str
    text: str
    updated: date


class Retriever(Protocol):
    """Every retrieval strategy answers one question: which k documents go in the prompt?"""

    def retrieve(self, query: str, docs: list[Document], k: int) -> list[Document]: ...


class KeywordRetriever:
    """Rank by how many query words a document shares. Good for exact names and codes."""

    def retrieve(self, query: str, docs: list[Document], k: int) -> list[Document]:
        query_terms = tokens(query)
        scored = [(len(query_terms & tokens(d.text)), d) for d in docs]
        ranked = sorted(scored, key=lambda pair: (-pair[0], pair[1].doc_id))
        return [d for score, d in ranked if score > 0][:k]


class RecencyRetriever:
    """Newest documents first, ignoring the query. Good for chat memory and changelogs."""

    def retrieve(self, query: str, docs: list[Document], k: int) -> list[Document]:
        return sorted(docs, key=lambda d: (d.updated, d.doc_id), reverse=True)[:k]


class HybridRetriever:
    """Blend keyword overlap with recency, so a fresh relevant document beats a stale one."""

    def __init__(self, recency_weight: float = 0.3) -> None:
        self.recency_weight = recency_weight

    def retrieve(self, query: str, docs: list[Document], k: int) -> list[Document]:
        if not docs:
            return []
        query_terms = tokens(query) or {""}
        newest = max(d.updated for d in docs)
        oldest = min(d.updated for d in docs)
        span = max((newest - oldest).days, 1)

        def score(d: Document) -> float:
            relevance = len(query_terms & tokens(d.text)) / len(query_terms)
            freshness = 1 - (newest - d.updated).days / span
            return (1 - self.recency_weight) * relevance + self.recency_weight * freshness

        ranked = sorted(docs, key=lambda d: (-score(d), d.doc_id))
        return ranked[:k]


# The factory is just a dictionary keyed by the name in your config.
RETRIEVERS: dict[str, Retriever] = {
    "keyword": KeywordRetriever(),
    "recent": RecencyRetriever(),
    "hybrid": HybridRetriever(),
}


def build_context(query: str, docs: list[Document], strategy: str = "hybrid", k: int = 2) -> str:
    """The pipeline step. It never changes when a retrieval strategy is added or swapped."""
    try:
        retriever = RETRIEVERS[strategy]
    except KeyError:
        raise ValueError(f"Unknown retrieval strategy {strategy!r}; choose from {sorted(RETRIEVERS)}") from None
    chosen = retriever.retrieve(query, docs, k)
    return "\n".join(f"[{d.doc_id}] {d.text}" for d in chosen)


SAMPLE_DOCS = [
    Document("refunds-v1", "Refunds are issued within 14 days of a return.", date(2025, 3, 1)),
    Document("refunds-v2", "Refunds are issued within 7 days of a return.", date(2026, 11, 2)),
    Document("shipping", "Standard shipping takes 3 to 5 business days.", date(2026, 6, 10)),
    Document("release-notes", "New dashboard released with dark mode.", date(2026, 12, 20)),
]


if __name__ == "__main__":
    question = "How many days until refunds are issued?"
    for name in RETRIEVERS:
        print(f"--- {name}\n{build_context(question, SAMPLE_DOCS, strategy=name)}\n")
