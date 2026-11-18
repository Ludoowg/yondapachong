from datetime import UTC, datetime, timedelta
from threading import Barrier, Thread

import pytest
from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.exc import IntegrityError

from app import models, schemas
from app.database_test import TestingSessionLocal
from app.main import INTERRUPTED_SEARCH_MESSAGE, fail_interrupted_searches
from app.routers.search import create_search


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

    assert res.status_code == 202
    body = res.json()
    assert body["status"] == "pending"
    assert "id" in body

    session.expire_all()
    search = session.query(models.Search).filter(models.Search.id == body["id"]).one()

    assert search.query == "How do SaaS founders validate ideas?"
    assert search.embedding is not None
    assert len(search.embedding) == 384
    assert search.status == "done"
    assert search.error is None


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


def test_startup_marks_pending_searches_as_failed(session, monkeypatch):
    user = models.User(username="restarted", email="restarted@example.com", password_hash="hashed")
    session.add(user)
    session.flush()
    pending = models.Search(user_id=user.id, query="still running", status="pending")
    finished = models.Search(user_id=user.id, query="already done", status="done", response="ok")
    session.add_all([pending, finished])
    session.commit()
    pending_id = pending.id
    finished_id = finished.id

    monkeypatch.setattr("app.main.SessionLocal", TestingSessionLocal)
    fail_interrupted_searches()

    session.expire_all()
    interrupted = session.get(models.Search, pending_id)
    completed = session.get(models.Search, finished_id)

    assert interrupted.status == "failed"
    assert interrupted.error == INTERRUPTED_SEARCH_MESSAGE
    assert completed.status == "done"
    assert completed.response == "ok"
    assert completed.error is None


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


def test_get_all_search(authorized_client, session, test_searches):
    older, newer = test_searches
    older.created_at = datetime(2026, 10, 1, tzinfo=UTC)
    newer.created_at = datetime(2026, 10, 2, tzinfo=UTC)

    other_user = models.User(username="historyother", email="historyother@example.com", password_hash="fake")
    session.add(other_user)
    session.flush()
    session.add(models.Search(
        user_id=other_user.id,
        query="Private history",
        created_at=datetime(2026, 10, 3, tzinfo=UTC),
    ))
    session.commit()

    res = authorized_client.get("/search/")

    assert res.status_code == 200
    body = res.json()
    assert [item["id"] for item in body] == [newer.id, older.id]
    assert set(body[0]) == {"id", "query", "status", "created_at"}
    assert "posts" not in body[0]
    assert "comments" not in body[0]
    assert "subreddits" not in body[0]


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

    res = authorized_client.post("/search/", json={"query": "How to validate a SaaS idea?"})

    assert res.status_code == 202
    assert res.json()["status"] == "pending"
    search_id = res.json()["id"]

    session.expire_all()
    stored = session.query(models.Search).filter(models.Search.id == search_id).one()

    assert stored.status == "done"
    assert stored.error is None
    assert stored.response == llm_response.response
    assert stored.sources == [source.model_dump() for source in llm_response.sources]

    calls = {"rag": 0}

    def fail_if_called(search, db):
        calls["rag"] += 1
        raise AssertionError("rag_pipeline should not run on GET")

    monkeypatch.setattr("app.routers.search.rag_pipeline", fail_if_called)

    fetched = authorized_client.get(f"/search/{stored.id}")

    assert fetched.status_code == 200
    assert fetched.json()["status"] == "done"
    assert fetched.json()["error"] is None
    assert fetched.json()["response"] == llm_response.response
    assert fetched.json()["sources"] == [source.model_dump() for source in llm_response.sources]
    assert calls["rag"] == 0


def test_failed_pipeline_marks_search_as_failed(authorized_client, session, monkeypatch):
    _stub_search_pipeline(
        monkeypatch,
        schemas.SearchResult(query="How do SaaS founders validate ideas?", response="unused", sources=[]),
    )

    def failing_parse(items, db, search):
        raise RuntimeError("pipeline failed")

    monkeypatch.setattr("app.routers.search.parse_data", failing_parse)

    res = authorized_client.post("/search/", json={"query": "How do SaaS founders validate ideas?"})

    assert res.status_code == 202
    search_id = res.json()["id"]

    session.expire_all()
    search = session.query(models.Search).filter(models.Search.id == search_id).one()

    assert search.status == "failed"
    assert search.error == "The search could not be completed. Please try again later."
    assert search.response is None

    fetched = authorized_client.get(f"/search/{search_id}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "failed"
    assert fetched.json()["error"] == "The search could not be completed. Please try again later."


def test_missing_reddit_urls_marks_search_as_failed(authorized_client, session, monkeypatch):
    _stub_search_pipeline(
        monkeypatch,
        schemas.SearchResult(query="How do SaaS founders validate ideas?", response="unused", sources=[]),
    )

    def no_reddit_urls(query):
        raise RuntimeError("The agent did not return any valid Reddit search URL")

    monkeypatch.setattr("app.routers.search.reddit_url_generator", no_reddit_urls)

    res = authorized_client.post("/search/", json={"query": "How do SaaS founders validate ideas?"})

    assert res.status_code == 202
    search_id = res.json()["id"]

    session.expire_all()
    search = session.query(models.Search).filter(models.Search.id == search_id).one()

    assert search.status == "failed"
    assert search.error == "No Reddit URL could be found for this search."


def test_get_one_search(authorized_client, test_searches):
    search = test_searches[0]

    res = authorized_client.get(f"/search/{search.id}")

    assert res.status_code == 200
    assert res.json()["id"] == search.id
    assert res.json()["query"] == search.query
    assert res.json()["status"] == "pending"


def test_get_one_search_not_found(authorized_client):
    res = authorized_client.get("/search/999999")

    assert res.status_code == 404
    assert res.json()["detail"] == "search with id 999999 not found"


def test_get_search_unauthorized(client):
    res = client.get("/search/")

    assert res.status_code == 401


def test_delete_search(authorized_client, test_searches, session):
    search = test_searches[0]
    search.status = "done"
    session.commit()
    search_id = search.id
    remaining_id = test_searches[1].id

    res = authorized_client.delete(f"/search/{search_id}")

    assert res.status_code == 204

    session.expire_all()
    deleted = session.get(models.Search, search_id)

    assert deleted is not None
    assert deleted.deleted_at is not None
    assert search_id not in [item["id"] for item in authorized_client.get("/search/").json()]
    assert remaining_id in [item["id"] for item in authorized_client.get("/search/").json()]
    assert authorized_client.get(f"/search/{search_id}").status_code == 404
    assert authorized_client.delete(f"/search/{search_id}").status_code == 404


def test_delete_pending_search_returns_409(authorized_client, test_searches, session, monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("pipeline should not run")

    monkeypatch.setattr("app.routers.search.run_search_pipeline", fail_if_called)
    search_id = test_searches[0].id

    res = authorized_client.delete(f"/search/{search_id}")

    assert res.status_code == 409
    assert res.json()["detail"] == "A search in progress cannot be deleted."

    session.expire_all()
    search = session.get(models.Search, search_id)
    assert search.status == "pending"
    assert search.deleted_at is None

    blocked = authorized_client.post("/search/", json={"query": "another search"})
    assert blocked.status_code == 409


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


def _add_searches(session, user_id, count, created_at):
    session.add_all([
        models.Search(
            user_id=user_id,
            query=f"search {created_at.isoformat()} {index}",
            created_at=created_at,
            status="done",
        )
        for index in range(count)
    ])
    session.commit()


@pytest.mark.parametrize("query", ["", " ", "   ", "  ab  ", "ab", "a" * 256])
def test_search_query_length_returns_422(authorized_client, query):
    res = authorized_client.post("/search/", json={"query": query})

    assert res.status_code == 422


def test_search_limit_returns_429_before_pipeline(authorized_client, session, test_user, monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("pipeline should not run")

    monkeypatch.setattr("app.routers.search.run_search_pipeline", fail_if_called)
    _add_searches(session, test_user["id"], 10, datetime.now(UTC) - timedelta(hours=1))

    res = authorized_client.post("/search/", json={"query": "one more search"})

    assert res.status_code == 429
    assert res.json()["detail"] == "You have reached the limit of 10 searches per 24 hours."


def test_pending_search_blocks_another_search(authorized_client, session, test_user, monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("pipeline should not run")

    monkeypatch.setattr("app.routers.search.run_search_pipeline", fail_if_called)
    session.add(models.Search(user_id=test_user["id"], query="already running", status="pending"))
    session.commit()

    res = authorized_client.post("/search/", json={"query": "another search"})

    assert res.status_code == 409
    assert res.json()["detail"] == "A search is already in progress."


def test_deleted_searches_still_count_toward_limit(authorized_client, session, test_user, monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("pipeline should not run")

    monkeypatch.setattr("app.routers.search.run_search_pipeline", fail_if_called)
    _add_searches(session, test_user["id"], 10, datetime.now(UTC) - timedelta(hours=1))
    session.query(models.Search).update(
        {models.Search.deleted_at: datetime.now(UTC)},
        synchronize_session=False,
    )
    session.commit()

    res = authorized_client.post("/search/", json={"query": "one more search"})

    assert res.status_code == 429
    assert res.json()["detail"] == "You have reached the limit of 10 searches per 24 hours."


def test_deleted_pending_search_still_blocks_another_search(authorized_client, session, test_user, monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("pipeline should not run")

    monkeypatch.setattr("app.routers.search.run_search_pipeline", fail_if_called)
    session.add(models.Search(
        user_id=test_user["id"],
        query="already running",
        status="pending",
        deleted_at=datetime.now(UTC),
    ))
    session.commit()

    res = authorized_client.post("/search/", json={"query": "another search"})

    assert res.status_code == 409
    assert res.json()["detail"] == "A search is already in progress."


def test_search_older_than_24_hours_does_not_count_toward_limit(authorized_client, session, test_user, monkeypatch):
    _stub_search_pipeline(
        monkeypatch,
        schemas.SearchResult(query="allowed search", response="allowed", sources=[]),
    )
    now = datetime.now(UTC)
    _add_searches(session, test_user["id"], 9, now - timedelta(hours=1))
    _add_searches(session, test_user["id"], 1, now - timedelta(hours=25))

    res = authorized_client.post("/search/", json={"query": "allowed search"})

    assert res.status_code == 202
    assert res.json()["status"] == "pending"


def _user(user_id):
    return type("User", (), {"id": user_id})()


def _post_search(user, query):
    db = TestingSessionLocal()
    background = BackgroundTasks()
    try:
        accepted = create_search(
            schemas.SearchCreate(query=query),
            background,
            db,
            user,
        )
        for task in background.tasks:
            task.func(*task.args, **task.kwargs)
        return accepted
    except HTTPException as error:
        return error
    finally:
        db.close()


def _overlapping_vectorisation(parties):
    barrier = Barrier(parties)
    outcomes = []

    def slow_vectorisation(texts):
        barrier.wait(timeout=5)
        return [[0.01] * 384]

    def attempt(user, query):
        outcomes.append(_post_search(user, query))

    return slow_vectorisation, outcomes, attempt


def test_concurrent_requests_allow_one_pending_search(session, monkeypatch):
    user = models.User(username="racer", email="racer@example.com", password_hash="fake")
    session.add(user)
    session.commit()
    user_id = user.id
    pipeline_calls = []
    slow_vectorisation, outcomes, attempt = _overlapping_vectorisation(2)

    monkeypatch.setattr("app.routers.search.embedding.vectorisation", slow_vectorisation)
    monkeypatch.setattr(
        "app.routers.search.run_search_pipeline",
        lambda search_id: pipeline_calls.append(search_id),
    )

    threads = [
        Thread(target=attempt, args=(_user(user_id), "first concurrent search")),
        Thread(target=attempt, args=(_user(user_id), "second concurrent search")),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    successes = [outcome for outcome in outcomes if isinstance(outcome, schemas.SearchAccepted)]
    conflicts = [outcome for outcome in outcomes if isinstance(outcome, HTTPException)]

    assert len(successes) == 1
    assert successes[0].status == "pending"
    assert len(conflicts) == 1
    assert conflicts[0].status_code == 409
    assert conflicts[0].detail == "A search is already in progress."
    session.expire_all()
    pending = session.query(models.Search).filter(
        models.Search.user_id == user_id,
        models.Search.status == "pending",
    ).all()
    assert len(pending) == 1
    assert pipeline_calls == [successes[0].id]


def test_concurrent_requests_from_different_users_both_succeed(session, monkeypatch):
    first = models.User(username="racerone", email="racerone@example.com", password_hash="fake")
    second = models.User(username="racertwo", email="racertwo@example.com", password_hash="fake")
    session.add_all([first, second])
    session.commit()
    first_id = first.id
    second_id = second.id
    pipeline_calls = []
    slow_vectorisation, outcomes, attempt = _overlapping_vectorisation(2)

    monkeypatch.setattr("app.routers.search.embedding.vectorisation", slow_vectorisation)
    monkeypatch.setattr(
        "app.routers.search.run_search_pipeline",
        lambda search_id: pipeline_calls.append(search_id),
    )

    threads = [
        Thread(target=attempt, args=(_user(first_id), "first user search")),
        Thread(target=attempt, args=(_user(second_id), "second user search")),
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(outcomes) == 2
    assert all(isinstance(outcome, schemas.SearchAccepted) for outcome in outcomes)
    assert {outcome.status for outcome in outcomes} == {"pending"}
    session.expire_all()
    pending_users = {
        row.user_id
        for row in session.query(models.Search).filter(models.Search.status == "pending")
    }
    assert pending_users == {first_id, second_id}
    assert sorted(pipeline_calls) == sorted(outcome.id for outcome in outcomes)


def test_done_search_allows_another_search(authorized_client, session, test_user, monkeypatch):
    monkeypatch.setattr("app.routers.search.embedding.vectorisation", lambda texts: [[0.01] * 384])
    monkeypatch.setattr("app.routers.search.run_search_pipeline", lambda search_id: None)
    session.add(models.Search(user_id=test_user["id"], query="already finished", status="done"))
    session.commit()

    res = authorized_client.post("/search/", json={"query": "a new search"})

    assert res.status_code == 202
    assert res.json()["status"] == "pending"


def test_other_integrity_error_keeps_generic_detail(authorized_client, session, monkeypatch):
    monkeypatch.setattr("app.routers.search.embedding.vectorisation", lambda texts: [[0.01] * 384])
    pipeline_called = False

    def fail_if_called(search_id):
        nonlocal pipeline_called
        pipeline_called = True

    monkeypatch.setattr("app.routers.search.run_search_pipeline", fail_if_called)

    def raise_other_integrity_error():
        diag = type("Diag", (), {"constraint_name": "searches_user_id_fkey"})()
        orig = type("Orig", (Exception,), {"diag": diag})("foreign key")
        raise IntegrityError("INSERT INTO searches", {}, orig)

    monkeypatch.setattr(session, "commit", raise_other_integrity_error)

    res = authorized_client.post("/search/", json={"query": "integrity error"})

    assert res.status_code == 409
    assert res.json()["detail"] == "database integrity error"
    assert pipeline_called is False
