from datetime import datetime, timezone
from sqlalchemy.orm import Session
from ..rag import chunkation
from ... import models



def parse_date(date_string: str):
    return datetime.fromisoformat(
        date_string.replace("Z", "+00:00")
    )


def parse_data(data: list[dict], db: Session, search: models.Search):

    def link_subreddit(subreddit):
        existing_link = db.query(models.SearchSubreddit).filter(models.SearchSubreddit.search_id == search.id, models.SearchSubreddit.subreddit_id == subreddit.id).first()
        if existing_link is None:
            db.add(models.SearchSubreddit(search_id=search.id, subreddit_id=subreddit.id))

    def link_post(post):
        existing_link = db.query(models.SearchPost).filter(models.SearchPost.search_id == search.id, models.SearchPost.post_id == post.id).first()
        if existing_link is None:
            db.add(models.SearchPost(search_id=search.id, post_id=post.id))

    def link_comment(comment):
        existing_link = db.query(models.SearchComment).filter(models.SearchComment.search_id == search.id, models.SearchComment.comment_id == comment.id).first()
        if existing_link is None:
            db.add(models.SearchComment(search_id=search.id, comment_id=comment.id))

    def create_minimal_subreddit(subreddit_name: str):
        subreddit_data = {
            "reddit_id": f"{subreddit_name}_id",
            "name": subreddit_name,
            "title": None,
            "description": None,
            "weekly_active_users": None,
            "weekly_contributions": None,
            "fetched_at": datetime.now(timezone.utc)
        }

        new_subreddit = models.Subreddits(**subreddit_data)

        db.add(new_subreddit)
        db.flush()
        link_subreddit(new_subreddit)
        return new_subreddit


    # 1. SUBREDDITS
    seen_subreddit_ids = set()

    for item in data:

        if item["dataType"] != "community":
            continue

        if item["id"] in seen_subreddit_ids:
            continue

        existing_subreddit = db.query(models.Subreddits).filter(models.Subreddits.reddit_id == item["id"]).first()

        if existing_subreddit:
            link_subreddit(existing_subreddit)
            seen_subreddit_ids.add(item["id"])
            continue

        minimal_existing_subreddit = db.query(models.Subreddits).filter(models.Subreddits.name == item["displayName"]).first()

        if minimal_existing_subreddit:
            minimal_existing_subreddit.reddit_id = item["id"]
            minimal_existing_subreddit.title = item.get("title")
            minimal_existing_subreddit.description = item.get("description")
            minimal_existing_subreddit.weekly_active_users = item.get("weeklyActiveUsers")
            minimal_existing_subreddit.weekly_contributions = item.get("weeklyContributions")
            minimal_existing_subreddit.fetched_at = parse_date(item["scrapedAt"])

            db.flush()
            link_subreddit(minimal_existing_subreddit)
            seen_subreddit_ids.add(item["id"])
            continue

        subreddit_data = {
            "reddit_id": item["id"],
            "name": item["displayName"],
            "title": item.get("title"),
            "description": item.get("description"),
            "weekly_active_users": item.get("weeklyActiveUsers"),
            "weekly_contributions": item.get("weeklyContributions"),
            "fetched_at": parse_date(item["scrapedAt"])
        }

        new_subreddit = models.Subreddits(**subreddit_data)

        db.add(new_subreddit)
        db.flush()
        link_subreddit(new_subreddit)
        seen_subreddit_ids.add(item["id"])

    db.flush()


    # 2. POSTS
    seen_post_ids = set()

    for item in data:

        if item["dataType"] != "post":
            continue

        if item["id"] in seen_post_ids:
            continue

        existing_post = db.query(models.Posts).filter(models.Posts.reddit_id == item["id"]).first()

        if existing_post:
            link_post(existing_post)
            seen_post_ids.add(item["id"])
            continue

        subreddit = db.query(models.Subreddits).filter(models.Subreddits.name == item["parsedCommunityName"]).first()

        if subreddit is None:
            subreddit = create_minimal_subreddit(item["parsedCommunityName"])
        else:
            link_subreddit(subreddit)

        post_data = {
            "reddit_id": item["id"],
            "subreddit_id": subreddit.id,
            "author": item.get("username"),
            "title": item["title"],
            "content": item.get("body"),
            "url": item["url"],
            "created_at": parse_date(item["createdAt"]),
            "fetched_at": parse_date(item["scrapedAt"])
        }

        if not post_data["content"]:
            continue

        new_post = models.Posts(**post_data)

        db.add(new_post)
        db.flush()
        link_post(new_post)

        seen_post_ids.add(item["id"])


        chunks = chunkation.post_chunk(post_data["title"], post_data["content"])

        for chunk in chunks:
            rag_chunk = models.RagChunk(
                source_type="post",
                post_id=new_post.id,
                chunk_index=chunk["chunk_id"],
                text=chunk["text"],
                start_char=chunk["start_char"],
                end_char=chunk["end_char"]
            )

            db.add(rag_chunk)

    db.flush()


    # 3. COMMENTS
    seen_comment_ids = set()

    for item in data:

        if item["dataType"] != "comment":
            continue

        if item["id"] in seen_comment_ids:
            continue

        existing_comment = db.query(models.Comments).filter(models.Comments.reddit_id == item["id"]).first()

        if existing_comment:
            link_comment(existing_comment)
            seen_comment_ids.add(item["id"])
            continue

        post = db.query(models.Posts).filter(models.Posts.reddit_id == item["postId"]).first()

        if post is None:
            continue

        link_post(post)

        comment_data = {
            "reddit_id": item["id"],
            "post_id": post.id,
            "author": item.get("username"),
            "title": item.get("title") or post.title,
            "content": item.get("body"),
            "url": item["url"],
            "created_at": parse_date(item["createdAt"]),
            "fetched_at": parse_date(item["scrapedAt"])
        }

        if not comment_data["content"]:
            continue

        new_comment = models.Comments(**comment_data)

        db.add(new_comment)
        db.flush()
        link_comment(new_comment)

        seen_comment_ids.add(item["id"])

        

        chunks = chunkation.comment_chunk(comment_data["content"])

        for chunk in chunks:
            rag_chunk = models.RagChunk(
                source_type="comment",
                comment_id=new_comment.id,
                chunk_index=chunk["chunk_id"],
                text=chunk["text"],
                start_char=chunk["start_char"],
                end_char=chunk["end_char"]
            )

            db.add(rag_chunk)

    db.commit()

# if __name__ == "__main__":
#     from tests.conftest import TestingSessionLocal, engine
#     from ...database import Base
#     from .apify_collector import apify_collector

#     Base.metadata.drop_all(bind=engine)
#     Base.metadata.create_all(bind=engine)
#     db = TestingSessionLocal()
#     try:
#         data = apify_collector(["https://www.reddit.com/r/python/"])
#         parse_data(data, db)
#     finally:
#         db.close()

