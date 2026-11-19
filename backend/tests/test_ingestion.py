from datetime import UTC, datetime

from app import models
from app.services.reddit import reddit_data_parse

data = [
    {
        "dataType": "community",
        "id": "t5_saas",
        "displayName": "SaaS",
        "title": "SaaS",
        "description": "Software as a service",
        "weeklyActiveUsers": 100,
        "weeklyContributions": 50,
        "scrapedAt": "2026-10-01T00:00:00Z"
    },
    {
        "dataType": "post",
        "id": "t3_post1",
        "parsedCommunityName": "SaaS",
        "username": "alice",
        "title": "Test post",
        "body": "hello",
        "url": "https://reddit.com/post1",
        "createdAt": "2026-10-01T00:00:00Z",
        "scrapedAt": "2026-10-01T00:00:00Z"
    },
    {
        "dataType": "comment",
        "id": "t1_comment1",
        "postId": "t3_post1",
        "username": "bob",
        "title": "comment",
        "body": "nice post",
        "url": "https://www.reddit.com/r/SaaS/comments/post1/comment1",
        "createdAt": "2026-10-01T00:00:00Z",
        "scrapedAt": "2026-10-01T00:00:00Z"
    }]

def make_search(session, username="searcher", query="saas"):
    user = models.User(username=username, email=f"{username}@example.com", password_hash="hashed")
    session.add(user)
    session.flush()

    search = models.Search(user_id=user.id, query=query)
    session.add(search)
    session.commit()
    return search

def test_normal_ingestion(session):
    search = make_search(session)

    reddit_data_parse.parse_data(data, session, search)
    db_community = session.query(models.Subreddits).filter(models.Subreddits.reddit_id == data[0]["id"]).first()
    db_post = session.query(models.Posts).filter(models.Posts.reddit_id == data[1]["id"]).first()
    db_comment = session.query(models.Comments).filter(models.Comments.reddit_id == data[2]["id"]).first()

    assert db_community is not None
    assert db_post is not None
    assert db_comment is not None

    assert db_community.reddit_id == data[0]["id"]
    assert db_post.subreddit_id == db_community.id
    assert db_comment.post_id == db_post.id
    assert db_comment.url == data[2]["url"]

    session.expire(db_comment)
    stored_comment = session.query(models.Comments).filter(models.Comments.id == db_comment.id).one()
    assert stored_comment.url == data[2]["url"]

    assert session.query(models.SearchSubreddit).filter(models.SearchSubreddit.search_id == search.id, models.SearchSubreddit.subreddit_id == db_community.id).first() is not None
    assert session.query(models.SearchPost).filter(models.SearchPost.search_id == search.id, models.SearchPost.post_id == db_post.id).first() is not None
    assert session.query(models.SearchComment).filter(models.SearchComment.search_id == search.id, models.SearchComment.comment_id == db_comment.id).first() is not None



def test_parse_data_creates_minimal_subreddit_when_missing(session):
    data_minimal = [
        {
            "dataType": "post",
            "id": "t3_post1",
            "parsedCommunityName": "SaaS",
            "username": "alice",
            "title": "Test post",
            "body": "hello",
            "url": "https://reddit.com/post1",
            "createdAt": "2026-10-01T00:00:00Z",
            "scrapedAt": "2026-10-01T00:00:00Z"
        }
    ]

    search = make_search(session, username="minimal")
    reddit_data_parse.parse_data(data_minimal, session, search)

    subreddit = session.query(models.Subreddits).filter(models.Subreddits.name == data_minimal[0]["parsedCommunityName"]).first()

    post = session.query(models.Posts).filter(models.Posts.reddit_id == data_minimal[0]["id"]).first()

    assert subreddit is not None
    assert subreddit.reddit_id == f"{data_minimal[0]["parsedCommunityName"]}_id"

    assert post is not None
    assert post.subreddit_id == subreddit.id
    assert session.query(models.SearchSubreddit).filter(models.SearchSubreddit.search_id == search.id, models.SearchSubreddit.subreddit_id == subreddit.id).first() is not None
    assert session.query(models.SearchPost).filter(models.SearchPost.search_id == search.id, models.SearchPost.post_id == post.id).first() is not None


def test_parse_data_links_each_search_without_copying_rows(session):
    user = models.User(username="searcher", email="searcher@example.com", password_hash="hashed")
    session.add(user)
    session.flush()

    first_search = models.Search(user_id=user.id, query="saas", status="pending")
    second_search = models.Search(user_id=user.id, query="saas again", status="done")
    session.add_all([first_search, second_search])
    session.commit()

    reddit_data_parse.parse_data(data, session, first_search)
    reddit_data_parse.parse_data(data, session, second_search)
    reddit_data_parse.parse_data(data, session, first_search)

    assert session.query(models.Subreddits).count() == 1
    assert session.query(models.Posts).count() == 1
    assert session.query(models.Comments).count() == 1
    assert session.query(models.SearchSubreddit).filter(models.SearchSubreddit.search_id == first_search.id).count() == 1
    assert session.query(models.SearchPost).filter(models.SearchPost.search_id == first_search.id).count() == 1
    assert session.query(models.SearchComment).filter(models.SearchComment.search_id == first_search.id).count() == 1
    assert session.query(models.SearchSubreddit).filter(models.SearchSubreddit.search_id == second_search.id).count() == 1
    assert session.query(models.SearchPost).filter(models.SearchPost.search_id == second_search.id).count() == 1
    assert session.query(models.SearchComment).filter(models.SearchComment.search_id == second_search.id).count() == 1


def test_parse_data_does_not_create_duplicates(session):
    search = make_search(session, username="duplicates")
    reddit_data_parse.parse_data(data, session, search)
    reddit_data_parse.parse_data(data, session, search)

    subreddit_count = session.query(models.Subreddits).count()
    post_count = session.query(models.Posts).count()
    comment_count = session.query(models.Comments).count()

    assert subreddit_count == 1
    assert post_count == 1
    assert comment_count == 1
    assert session.query(models.SearchSubreddit).filter(models.SearchSubreddit.search_id == search.id).count() == 1
    assert session.query(models.SearchPost).filter(models.SearchPost.search_id == search.id).count() == 1
    assert session.query(models.SearchComment).filter(models.SearchComment.search_id == search.id).count() == 1


def test_parse_data_does_not_create_duplicates_in_one_run(session):
    search = make_search(session, username="one-run")
    reddit_data_parse.parse_data(data + data, session, search)

    subreddit_count = session.query(models.Subreddits).count()
    post_count = session.query(models.Posts).count()
    comment_count = session.query(models.Comments).count()

    assert subreddit_count == 1
    assert post_count == 1
    assert comment_count == 1


def test_parse_data_ignores_comment_when_post_is_missing(session):
    data_orphan_comment = [
        {
            "dataType": "comment",
            "id": "t1_comment1",
            "postId": "t3_missing",
            "username": "bob",
            "title": "comment",
            "body": "nice post",
            "url": "https://www.reddit.com/r/SaaS/comments/missing/comment1",
            "createdAt": "2026-10-01T00:00:00Z",
            "scrapedAt": "2026-10-01T00:00:00Z"
        }
    ]

    search = make_search(session, username="orphan")
    reddit_data_parse.parse_data(data_orphan_comment, session, search)

    comment = session.query(models.Comments).filter(models.Comments.reddit_id == data_orphan_comment[0]["id"]).first()
    post_count = session.query(models.Posts).count()

    assert comment is None
    assert post_count == 0


def test_parse_data_converts_dates(session):
    search = make_search(session, username="dates")
    reddit_data_parse.parse_data(data, session, search)

    db_community = session.query(models.Subreddits).filter(models.Subreddits.reddit_id == data[0]["id"]).first()
    db_post = session.query(models.Posts).filter(models.Posts.reddit_id == data[1]["id"]).first()
    db_comment = session.query(models.Comments).filter(models.Comments.reddit_id == data[2]["id"]).first()

    expected_date = datetime(2026, 10, 1, tzinfo=UTC)

    assert db_community.fetched_at == expected_date
    assert db_post.created_at == expected_date
    assert db_post.fetched_at == expected_date
    assert db_comment.created_at == expected_date
    assert db_comment.fetched_at == expected_date