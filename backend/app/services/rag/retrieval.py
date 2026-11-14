from sqlalchemy.orm import Session

from ... import models
from ...observability import langfuse
from . import BM25, embedding, hybrid_search, reranking, semantic_search

from langfuse import observe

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

    bm25_results = BM25.BM25_search([query], db, search)

    query_embedding = embedding.vectorisation([f"query: {query}"])[0]
    semantic_results = semantic_search.semantic_search(db, search, query_embedding)

    bm25_results_normalized = (
        [[]]
        if not bm25_results or not bm25_results[0]
        else bm25_results
    )

    hybrid_results = hybrid_search.reciprocal_rank_fusion( bm25_results_normalized, semantic_results)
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
