from sqlalchemy.orm import Session

from ... import models


def semantic_search(db: Session, search: models.Search, query_embedding: list[float], limit: int = 30):

    distance = models.RagChunk.embedding.cosine_distance(query_embedding)

    post_results = (
        db.query(models.RagChunk,distance.label("distance"))
        .join(models.SearchPost, models.RagChunk.post_id == models.SearchPost.post_id)
        .filter(models.SearchPost.search_id == search.id, models.RagChunk.embedding.is_not(None))
        .order_by(distance)
        .limit(limit)
        .all()
    )

    comment_results = (
        db.query(models.RagChunk, distance.label("distance"))
        .join(models.SearchComment, models.RagChunk.comment_id == models.SearchComment.comment_id)
        .filter(models.SearchComment.search_id == search.id, models.RagChunk.embedding.is_not(None))
        .order_by(distance)
        .limit(limit)
        .all()
    )

    results = post_results + comment_results

    results.sort(key=lambda x: x[1])

    return results[:limit]