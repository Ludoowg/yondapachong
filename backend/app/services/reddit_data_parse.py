import datetime
from fastapi import Depends, FastAPI, Response, status, HTTPException
from sqlalchemy.orm import Session
from .. import models, schemas
from ..database import get_db

def parse_date(date_string: str):
    return datetime.fromisoformat(
        date_string.replace("Z", "+00:00")
    )

def parse_data(data: list[dict], db: Session = Depends(get_db)):

    # 1. SUBREDDITS
    for item in data:

        if item["dataType"] != "community":
            continue

        existing_subreddit = (
            db.query(models.Subreddits)
            .filter(models.Subreddits.reddit_id == item["id"])
            .first()
        )

        if existing_subreddit:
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


    # 2. POSTS
    for item in data:

        if item["dataType"] != "post":
            continue

        existing_post = (
            db.query(models.Posts)
            .filter(models.Posts.reddit_id == item["id"])
            .first()
        )

        if existing_post:
            continue

        subreddit = (
            db.query(models.Subreddits)
            .filter(
                models.Subreddits.name
                == item["parsedCommunityName"]
            )
            .first()
        )

        if subreddit is None:
            continue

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

        new_post = models.Posts(**post_data)

        db.add(new_post)

    db.flush()


    # 3. COMMENTS
    for item in data:

        if item["dataType"] != "comment":
            continue

        existing_comment = (
            db.query(models.Comments)
            .filter(models.Comments.reddit_id == item["id"])
            .first()
        )

        if existing_comment:
            continue

        post = (
            db.query(models.Posts)
            .filter(
                models.Posts.reddit_id
                == item["postId"]
            )
            .first()
        )

        if post is None:
            continue

        comment_data = {
            "reddit_id": item["id"],
            "post_id": post.id,
            "author": item.get("username"),
            "title": item["title"],
            "content": item.get("body"),
            "created_at": parse_date(item["createdAt"]),
            "fetched_at": parse_date(item["scrapedAt"])
        }

        new_comment = models.Comments(**comment_data)

        db.add(new_comment)

    db.commit()