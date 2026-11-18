from langfuse import observe
from sqlalchemy.orm import Session

from ... import models
from ...observability import langfuse, observation
from . import bm25, embedding, hybrid_search, reranking, semantic_search


@observe(
    name="retrieve-context",
    as_type="retriever",
    capture_input=False,
    capture_output=False,
)
def retrieve(db: Session, search: models.Search, query: str) -> dict:
    langfuse.update_current_span(
        input={"query": query},
        metadata={"search_id": search.id},
    )

    bm25_results = bm25.BM25_search([query], db, search)

    reused = embedding.model is not None and embedding.tokenizer is not None
    embedding.ensure_loaded()
    with observation("query-embedding", as_type="embedding", model=embedding.MODELE) as embedded:
        query_embedding = embedding.vectorisation([f"query: {query}"])[0]
        embedded.update(
            metadata=embedding.embedding_metadata(1, len(query_embedding), reused),
            output={"dimensions": len(query_embedding)},
        )
    with observation("vector-search", as_type="retriever") as vectors:
        semantic_results = semantic_search.semantic_search(db, search, query_embedding)
        vectors.update(metadata={"result_count": len(semantic_results), "limit": 30})

    bm25_results_normalized = (
        [[]]
        if not bm25_results or not bm25_results[0]
        else bm25_results
    )

    with observation("rrf-fusion") as fused:
        hybrid_results = hybrid_search.reciprocal_rank_fusion( bm25_results_normalized, semantic_results)
        fused.update(metadata={
            "bm25_result_count": len(bm25_results_normalized[0]),
            "semantic_result_count": len(semantic_results),
            "result_count": len(hybrid_results),
        })
    reranking_results = reranking.reranking(query, hybrid_results)

    bm25_hits = bm25_results_normalized[0]
    langfuse.update_current_span(
        output={
            "bm25_rag_ids": [hit["rag_id"] for hit in bm25_hits],
            "semantic_rag_ids": [rag.id for rag, distance in semantic_results],
            "hybrid_rag_ids": [rag.id for rag, score in hybrid_results],
            "reranked_rag_ids": [
                rag.id
                for (rag, rrf_score), reranking_score in reranking_results
            ],
        },
        metadata={
            "bm25_result_count": len(bm25_hits),
            "semantic_result_count": len(semantic_results),
            "hybrid_result_count": len(hybrid_results),
            "reranking_result_count": len(reranking_results),
        },
    )

    return {
        "bm25_result": bm25_results,
        "semantic_result": semantic_results,
        "hybrid_result": hybrid_results,
        "reranking_result": reranking_results,
    }
