def test_create_comment_without_post(authorized_client):
    res = authorized_client.post("/comments/",json={
        "reddit_id": "t1_comment1",
        "post_id": 1,
        "author": "michel",
        "title": "First comment",
        "content": "Content three",
        "url": "https://www.reddit.com/r/SaaS/comments/post1/comment1",
        "created_at": "2026-10-03T00:00:00Z",
        "fetched_at": "2026-10-03T00:00:00Z",
    }
)

    assert res.status_code == 404
    assert res.json().get("detail") == "post with id: 1 does not exist"