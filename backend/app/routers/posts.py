from fastapi import Depends, Response, status, HTTPException, APIRouter
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas, oauth2
from ..database import get_db


router = APIRouter(
    prefix="/posts",
    tags=["Posts"]
)


@router.get("/", response_model=list[schemas.PostOut])
def get_posts(db: Session = Depends(get_db), user: models.User = Depends(oauth2.get_current_user)):

    posts = db.query(models.Posts).all()

    return posts


@router.get("/{id}", response_model=schemas.PostOut)
def get_post(id: int, db: Session = Depends(get_db)):

    post = db.query(models.Posts).filter(
        models.Posts.id == id
    ).first()

    if not post:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"post with id: {id} not found"
        )

    return post


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=schemas.PostOut)
def create_post(post: schemas.Post, db: Session = Depends(get_db), user: models.User = Depends(oauth2.get_current_user)):

    existing_subreddit = db.query(models.Subreddits).filter(models.Subreddits.id == post.subreddit_id).first()

    if existing_subreddit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
        detail=f"the subreddit of the post doesn't exist")
    
    existing_post = db.query(models.Posts).filter(models.Posts.reddit_id == post.reddit_id).first()

    if existing_post is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"post with reddit_id {post.reddit_id} already exists"
        )

    new_post = models.Posts(**post.model_dump())

    try:
        db.add(new_post)
        db.commit()
        db.refresh(new_post)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="database integrity error"
        )

    return new_post


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(id: int, db: Session = Depends(get_db), user: models.User = Depends(oauth2.get_current_user)):

    post = db.query(models.Posts).filter(
        models.Posts.id == id
    )

    if post.first() is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"post with id: {id} does not exist"
        )

    comments = db.query(models.Comments).filter(models.Comments.post_id == id).first()

    if comments is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="cannot delete post because it still has comments"
        )

    try:
        post.delete(synchronize_session=False)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="database integrity error"
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)

