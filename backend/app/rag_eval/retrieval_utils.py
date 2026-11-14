import json
from pathlib import Path

from sqlalchemy.orm import Session

from app import models
from app.services.rag.retrieval import retrieve


def load_evaluation_dataset() -> list[dict]:
    path = Path(__file__).parent / "evaluation_dataset.json"
    with open(path, "r") as file:
        return json.load(file)


def load_corpus() -> list[dict]:
    path = Path(__file__).parent / "corpus.json"
    with open(path, "r") as file:
        return json.load(file)


def get_retrieval_results(db: Session, search: models.Search, query: str, rag_id_to_eval_id: dict[int, str]) -> dict:
    raw_results = retrieve(db=db, search=search, query=query)

    BM25_result = raw_results["bm25_result"]
    BM25_hits = [] if not BM25_result or not BM25_result[0] else BM25_result[0]
    bm25_ids = [
        rag_id_to_eval_id[result["rag_id"]]
        for result in BM25_hits
    ]

    semantic_search_result = raw_results["semantic_result"]
    semantic_ids = [
        rag_id_to_eval_id[rag.id]
        for rag, distance in semantic_search_result
    ]

    hybrid_result = raw_results["hybrid_result"]
    hybrid_ids = [
        rag_id_to_eval_id[rag.id]
        for rag, rrf_score in hybrid_result
    ]

    reranking_result = raw_results["reranking_result"]
    reranking_ids = [
        rag_id_to_eval_id[rag.id]
        for (rag, rrf_score), rerank_score in reranking_result
    ]

    return {
        "bm25_result": BM25_result,
        "bm25_ids": bm25_ids,
        "semantic_result": semantic_search_result,
        "semantic_ids": semantic_ids,
        "hybrid_result": hybrid_result,
        "hybrid_ids": hybrid_ids,
        "reranking_result": reranking_result,
        "reranking_ids": reranking_ids,
    }
