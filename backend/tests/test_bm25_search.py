from app import models
from app.services.rag import bm25


def test_BM25_search(session, test_rag_chunks, test_search_for_chunks):

    query = ["Is SaaS hard as a solo founder?"]
    results = bm25.BM25_search(query, session, test_search_for_chunks)
    print(results)

    assert results is not None
    assert len(results) == 1
    assert len(results[0]) > 0 

    first_result = results[0][0]
    assert "score" in first_result
    assert "document" in first_result 
    assert first_result["score"] >= 0
    assert isinstance(first_result["document"], str)
    assert "SaaS" in first_result["document"]


def test_BM_25_search_no_rag(session, test_user):
    search = models.Search(user_id=test_user["id"], query="Is SaaS hard as a solo founder?")
    session.add(search)
    session.commit()

    query = ["Is SaaS hard as a solo founder?"]
    results = bm25.BM25_search(query, session, search)

    assert results == [[]]

