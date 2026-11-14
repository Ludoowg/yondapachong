from dotenv import load_dotenv
import jwt, os
import pytest
from app import schemas
from app import models


load_dotenv()


@pytest.mark.parametrize("username, password", [
    ("ab", "password123"),
    ("a" * 51, "password123"),
    ("validname", "short"),
    ("validname", "p" * 129),
])
def test_create_user_rejects_invalid_lengths(client, username, password):
    res = client.post("/users/", json={
        "username": username,
        "email": "valid@example.com",
        "password_hash": password,
    })

    assert res.status_code == 422


def test_create_user(client):
    res = client.post("/users/", json={"username": "hello123", "email": "hello123@gmail.com", "password_hash": "password123"})
    new_user = schemas.UserOut(**res.json())
    assert new_user.email == "hello123@gmail.com"
    assert res.status_code == 201


def test_duplicate_user(client, test_user):
    res = client.post("/users/", json={"username": "graaboum","email": "graagraa@gmail.com", "password_hash":"password123"})
    assert res.status_code == 409
    assert res.json().get("detail") == "username graaboum already exists"


def test_login_user(client, test_user):
    res = client.post("/login", data={"username":test_user["email"], "password":test_user["password"]})
    login_res = schemas.Token(**res.json())
    payload = jwt.decode(login_res.access_token, os.environ["SECRET_KEY"], algorithms=[os.environ["ALGORITHM"]])
    id = payload.get("user_id")
    assert id == test_user["id"]
    assert login_res.token_type == "bearer"
    assert res.status_code == 200


@pytest.mark.parametrize("email, password, status_code", [
    ("wrongemail", "password12", 401),
    (None, "password123", 422),
    ("wrongemail", None, 422),
])
def test_incorrect_login(client, email, password, status_code):
    res = client.post("/login", data={"username": email, "password": password})
    assert res.status_code == status_code


def test_get_current_user(authorized_client, test_user):
    res = authorized_client.get("/users/me")

    assert res.status_code == 200
    assert res.json() == {
        "id": test_user["id"],
        "username": test_user["username"],
        "email": test_user["email"],
    }
    assert "password_hash" not in res.json()


def test_get_current_user_unauthorized(client):
    res = client.get("/users/me")

    assert res.status_code == 401


def test_delete_current_user_removes_only_account_and_searches(authorized_client, session, test_user):
    other_user = models.User(username="otheruser", email="other@example.com", password_hash="fake")
    subreddit = models.Subreddits(reddit_id="t5_keep", name="SaaS", fetched_at="2026-10-01T00:00:00Z")
    session.add_all([other_user, subreddit])
    session.flush()

    post = models.Posts(
        reddit_id="t3_keep",
        subreddit_id=subreddit.id,
        title="Keep this post",
        content="Shared Reddit content",
        url="https://www.reddit.com/r/SaaS/comments/keep",
        created_at="2026-10-01T00:00:00Z",
        fetched_at="2026-10-01T00:00:00Z",
    )
    session.add(post)
    session.flush()

    own_search = models.Search(user_id=test_user["id"], query="my search")
    other_search = models.Search(user_id=other_user.id, query="other search")
    session.add_all([own_search, other_search])
    session.flush()
    session.add(models.SearchPost(search_id=own_search.id, post_id=post.id))
    session.commit()
    deleted_user_id = test_user["id"]
    own_search_id = own_search.id
    other_user_id = other_user.id
    other_search_id = other_search.id
    post_id = post.id

    res = authorized_client.delete("/users/me")

    assert res.status_code == 204
    assert session.query(models.User).filter(models.User.id == deleted_user_id).first() is None
    assert session.query(models.Search).filter(models.Search.id == own_search_id).first() is None
    assert session.query(models.SearchPost).filter(models.SearchPost.search_id == own_search_id).count() == 0
    assert session.query(models.User).filter(models.User.id == other_user_id).one()
    assert session.query(models.Search).filter(models.Search.id == other_search_id).one()
    assert session.query(models.Posts).filter(models.Posts.id == post_id).one()


def test_delete_current_user_unauthorized(client):
    res = client.delete("/users/me")

    assert res.status_code == 401


def test_password_hashing(client, session):

    data = {"username": "hello123", "email": "hello123@gmail.com", "password_hash": "password123"}
    res = client.post("/users/", json=data)
    assert res.status_code == 201
    db_user = session.query(models.User).filter(models.User.email == data["email"]).first()
    assert db_user is not None 
    assert db_user.password_hash != data["password_hash"]


