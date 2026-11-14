import BM25
from sqlalchemy.orm import Session

from ... import models


def BM25_search(query: list[str], db: Session, search: models.Search):

    # Load RagChunks from DB
    post_rags = (
        db.query(models.RagChunk).join(models.SearchPost,models.RagChunk.post_id == models.SearchPost.post_id)
        .filter(models.SearchPost.search_id == search.id)
        .all()
    )

    comment_rags = (
        db.query(models.RagChunk).join(models.SearchComment,models.RagChunk.comment_id == models.SearchComment.comment_id)
        .filter(models.SearchComment.search_id == search.id)
        .all()
    )
    
    rags = post_rags + comment_rags

    # BM25 only needs the texts
    list_text = [
        rag.text
        for rag in rags
    ]

    # Build BM25 index
    retriever = BM25.index(list_text)

    # Search
    results = retriever.search(query, k=30)

    if results is None or results[0] is None:
        return

    # Add the real RagChunk id to each BM25 result
    for result in results[0]:
        corpus_index = result["id"]

        rag = rags[corpus_index]

        result["rag_id"] = rag.id

        result["rag"] = rag

    return results

