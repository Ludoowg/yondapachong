import logging

import pytest
from fastapi.testclient import TestClient

from app.main import app, preload_reranker
from app.services.rag import reranking


def test_lifespan_preloads_reranker_once_before_requests(monkeypatch):
    events = []
    monkeypatch.setattr("app.main.fail_interrupted_searches", lambda: events.append("searches"))
    monkeypatch.setattr("app.main.preload_reranker", lambda: events.append("reranker"))
    monkeypatch.setattr("app.main.langfuse.flush", lambda: events.append("flush"))

    with TestClient(app) as client:
        assert events == ["searches", "reranker"]
        response = client.get("/")
        assert response.status_code == 200

    assert events == ["searches", "reranker", "flush"]


def test_preload_reranker_logs_model_device_and_duration(monkeypatch, caplog):
    class _Model:
        model = type("Inner", (), {"device": type("Device", (), {"type": "cpu"})()})()

    calls = []

    def fake_get_reranker():
        calls.append("load")
        return _Model()

    monkeypatch.setattr("app.main.get_reranker", fake_get_reranker)
    caplog.set_level(logging.INFO, logger="uvicorn.error")

    preload_reranker()

    assert calls == ["load"]
    assert "Loading reranker model BAAI/bge-reranker-v2-m3" in caplog.text
    assert "Reranker model BAAI/bge-reranker-v2-m3 loaded on cpu in" in caplog.text
    assert "seconds" in caplog.text
    assert "Reranker initialization finished" in caplog.text


def test_preload_failure_stops_startup(monkeypatch):
    monkeypatch.setattr("app.main.fail_interrupted_searches", lambda: None)

    def fail():
        raise RuntimeError("weights missing")

    monkeypatch.setattr("app.main.preload_reranker", fail)

    with pytest.raises(RuntimeError, match="weights missing"), TestClient(app):
        pass


def test_startup_and_search_share_one_reranker(monkeypatch, caplog):
    instances = []

    class _Encoder:
        def __init__(self, name):
            instances.append(self)
            self.name = name
            self.model = type("Inner", (), {"device": type("Device", (), {"type": "cpu"})()})()

        def predict(self, pairs):
            return [0.5 for _ in pairs]

    monkeypatch.setattr(reranking, "CrossEncoder", _Encoder)
    monkeypatch.setattr(reranking, "reranker", None)
    caplog.set_level(logging.INFO, logger="uvicorn.error")

    preload_reranker()
    chunk = type("Chunk", (), {"text": "already loaded"})()
    reranking.reranking("question", [(chunk, 0.2)])

    assert len(instances) == 1
    assert instances[0].name == "BAAI/bge-reranker-v2-m3"
    assert reranking.reranker is instances[0]
    assert "loaded on cpu in" in caplog.text
