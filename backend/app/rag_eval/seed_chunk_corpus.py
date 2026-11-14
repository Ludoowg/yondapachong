from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app import models


def seed_chunk_corpus(db: Session, corpus: list[dict]):
    now = datetime.now(timezone.utc)
    rag_id_to_eval_id = {}

    user = models.User(
        username="eval_user",
        email="eval@example.com",
        password_hash="eval",
    )
    db.add(user)
    db.flush()

    search = models.Search(user_id=user.id, query="evaluation corpus")
    db.add(search)
    db.flush()

    subreddit = models.Subreddits(
        reddit_id="eval_subreddit",
        name="eval",
        title="Evaluation",
        fetched_at=now,
    )
    db.add(subreddit)
    db.flush()

    for item in corpus:
        text = item["text"]
        eval_id = item["eval_id"]

        if item["source_type"] == "post":
            post = models.Posts(
                reddit_id=eval_id,
                subreddit_id=subreddit.id,
                title=item["title"],
                content=text,
                url=item["url"],
                created_at=now,
                fetched_at=now,
            )
            db.add(post)
            db.flush()
            db.add(models.SearchPost(search_id=search.id, post_id=post.id))

            chunk = models.RagChunk(
                source_type="post",
                post_id=post.id,
                comment_id=None,
                chunk_index=0,
                text=text,
                start_char=0,
                end_char=len(text),
            )

        elif item["source_type"] == "comment":
            parent = models.Posts(
                reddit_id=f"{eval_id}_parent",
                subreddit_id=subreddit.id,
                title=item["title"],
                url=f"https://www.reddit.com/r/eval/comments/{eval_id}_parent",
                created_at=now,
                fetched_at=now,
            )
            db.add(parent)
            db.flush()

            comment = models.Comments(
                reddit_id=eval_id,
                post_id=parent.id,
                title=item["title"],
                content=text,
                url=item["url"],
                created_at=now,
                fetched_at=now,
            )
            db.add(comment)
            db.flush()
            db.add(models.SearchComment(search_id=search.id, comment_id=comment.id))

            chunk = models.RagChunk(
                source_type="comment",
                post_id=None,
                comment_id=comment.id,
                chunk_index=0,
                text=text,
                start_char=0,
                end_char=len(text),
            )

        else:
            raise ValueError(f"unknown source_type: {item['source_type']}")

        db.add(chunk)
        db.flush()
        rag_id_to_eval_id[chunk.id] = eval_id

    db.commit()
    return search, rag_id_to_eval_id
