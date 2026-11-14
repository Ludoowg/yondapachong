from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db

router = APIRouter(
    prefix="/subreddits",
    tags=["Subreddits"]
)


@router.get("/", response_model=list[schemas.SubredditOut])
def get_subreddits(db: Session = Depends(get_db)):

    subreddits = db.query(models.Subreddits).all()

    return subreddits


@router.get("/{id}", response_model=schemas.SubredditOut)
def get_subreddit(id: int, db: Session = Depends(get_db)):

    subreddit = db.query(models.Subreddits).filter(
        models.Subreddits.id == id
    ).first()

    if not subreddit:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"subreddit with id: {id} not found"
        )

    return subreddit


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=schemas.SubredditOut)
def create_subreddit(subreddit: schemas.Subreddit, db: Session = Depends(get_db)):

    
    existing_subreddit = db.query(models.Subreddits).filter(models.Subreddits.reddit_id == subreddit.reddit_id).first()

    if existing_subreddit is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
        detail=f"subreddit with reddit_id {subreddit.reddit_id} already exists")

    new_subreddit = models.Subreddits(**subreddit.model_dump())

    try:
        db.add(new_subreddit)
        db.commit()
        db.refresh(new_subreddit)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="database integrity error"
        )

    return new_subreddit


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subreddit(id: int, db: Session = Depends(get_db)):

    subreddit = db.query(models.Subreddits).filter(models.Subreddits.id == id)

    if subreddit.first() is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"subreddit with id: {id} does not exist"
        )
    
    post = db.query(models.Posts).filter(models.Posts.subreddit_id == id).first()

    if post is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="cannot delete subreddit because it still has posts"
        )

    try:
        subreddit.delete(synchronize_session=False)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="database integrity error"
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)