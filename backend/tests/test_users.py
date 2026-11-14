from dotenv import load_dotenv
import jwt, os
import pytest
from app import schemas
from app import models


load_dotenv()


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


def test_password_hashing(client, session):

    data = {"username": "hello123", "email": "hello123@gmail.com", "password_hash": "password123"}
    res = client.post("/users/", json=data)
    assert res.status_code == 201
    db_user = session.query(models.User).filter(models.User.email == data["email"]).first()
    assert db_user is not None 
    assert db_user.password_hash != data["password_hash"]


