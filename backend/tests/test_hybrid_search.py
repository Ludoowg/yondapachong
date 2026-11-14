from app import models
from app.services.rag import semantic_search
from app.services.rag import embedding
from app.services.rag import BM25
from app.services.rag import hybrid_search

def test_hybrid_search(session, test_rag_chunks, test_rag_chunks_with_embeddings, test_search_for_chunks):

    query = ["Is SaaS hard as a solo founder?"]
    query_embedding = embedding.vectorisation(["query: Is SaaS hard as a solo founder?"])[0]
    bm25_results = BM25.BM25_search(query, session, test_search_for_chunks)
    semantic_search_results = semantic_search.semantic_search(session, test_search_for_chunks, query_embedding)
    hybrid_search_result = hybrid_search.reciprocal_rank_fusion(bm25_results, semantic_search_results)
    assert len(hybrid_search_result) > 0

    for rag, score in hybrid_search_result:
        assert isinstance(rag, models.RagChunk)
        assert isinstance(score, float)

    scores = [
        score
        for rag, score in hybrid_search_result
    ]

    assert scores == sorted(scores, reverse=True)
    # print(hybrid_search_result)
    # for rag, score in hybrid_search_result:
    #     print(rag.text)
    #     print(score)

from app.services.rag import hybrid_search
from app import models


def test_rrf_only_bm25(test_rag_chunks):
    rag1 = test_rag_chunks[0]
    rag2 = test_rag_chunks[1]

    bm25_results = [[
        {
            "rag_id": rag1.id,
            "rag": rag1
        },
        {
            "rag_id": rag2.id,
            "rag": rag2
        }
    ]]

    semantic_results = []

    results = hybrid_search.reciprocal_rank_fusion(bm25_results,semantic_results)

    assert len(results) == 2

    assert results[0][0] == rag1
    assert results[1][0] == rag2

    assert results[0][1] > results[1][1]

def test_rrf_only_semantic(test_rag_chunks_with_embeddings):
    rag1 = test_rag_chunks_with_embeddings[0]
    rag2 = test_rag_chunks_with_embeddings[1]

    bm25_results = [[]]

    semantic_results = [
        (rag1, 0.10),
        (rag2, 0.20)
    ]

    results = hybrid_search.reciprocal_rank_fusion(bm25_results,semantic_results)

    assert len(results) == 2

    assert results[0][0] == rag1
    assert results[1][0] == rag2

    assert results[0][1] > results[1][1]

def test_rrf_empty_results():
    bm25_results = [[]]
    semantic_results = []

    results = hybrid_search.reciprocal_rank_fusion(bm25_results,semantic_results)

    assert results == []