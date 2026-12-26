from datetime import date

import pytest

from patterns.strategy import retrieval, retrieval_functions
from patterns.strategy.retrieval import (
    SAMPLE_DOCS,
    Document,
    HybridRetriever,
    KeywordRetriever,
    RecencyRetriever,
    build_context,
)

QUESTION = "How many days until refunds are issued?"


def ids(docs):
    return [d.doc_id for d in docs]


def test_keyword_ranks_by_shared_words_and_drops_misses():
    result = KeywordRetriever().retrieve(QUESTION, SAMPLE_DOCS, k=4)
    assert ids(result)[:2] == ["refunds-v1", "refunds-v2"]
    assert "release-notes" not in ids(result)


def test_recency_ignores_the_query():
    result = RecencyRetriever().retrieve(QUESTION, SAMPLE_DOCS, k=2)
    assert ids(result) == ["release-notes", "refunds-v2"]


def test_hybrid_prefers_the_fresh_relevant_document():
    result = HybridRetriever().retrieve(QUESTION, SAMPLE_DOCS, k=1)
    assert ids(result) == ["refunds-v2"]


def test_hybrid_weight_is_configurable():
    recency_only = HybridRetriever(recency_weight=1.0).retrieve(QUESTION, SAMPLE_DOCS, k=1)
    assert ids(recency_only) == ["release-notes"]


def test_hybrid_handles_no_documents():
    assert HybridRetriever().retrieve(QUESTION, [], k=3) == []


def test_pipeline_swaps_strategy_by_name():
    assert "[refunds-v2]" in build_context(QUESTION, SAMPLE_DOCS, strategy="hybrid", k=1)
    assert "[release-notes]" in build_context(QUESTION, SAMPLE_DOCS, strategy="recent", k=1)


def test_unknown_strategy_is_a_clear_error():
    with pytest.raises(ValueError, match="Unknown retrieval strategy"):
        build_context(QUESTION, SAMPLE_DOCS, strategy="vector")


def test_adding_a_strategy_does_not_touch_the_pipeline(monkeypatch):
    class PinnedRetriever:
        def retrieve(self, query, docs, k):
            return [d for d in docs if d.doc_id == "shipping"][:k]

    monkeypatch.setitem(retrieval.RETRIEVERS, "pinned", PinnedRetriever())
    assert build_context(QUESTION, SAMPLE_DOCS, strategy="pinned") == (
        "[shipping] Standard shipping takes 3 to 5 business days."
    )


@pytest.mark.parametrize("name", ["keyword", "recent"])
def test_function_form_matches_class_form(name):
    classes = {"keyword": KeywordRetriever(), "recent": RecencyRetriever()}
    expected = classes[name].retrieve(QUESTION, SAMPLE_DOCS, 3)
    assert retrieval_functions.retrieve(QUESTION, SAMPLE_DOCS, name, k=3) == expected


def test_ties_are_broken_deterministically():
    docs = [
        Document("b", "refunds", date(2026, 1, 1)),
        Document("a", "refunds", date(2026, 1, 1)),
    ]
    assert ids(KeywordRetriever().retrieve("refunds", docs, k=2)) == ["a", "b"]
