from app.services.rag import semantic_search
from app.services.rag import embedding

from app.services.rag import semantic_search
from app.services.rag import embedding
from app import models


def test_semantic_search(session, test_rag_chunks_with_embeddings, test_search_for_chunks):
    query_embedding = embedding.vectorisation(["query: how can i get better in combat sport?"])[0]

    results = semantic_search.semantic_search(session, test_search_for_chunks, query_embedding)

    print(results)

    assert len(results) > 0

    first_rag, first_distance = results[0]

    assert first_rag is not None
    assert isinstance(first_distance, float)

    assert "MMA" in first_rag.text

    distances = [
        distance
        for rag, distance in results
    ]

    assert distances == sorted(distances)


# def test_semantic_search_limit(session, test_rag_chunks_with_embeddings, test_search_for_chunks):
#     query_embedding = embedding.vectorisation([
#         "query: how can i get better in combat sport?"
#     ])[0]

#     results = semantic_search.semantic_search(
#         session,
#         test_search_for_chunks,
#         query_embedding,
#         limit=2
#     )

#     assert len(results) == 2


def test_semantic_search_no_rag(session, test_user):
    search = models.Search(user_id=test_user["id"], query="how can i get better in combat sport?")
    session.add(search)
    session.commit()

    query_embedding = embedding.vectorisation(["query: how can i get better in combat sport?"])[0]

    results = semantic_search.semantic_search(session, search, query_embedding)

    assert results == []

def test_semantic_search_ignores_rag_without_embedding(session, test_rag_chunks_with_embeddings, test_search_for_chunks):
    
    chunk_without_embedding = models.RagChunk(
        source_type="post",
        post_id=None,
        comment_id=None,
        chunk_index=0,
        text="Combat sport MMA training",
        start_char=0,
        end_char=25,
        embedding=None
    )

    session.add(chunk_without_embedding)
    session.commit()

    query_embedding = embedding.vectorisation(["query: how can i get better in combat sport?"])[0]

    results = semantic_search.semantic_search(session, test_search_for_chunks, query_embedding)

    returned_chunks = [
        rag
        for rag, distance in results
    ]

    assert chunk_without_embedding not in returned_chunks