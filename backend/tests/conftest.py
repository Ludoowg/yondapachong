import os, pytest 
from dotenv import load_dotenv

os.environ.setdefault("LANGFUSE_TRACING_ENABLED", "false")
os.environ.setdefault("LANGFUSE_TRACING_ENVIRONMENT", "test")

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.oauth2 import create_access_token
from app.database import Base, get_db
from app.database_test import engine, TestingSessionLocal
from app import models
from app.services.rag import embedding

load_dotenv()


@pytest.fixture
def session():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try: 
        yield db
    finally:
        db.close()


@pytest.fixture
def client(session, monkeypatch):
    def override_get_db():
        try: 
            yield session
        finally:
            session.close()
    app.dependency_overrides[get_db] = override_get_db
    # Background search tasks must use the test database, not production SessionLocal.
    monkeypatch.setattr("app.routers.search.SessionLocal", TestingSessionLocal)
    yield TestClient(app)


@pytest.fixture 
def test_user(client):
    user_data = {"username": "graaboum","email": "graagraa@gmail.com", "password_hash":"password123"}
    res = client.post("/users/", json=user_data)
    assert res.status_code == 201
    new_user = res.json()
    new_user["password"] = user_data["password_hash"]
    return new_user


@pytest.fixture
def token(test_user):
    return create_access_token({"user_id": test_user["id"]})


@pytest.fixture
def authorized_client(client, token):
    client.headers = {
        **client.headers,
        "Authorization": f"Bearer {token}"
    }
    return client



@pytest.fixture
def test_subreddits(session):
    subreddits_data = [
        {
            "reddit_id": "t5_saas",
            "name": "SaaS",
            "title": "SaaS",
            "description": "Software as a service",
            "fetched_at": "2026-10-01T00:00:00Z",
        },
        {
            "reddit_id": "t5_startups",
            "name": "startups",
            "title": "Startups",
            "description": "Startups community",
            "fetched_at": "2026-10-01T00:00:00Z",
        },
    ]

    subreddits = [
        models.Subreddits(**subreddit)
        for subreddit in subreddits_data
    ]

    session.add_all(subreddits)
    session.commit()

    return subreddits

 


@pytest.fixture
def test_posts(session, test_subreddits):
    posts_data = [
        {
            "reddit_id": "t3_post1",
            "subreddit_id": test_subreddits[0].id,
            "author": "alice",
            "title": "First SaaS post",
            "content": "Content one",
            "url": "https://www.reddit.com/r/SaaS/comments/post1",
            "created_at": "2026-10-01T00:00:00Z",
            "fetched_at": "2026-10-01T00:00:00Z",
        },
        {
            "reddit_id": "t3_post2",
            "subreddit_id": test_subreddits[0].id,
            "author": "bob",
            "title": "Second SaaS post",
            "content": "Content two",
            "url": "https://www.reddit.com/r/SaaS/comments/post2",
            "created_at": "2026-10-02T00:00:00Z",
            "fetched_at": "2026-10-02T00:00:00Z",
        },
        {
            "reddit_id": "t3_post3",
            "subreddit_id": test_subreddits[1].id,
            "author": "carol",
            "title": "First startups post",
            "content": "Content three",
            "url": "https://www.reddit.com/r/startups/comments/post3",
            "created_at": "2026-10-03T00:00:00Z",
            "fetched_at": "2026-10-03T00:00:00Z",
        },
        {
            "reddit_id": "t3_post4",
            "subreddit_id": test_subreddits[1].id,
            "author": "dave",
            "title": "Second startups post",
            "content": "Content four",
            "url": "https://www.reddit.com/r/startups/comments/post4",
            "created_at": "2026-10-04T00:00:00Z",
            "fetched_at": "2026-10-04T00:00:00Z",
        },
    ]

    posts = [
        models.Posts(**post)
        for post in posts_data
    ]

    session.add_all(posts)
    session.commit()

    return posts


@pytest.fixture
def test_comments(session, test_posts):
    comments_data = [
        {
            "reddit_id": "t1_saas_1",
            "post_id": test_posts[0].id,
            "author": "erin",
            "title": "Comment on SaaS validation",
            "content": "Talk to customers before building.",
            "url": "https://www.reddit.com/r/SaaS/comments/post1/comment1",
            "created_at": "2026-10-01T00:00:00Z",
            "fetched_at": "2026-10-01T00:00:00Z",
        },
        {
            "reddit_id": "t1_saas_2",
            "post_id": test_posts[0].id,
            "author": "frank",
            "title": "Comment on landing pages",
            "content": "A landing page can measure demand.",
            "url": "https://www.reddit.com/r/SaaS/comments/post1/comment2",
            "created_at": "2026-10-01T01:00:00Z",
            "fetched_at": "2026-10-01T01:00:00Z",
        },
        {
            "reddit_id": "t1_fastapi",
            "post_id": test_posts[1].id,
            "author": "grace",
            "title": "Comment on FastAPI",
            "content": "FastAPI works well with PostgreSQL.",
            "url": "https://www.reddit.com/r/SaaS/comments/post2/comment1",
            "created_at": "2026-10-02T00:00:00Z",
            "fetched_at": "2026-10-02T00:00:00Z",
        },
        {
            "reddit_id": "t1_nintendo",
            "post_id": test_posts[2].id,
            "author": "heidi",
            "title": "Comment on Nintendo",
            "content": "The Nintendo Switch has many adventure games.",
            "url": "https://www.reddit.com/r/startups/comments/post3/comment1",
            "created_at": "2026-10-03T00:00:00Z",
            "fetched_at": "2026-10-03T00:00:00Z",
        },
    ]

    comments = [
        models.Comments(**comment)
        for comment in comments_data
    ]

    session.add_all(comments)
    session.commit()

    return comments


@pytest.fixture
def test_searches(session, test_user):
    searches_data = [
        {
            "user_id": test_user["id"],
            "query": "How to validate a SaaS idea?",
            "embedding": [0.01] * 384,
            "status": "pending",
        },
        {
            "user_id": test_user["id"],
            "query": "Best ways to reduce customer churn",
            "embedding": [0.01] * 384,
            "status": "pending",
        },
    ]

    searches = [
        models.Search(**search)
        for search in searches_data
    ]

    session.add_all(searches)
    session.commit()

    return searches


@pytest.fixture
def test_search_for_chunks(session, test_posts, test_comments):
    user = models.User(username="chunksearch", email="chunksearch@example.com", password_hash="hashed")
    session.add(user)
    session.flush()

    search = models.Search(user_id=user.id, query="How to validate a SaaS idea?")
    session.add(search)
    session.flush()

    for post in test_posts:
        session.add(models.SearchPost(search_id=search.id, post_id=post.id))

    for comment in test_comments:
        session.add(models.SearchComment(search_id=search.id, comment_id=comment.id))

    session.commit()
    return search


@pytest.fixture
def test_rag_chunks(session, test_posts, test_comments):
    chunks_data = [
        {
            "source_type": "comment",
            "post_id": None,
            "comment_id": test_comments[2].id,
            "chunk_index": 0,
            "text": "Python FastAPI works well with PostgreSQL for building REST APIs.",
            "start_char": 0,
            "end_char": 65,
            "embedding": None,
        },
        {
            "source_type": "post",
            "post_id": test_posts[2].id,
            "comment_id": None,
            "chunk_index": 0,
            "text": "MMA fighters need strong cardiovascular conditioning and consistent training.",
            "start_char": 0,
            "end_char": 77,
            "embedding": None,
        },
        {
            "source_type": "post",
            "post_id": test_posts[0].id,
            "comment_id": None,
            "chunk_index": 0,
            "text": "SaaS founders can validate an idea by interviewing potential customers before building the product.",
            "start_char": 0,
            "end_char": 105,
            "embedding": None,
        },
        {
            "source_type": "post",
            "post_id": test_posts[0].id,
            "comment_id": None,
            "chunk_index": 1,
            "text": "Customer validation is important for SaaS startups. Founders should test demand before spending months coding.",
            "start_char": 0,
            "end_char": 108,
            "embedding": None,
        },
        {
            "source_type": "comment",
            "post_id": None,
            "comment_id": test_comments[1].id,
            "chunk_index": 0,
            "text": "A good way to validate a startup idea is to create a landing page and measure how many users sign up.",
            "start_char": 0,
            "end_char": 101,
            "embedding": None,
        },
        {
            "source_type": "post",
            "post_id": test_posts[1].id,
            "comment_id": None,
            "chunk_index": 0,
            "text": "Reducing customer churn can improve SaaS retention and increase recurring revenue.",
            "start_char": 0,
            "end_char": 82,
            "embedding": None,
        },
        {
            "source_type": "comment",
            "post_id": None,
            "comment_id": test_comments[3].id,
            "chunk_index": 0,
            "text": "The Nintendo Switch has many popular adventure games.",
            "start_char": 0,
            "end_char": 54,
            "embedding": None,
        },
    ]

    chunks = [
        models.RagChunk(**chunk)
        for chunk in chunks_data
    ]

    session.add_all(chunks)
    session.commit()

    return chunks



@pytest.fixture
def test_rag_chunks_with_embeddings(session, test_posts, test_comments):

    chunks_data = [
        {
            "source_type": "post",
            "post_id": test_posts[2].id,
            "comment_id": None,
            "chunk_index": 0,
            "text": "MMA cardio training for fighters.",
            "start_char": 0,
            "end_char": 33,
        },
        {
            "source_type": "post",
            "post_id": test_posts[0].id,
            "comment_id": None,
            "chunk_index": 0,
            "text": "How to validate a SaaS idea as a solo founder.",
            "start_char": 0,
            "end_char": 48,
        },
        {
            "source_type": "comment",
            "post_id": None,
            "comment_id": test_comments[0].id,
            "chunk_index": 0,
            "text": "SaaS founders should talk to customers before building.",
            "start_char": 0,
            "end_char": 55,
        },
        {
            "source_type": "post",
            "post_id": test_posts[1].id,
            "comment_id": None,
            "chunk_index": 0,
            "text": "FastAPI and PostgreSQL backend development with Python.",
            "start_char": 0,
            "end_char": 55,
        },
    ]

    texts = [
        f"passage: {chunk['text']}"
        for chunk in chunks_data
    ]

    embeddings = embedding.vectorisation(texts)

    chunks = []

    for chunk_data, chunk_embedding in zip(chunks_data, embeddings):
        chunk = models.RagChunk(
            **chunk_data,
            embedding=chunk_embedding
        )
        chunks.append(chunk)

    session.add_all(chunks)
    session.commit()

    return chunks