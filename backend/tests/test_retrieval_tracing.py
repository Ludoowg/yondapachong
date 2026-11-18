from contextlib import contextmanager

import pytest

from app.observability import observation
from app.services.rag import (
    embedding,
    hybrid_search,
    reranking,
    retrieval,
    semantic_search,
)


class _Query:
    def join(self, *args, **kwargs):
        return self

    def filter(self, *args, **kwargs):
        return self

    def all(self):
        return []


class _Database:
    def query(self, *args, **kwargs):
        return _Query()


class _Span:
    def __init__(self):
        self.updates = []

    def update(self, **kwargs):
        self.updates.append(kwargs)


@contextmanager
def _recording_observation(opened, **kwargs):
    span = _Span()
    opened.append({"name": kwargs["name"], "as_type": kwargs.get("as_type", "span"), "span": span})
    yield span


def test_untraced_embedding_cost_is_attached_once_then_cleared(monkeypatch):
    class _Parameter:
        device = type("Device", (), {"type": "cpu"})()

    class _Module:
        def parameters(self):
            yield _Parameter()

    monkeypatch.setattr(embedding, "model", _Module())
    embedding._untraced_load_ms.set(1400.0)
    embedding._untraced_vectorisation.set({
        "duration_ms": 320.0,
        "text_count": 1,
        "dimensions": 384,
    })

    first = embedding.embedding_metadata(1, 384, True)
    second = embedding.embedding_metadata(1, 384, True)

    assert first["prior_untraced_model_load_ms"] == 1400.0
    assert first["prior_untraced_vectorisation_ms"] == 320.0
    assert first["prior_untraced_vectorisation_text_count"] == 1
    assert first["prior_untraced_vectorisation_dimensions"] == 384
    assert "prior_untraced_model_load_ms" not in second
    assert "prior_untraced_vectorisation_ms" not in second


def test_observation_does_not_create_a_root_trace(monkeypatch):
    calls = []
    monkeypatch.setattr("app.observability._has_parent_span", lambda: False)
    monkeypatch.setattr(
        "app.observability.langfuse.start_as_current_observation",
        lambda **kwargs: calls.append(kwargs),
    )

    with observation("query-embedding", as_type="embedding", model="test-model") as current:
        current.update(metadata={"text_count": 1})

    assert calls == []
    assert current.metadata["text_count"] == 1
    assert current.metadata["duration_ms"] >= 0


def test_observation_records_duration_when_it_fails(monkeypatch):
    monkeypatch.setattr("app.observability._has_parent_span", lambda: False)

    with pytest.raises(RuntimeError), observation("bm25-search") as current:
        raise RuntimeError("boom")

    assert "duration_ms" in current.metadata


def test_retrieve_creates_nested_observations_without_a_new_trace(monkeypatch):
    opened = []
    monkeypatch.setattr("app.observability._has_parent_span", lambda: True)
    monkeypatch.setattr(
        "app.observability.langfuse.start_as_current_observation",
        lambda **kwargs: _recording_observation(opened, **kwargs),
    )

    class _Parameter:
        device = type("Device", (), {"type": "cpu"})()

    class _Module:
        def parameters(self):
            yield _Parameter()

    class _Reranker:
        model = _Module()

        def predict(self, pairs):
            return [0.2 for _ in pairs]

    monkeypatch.setattr(embedding, "tokenizer", object())
    monkeypatch.setattr(embedding, "model", _Module())
    monkeypatch.setattr(embedding, "ensure_loaded", lambda: None)
    monkeypatch.setattr(embedding, "vectorisation", lambda texts: [[0.1, 0.2]])
    monkeypatch.setattr(semantic_search, "semantic_search", lambda *args, **kwargs: [])
    monkeypatch.setattr(hybrid_search, "reciprocal_rank_fusion", lambda *args, **kwargs: [])
    monkeypatch.setattr(reranking, "reranker", None)
    monkeypatch.setattr(reranking, "get_reranker", lambda: _Reranker())

    search = type("Search", (), {"id": 7, "query": "validate a SaaS idea"})()
    result = retrieval.retrieve(_Database(), search, search.query)

    assert [item["name"] for item in opened] == [
        "bm25-document-load",
        "bm25-search",
        "query-embedding",
        "vector-search",
        "rrf-fusion",
        "reranker-model-loading",
        "reranking",
    ]
    assert opened[2]["as_type"] == "embedding"
    for item in opened:
        metadata = item["span"].updates[-1]["metadata"]
        assert metadata["duration_ms"] >= 0
        assert "query" not in metadata
    query_updates = opened[2]["span"].updates
    query_metadata = query_updates[-1]["metadata"]
    assert query_metadata["model"] == "intfloat/multilingual-e5-small"
    assert query_metadata["text_count"] == 1
    assert query_metadata["dimensions"] == 2
    assert query_metadata["device"] == "cpu"
    assert query_metadata["model_reused"] is True
    assert any(update.get("output") == {"dimensions": 2} for update in query_updates)
    assert result["reranking_result"] == []


def test_document_embeddings_observation_omits_vectors_and_text(monkeypatch):
    opened = []
    monkeypatch.setattr("app.observability._has_parent_span", lambda: True)
    monkeypatch.setattr(
        "app.observability.langfuse.start_as_current_observation",
        lambda **kwargs: _recording_observation(opened, **kwargs),
    )

    class _Chunk:
        text = "private reddit passage"
        embedding = None

    class _QueryWithChunk(_Query):
        def all(self):
            return [_Chunk()]

    database = _Database()
    database.query = lambda *args, **kwargs: _QueryWithChunk()
    database.commit = lambda: None

    monkeypatch.setattr(embedding, "tokenizer", object())
    monkeypatch.setattr(
        embedding,
        "model",
        type("Module", (), {"parameters": lambda self: iter([type("Parameter", (), {"device": type("Device", (), {"type": "cpu"})()})()])})(),
    )
    monkeypatch.setattr(embedding, "vectorisation", lambda texts: [[0.4, 0.5, 0.6]])

    embedding.generate_missing_embeddings(database)

    assert [item["name"] for item in opened] == ["document-embeddings"]
    assert opened[0]["as_type"] == "embedding"
    updates = opened[0]["span"].updates
    assert any(update.get("output") == {"text_count": 1, "dimensions": 3} for update in updates)
    assert "private reddit passage" not in str(updates)
    assert "0.4" not in str(updates[-1]["metadata"])


def test_embedding_span_closes_when_inference_fails(monkeypatch):
    opened = []
    monkeypatch.setattr("app.observability._has_parent_span", lambda: True)
    monkeypatch.setattr(
        "app.observability.langfuse.start_as_current_observation",
        lambda **kwargs: _recording_observation(opened, **kwargs),
    )
    monkeypatch.setattr(embedding, "tokenizer", object())
    monkeypatch.setattr(embedding, "model", object())
    monkeypatch.setattr(embedding, "ensure_loaded", lambda: None)

    def fail(texts):
        raise RuntimeError("inference failed")

    monkeypatch.setattr(embedding, "vectorisation", fail)
    monkeypatch.setattr(semantic_search, "semantic_search", lambda *args, **kwargs: [])
    monkeypatch.setattr(hybrid_search, "reciprocal_rank_fusion", lambda *args, **kwargs: [])
    monkeypatch.setattr(reranking, "reranker", object())
    monkeypatch.setattr(reranking, "get_reranker", lambda: object())

    search = type("Search", (), {"id": 7, "query": "validate a SaaS idea"})()
    with pytest.raises(RuntimeError, match="inference failed"):
        retrieval.retrieve(_Database(), search, search.query)

    query_span = next(item for item in opened if item["name"] == "query-embedding")
    assert query_span["span"].updates[-1]["metadata"]["duration_ms"] >= 0


def test_preloaded_reranker_skips_loading_span(monkeypatch):
    opened = []
    monkeypatch.setattr("app.observability._has_parent_span", lambda: True)
    monkeypatch.setattr(
        "app.observability.langfuse.start_as_current_observation",
        lambda **kwargs: _recording_observation(opened, **kwargs),
    )

    class _Parameter:
        device = type("Device", (), {"type": "cpu"})()

    class _Module:
        def parameters(self):
            yield _Parameter()

    class _Reranker:
        model = _Module()

        def predict(self, pairs):
            return [0.2 for _ in pairs]

    loaded = _Reranker()
    monkeypatch.setattr(embedding, "tokenizer", object())
    monkeypatch.setattr(embedding, "model", _Module())
    monkeypatch.setattr(embedding, "ensure_loaded", lambda: None)
    monkeypatch.setattr(embedding, "vectorisation", lambda texts: [[0.1, 0.2]])
    monkeypatch.setattr(semantic_search, "semantic_search", lambda *args, **kwargs: [])
    monkeypatch.setattr(hybrid_search, "reciprocal_rank_fusion", lambda *args, **kwargs: [])
    monkeypatch.setattr(reranking, "reranker", loaded)

    search = type("Search", (), {"id": 7, "query": "validate a SaaS idea"})()
    retrieval.retrieve(_Database(), search, search.query)

    names = [item["name"] for item in opened]
    assert "reranker-model-loading" not in names
    assert "reranking" in names
    assert reranking.reranker is loaded
