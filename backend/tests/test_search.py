import pytest

from app import models, schemas


def _stub_search_pipeline(monkeypatch, llm_response):
    monkeypatch.setattr("app.routers.search.embedding.vectorisation", lambda texts: [[0.01] * 384])
    monkeypatch.setattr(
        "app.routers.search.reddit_url_generator",
        lambda query: type("Urls", (), {"urls": ["https://www.reddit.com/r/SaaS/"]})(),
    )
    monkeypatch.setattr("app.routers.search.apify_collector", lambda urls: [])
    monkeypatch.setattr("app.routers.search.parse_data", lambda items, db, search: None)
    monkeypatch.setattr("app.routers.search.generate_missing_embeddings", lambda db: None)
    monkeypatch.setattr("app.routers.search.rag_pipeline", lambda search, db: llm_response)


def test_create_search(authorized_client, session, monkeypatch):
    fake_embedding = [0.01] * 384

    def fake_vectorisation(texts):
        return [fake_embedding]

    _stub_search_pipeline(
        monkeypatch,
        schemas.SearchResult(query="How do SaaS founders validate ideas?", response="Talk to customers.", sources=[]),
    )
    monkeypatch.setattr("app.routers.search.embedding.vectorisation", fake_vectorisation)

    res = authorized_client.post("/search/", json={"query": "How do SaaS founders validate ideas?"})

    assert res.status_code == 201
    assert res.json()["query"] == "How do SaaS founders validate ideas?"

    search = session.query(models.Search).filter(models.Search.query == "How do SaaS founders validate ideas?").first()

    assert search is not None
    assert search.embedding is not None
    assert len(search.embedding) == 384


def test_create_search_uses_query_prefix(authorized_client, monkeypatch):
    received_texts = []

    def fake_vectorisation(texts):
        received_texts.extend(texts)
        return [[0.01] * 384]

    _stub_search_pipeline(
        monkeypatch,
        schemas.SearchResult(query="best SaaS ideas", response="saved", sources=[]),
    )
    monkeypatch.setattr("app.routers.search.embedding.vectorisation", fake_vectorisation)

    authorized_client.post("/search/", json={"query": "best SaaS ideas"})

    assert received_texts == ["query: best SaaS ideas"]


def test_get_other_user_search_returns_404(authorized_client, session):
    other_user = models.User(username="otheruser", email="other@example.com", password_hash="fake")

    session.add(other_user)
    session.commit()
    session.refresh(other_user)

    other_search = models.Search(user_id=other_user.id, query="Private search", embedding=[0.01] * 384)

    session.add(other_search)
    session.commit()

    res = authorized_client.get(f"/search/{other_search.id}")

    assert res.status_code == 404


def test_get_all_search(authorized_client, test_searches):
    res = authorized_client.get("/search/")

    assert res.status_code == 200
    assert len(res.json()) == len(test_searches)

    assert res.json()[0]["id"] == test_searches[0].id
    assert res.json()[1]["id"] == test_searches[1].id


def test_get_one_search_returns_linked_reddit_data(authorized_client, session, test_user):
    search = models.Search(user_id=test_user["id"], query="linked search")
    subreddit = models.Subreddits(reddit_id="t5_linked", name="SaaS", title="SaaS", fetched_at="2026-10-01T00:00:00Z")
    session.add_all([search, subreddit])
    session.flush()

    post = models.Posts(reddit_id="t3_linked", subreddit_id=subreddit.id, title="Validate", content="Talk to customers", url="https://www.reddit.com/r/SaaS/comments/linked", created_at="2026-10-01T00:00:00Z", fetched_at="2026-10-01T00:00:00Z")
    session.add(post)
    session.flush()

    comment = models.Comments(reddit_id="t1_linked", post_id=post.id, title="Comment", content="A landing page works", url="https://www.reddit.com/r/SaaS/comments/linked/comment1", created_at="2026-10-01T00:00:00Z", fetched_at="2026-10-01T00:00:00Z")
    session.add(comment)
    session.flush()

    session.add(models.SearchSubreddit(search_id=search.id, subreddit_id=subreddit.id))
    session.add(models.SearchPost(search_id=search.id, post_id=post.id))
    session.add(models.SearchComment(search_id=search.id, comment_id=comment.id))
    session.commit()

    res = authorized_client.get(f"/search/{search.id}")

    assert res.status_code == 200
    assert res.json()["subreddits"][0]["name"] == "SaaS"
    assert res.json()["posts"][0]["url"] == "https://www.reddit.com/r/SaaS/comments/linked"
    assert res.json()["comments"][0]["content"] == "A landing page works"

    listed = authorized_client.get("/search/")
    match = next(item for item in listed.json() if item["id"] == search.id)
    assert match["posts"][0]["title"] == "Validate"


def test_search_persists_rag_response_and_sources(authorized_client, session, monkeypatch):
    llm_response = schemas.SearchResult(
        query="How to validate a SaaS idea?",
        response="Validate your SaaS idea before investing months in development.",
        sources=[
            schemas.Source(source_id=1, rag_id=101, url="https://www.reddit.com/r/SaaS/comments/post1"),
            schemas.Source(source_id=3, rag_id=103, url="https://www.reddit.com/r/startups/comments/post2"),
        ],
    )
    _stub_search_pipeline(monkeypatch, llm_response)

    pending = models.Search(user_id=session.query(models.User).first().id, query="before rag")
    session.add(pending)
    session.commit()
    session.refresh(pending)
    assert pending.response is None
    assert pending.sources is None
    session.delete(pending)
    session.commit()

    res = authorized_client.post("/search/", json={"query": "How to validate a SaaS idea?"})

    assert res.status_code == 201

    search = session.query(models.Search).filter(models.Search.query == "How to validate a SaaS idea?").one()
    session.expire(search)
    stored = session.query(models.Search).filter(models.Search.id == search.id).one()

    assert stored.response == llm_response.response
    assert stored.sources == [source.model_dump() for source in llm_response.sources]

    calls = {"rag": 0}

    def fail_if_called(search, db):
        calls["rag"] += 1
        raise AssertionError("rag_pipeline should not run on GET")

    monkeypatch.setattr("app.routers.search.rag_pipeline", fail_if_called)

    fetched = authorized_client.get(f"/search/{stored.id}")

    assert fetched.status_code == 200
    assert fetched.json()["response"] == llm_response.response
    assert fetched.json()["sources"] == [source.model_dump() for source in llm_response.sources]
    assert calls["rag"] == 0


def test_failed_pipeline_deletes_incomplete_search(authorized_client, session, monkeypatch):
    _stub_search_pipeline(
        monkeypatch,
        schemas.SearchResult(query="How do SaaS founders validate ideas?", response="unused", sources=[]),
    )

    def failing_parse(items, db, search):
        subreddit = models.Subreddits(
            reddit_id="t5_failed",
            name="SaaS",
            title="SaaS",
            fetched_at="2026-10-01T00:00:00Z",
        )
        db.add(subreddit)
        db.flush()
        db.add(models.SearchSubreddit(search_id=search.id, subreddit_id=subreddit.id))
        db.commit()
        raise RuntimeError("pipeline failed")

    monkeypatch.setattr("app.routers.search.parse_data", failing_parse)

    with pytest.raises(RuntimeError, match="pipeline failed"):
        authorized_client.post("/search/", json={"query": "How do SaaS founders validate ideas?"})

    assert session.query(models.Search).filter(models.Search.query == "How do SaaS founders validate ideas?").first() is None
    assert session.query(models.SearchSubreddit).count() == 0
    assert session.query(models.Subreddits).filter(models.Subreddits.reddit_id == "t5_failed").count() == 1


def test_get_one_search(authorized_client, test_searches):
    search = test_searches[0]

    res = authorized_client.get(f"/search/{search.id}")

    assert res.status_code == 200
    assert res.json()["id"] == search.id
    assert res.json()["query"] == search.query


def test_get_one_search_not_found(authorized_client):
    res = authorized_client.get("/search/999999")

    assert res.status_code == 404
    assert res.json()["detail"] == "search with id 999999 not found"


def test_get_search_unauthorized(client):
    res = client.get("/search/")

    assert res.status_code == 401


def test_delete_search(authorized_client, test_searches, session):
    search_id = test_searches[0].id

    res = authorized_client.delete(f"/search/{search_id}")

    assert res.status_code == 204

    search = (session.query(models.Search).filter(models.Search.id == search_id).first())

    assert search is None


def test_delete_search_not_found(authorized_client):
    res = authorized_client.delete("/search/999999")

    assert res.status_code == 404

def test_delete_other_user_search_returns_404(authorized_client, session):
    other_user = models.User(username="otheruser", email="other@example.com", password_hash="fake")

    session.add(other_user)
    session.commit()

    other_search = models.Search(user_id=other_user.id, query="Other user's search", embedding=[0.01] * 384)

    session.add(other_search)
    session.commit()

    res = authorized_client.delete(f"/search/{other_search.id}")

    assert res.status_code == 404
