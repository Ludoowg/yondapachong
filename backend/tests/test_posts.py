from app import schemas
import pytest


def test_get_all_posts(authorized_client, test_posts):
    res = authorized_client.get("/posts/")

    posts_list = [
        schemas.PostOut.model_validate(post)
        for post in test_posts
    ]

    assert posts_list[0].id == test_posts[0].id
    assert res.status_code == 200
    assert len(res.json()) == len(test_posts)
    print(res.json())




@pytest.mark.parametrize(
    "reddit_id, subreddit_index, author, title, content, url, created_at, fetched_at",
    [
        (
            "t3_post1",
            0,
            "alice",
            "First SaaS post",
            "Content one",
            "https://www.reddit.com/r/SaaS/comments/post1",
            "2026-10-01T00:00:00Z",
            "2026-10-01T00:00:00Z",
        ),
        (
            "t3_post2",
            0,
            "bob",
            "Second SaaS post",
            "Content two",
            "https://www.reddit.com/r/SaaS/comments/post2",
            "2026-10-02T00:00:00Z",
            "2026-10-02T00:00:00Z",
        ),
        (
            "t3_post3",
            1,
            "carol",
            "First startups post",
            "Content three",
            "https://www.reddit.com/r/startups/comments/post3",
            "2026-10-03T00:00:00Z",
            "2026-10-03T00:00:00Z",
        ),
        (
            "t3_post4",
            1,
            "dave",
            "Second startups post",
            "Content four",
            "https://www.reddit.com/r/startups/comments/post4",
            "2026-10-04T00:00:00Z",
            "2026-10-04T00:00:00Z",
        ),
    ]
)
def test_create_post(authorized_client, test_subreddits, reddit_id, subreddit_index, author, title, content, url, created_at, fetched_at):
    res = authorized_client.post("/posts/", json={"reddit_id": reddit_id, 
    "subreddit_id": test_subreddits[subreddit_index].id, 
    "author": author, 
    "title": title, 
    "content": content, 
    "url": url, 
    "created_at": created_at, 
    "fetched_at": fetched_at
    }) 

    create_post = schemas.PostOut(**res.json())
    assert create_post.author == author
    assert create_post.title == title
    assert create_post.content == content
    assert res.status_code == 201

    
def test_unauthorized_create_post(client, test_subreddits):
    res = client.post("/posts/", json={"reddit_id": "t3_post3",
    "subreddit_id": 1, 
    "author": "carol",
    "title": "First startups post",
    "content": "Content three",
    "url": "https://www.reddit.com/r/startups/comments/post3",
    "created_at": "2026-10-03T00:00:00Z", 
    "fetched_at": "2026-10-03T00:00:00Z",
    }) 

    assert res.status_code == 401





def test_unauthorized_user_delete_post(client, test_subreddits, test_posts):
    res = client.delete(f"/posts/{test_posts[0].id}")

    assert res.status_code == 401


def test_create_post_without_subreddit(authorized_client):
    res = authorized_client.post("/posts/", json={"reddit_id": "t3_post3",
    "subreddit_id": 1, 
    "author": "michel",
    "title": "First startups post",
    "content": "Content three",
    "url": "https://www.reddit.com/r/startups/comments/post3",
    "created_at": "2026-10-03T00:00:00Z", 
    "fetched_at": "2026-10-03T00:00:00Z",
    }) 

    assert res.status_code == 404
    assert res.json().get("detail") == "the subreddit of the post doesn't exist"