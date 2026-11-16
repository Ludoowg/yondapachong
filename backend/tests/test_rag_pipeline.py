import pytest

from app import models, schemas
from app.services.rag import rag_pipeline

pytestmark = pytest.mark.integration

def test_rag_pipeline(session, test_searches, test_rag_chunks_with_embeddings, test_rag_chunks, test_posts, test_comments):
    search = test_searches[0]

    for post in test_posts:
        session.add(models.SearchPost(search_id=search.id, post_id=post.id))

    for comment in test_comments:
        session.add(models.SearchComment(search_id=search.id, comment_id=comment.id))

    session.commit()

    LLM_response = rag_pipeline.rag_pipeline(search, session)
    print(LLM_response.model_dump_json(indent=2))

    known_urls = {post.url for post in test_posts} | {comment.url for comment in test_comments}

    assert LLM_response is not None
    assert LLM_response.query == search.query
    assert isinstance(LLM_response.response, str)
    assert len(LLM_response.response) > 0
    assert isinstance(LLM_response.sources, list)
    assert len(LLM_response.sources) > 0

    for source in LLM_response.sources:
        assert isinstance(source, schemas.Source)
        assert isinstance(source.source_id, int)
        assert source.url in known_urls


def test_rag_pipeline_post_url(session, test_searches, test_posts):
    search = test_searches[0]
    post = test_posts[3]

    chunk = models.RagChunk(
        source_type="post",
        post_id=post.id,
        comment_id=None,
        chunk_index=0,
        text="Founders should validate a SaaS idea before building the product.",
        start_char=0,
        end_char=68,
        embedding=None,
    )

    session.add(chunk)
    session.add(models.SearchPost(search_id=search.id, post_id=post.id))
    session.commit()

    LLM_response = rag_pipeline.rag_pipeline(search, session)
    print(LLM_response.model_dump_json(indent=2))

    assert len(LLM_response.response) > 0
    assert len(LLM_response.sources) > 0

    for source in LLM_response.sources:
        assert source.url == post.url


def test_rag_pipeline_comment_url_comes_from_comment(session, test_searches, test_posts, test_comments):
    search = test_searches[0]
    comment = test_comments[2]
    post = test_posts[1]

    chunk = models.RagChunk(
        source_type="comment",
        post_id=None,
        comment_id=comment.id,
        chunk_index=0,
        text="A landing page can show whether users want the SaaS.",
        start_char=0,
        end_char=54,
        embedding=None,
    )

    session.add(chunk)
    session.add(models.SearchComment(search_id=search.id, comment_id=comment.id))
    session.commit()

    LLM_response = rag_pipeline.rag_pipeline(search, session)
    print(LLM_response.model_dump_json(indent=2))

    assert comment.post_id == post.id
    assert comment.url != post.url
    assert len(LLM_response.response) > 0
    assert len(LLM_response.sources) > 0

    for source in LLM_response.sources:
        assert source.url == comment.url


def test_rag_pipeline_no_rag(session, test_searches):
    search = test_searches[0]

    LLM_response = rag_pipeline.rag_pipeline(search, session)
    print(LLM_response.model_dump_json(indent=2))

    assert len(LLM_response.response) > 0
    assert LLM_response.sources == []
