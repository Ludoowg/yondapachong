from ... import models


def reciprocal_rank_fusion(bm25_results: list[list[dict]], semantic_results: list[tuple[models.RagChunk, float]]):

    rrf_scores = {}
    rag_map = {}

    for rank, result in enumerate(bm25_results[0]):
        rag = result["rag"]
        rag_id = result["rag_id"]
        rag_map[rag_id] = rag
        rrf_scores[rag_id] = (rrf_scores.get(rag_id, 0) + 1 / (60 + rank + 1))

    for rank, (rag, distance) in enumerate(semantic_results):
        rag_id = rag.id
        rag_map[rag_id] = rag
        rrf_scores[rag_id] = (rrf_scores.get(rag_id, 0) + 1 / (60 + rank + 1))

    sorted_scores = sorted(
        rrf_scores.items(),
        key=lambda x: x[1],
        reverse=True
    )

    results = [
    (rag_map[rag_id], score)
    for rag_id, score in sorted_scores
    ]

    return results