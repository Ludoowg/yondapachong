from app.services.rag import reranking


def test_reranking(test_rag_chunks):
    rag1 = test_rag_chunks[0]
    rag2 = test_rag_chunks[1]
    rag3 = test_rag_chunks[2]

    candidats = [
        (rag1, 0.032),
        (rag2, 0.028),
        (rag3, 0.015),
    ]

    results = reranking.reranking("Is SaaS hard as a solo founder?",candidats,k=3)

    print("RESULTAAAAAAATS === ", results)
    assert results is not None
    assert len(results) == 3

    for candidat, rerank_score in results:
        rag, rrf_score = candidat

        assert rag is not None
        assert isinstance(rrf_score, float)
        assert isinstance(float(rerank_score), float)


def test_reranking_limit_k(test_rag_chunks):
    candidats = [
        (test_rag_chunks[0], 0.03),
        (test_rag_chunks[1], 0.02),
        (test_rag_chunks[2], 0.01),
    ]

    results = reranking.reranking("Is SaaS hard as a solo founder?",candidats,k=2)

    assert len(results) == 2


def test_reranking_sorted_by_reranker_score(test_rag_chunks):
    candidats = [
        (test_rag_chunks[0], 0.03),
        (test_rag_chunks[1], 0.02),
        (test_rag_chunks[2], 0.01),
    ]

    results = reranking.reranking("Is SaaS hard as a solo founder?",candidats,k=3)

    scores = [
        float(rerank_score)
        for candidat, rerank_score in results
    ]

    assert scores == sorted(scores, reverse=True)


def test_reranking_relevance(test_rag_chunks):
    candidats = [
        (test_rag_chunks[0], 0.03),
        (test_rag_chunks[1], 0.02),
        (test_rag_chunks[2], 0.01),
    ]

    results = reranking.reranking("How can I validate a SaaS idea?",candidats,k=3)

    best_rag = results[0][0][0]

    assert "SaaS" in best_rag.text


def test_reranking_no_candidates():
    results = reranking.reranking("test query",[],k=3)

    assert results == []