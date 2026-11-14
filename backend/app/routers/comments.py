from fastapi import Depends, Response, status, HTTPException, APIRouter
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db


router = APIRouter(
    prefix="/comments",
    tags=["Comments"]
)


@router.get("/", response_model=list[schemas.CommentOut])
def get_comments(db: Session = Depends(get_db)):

    comments = db.query(models.Comments).all()

    return comments


@router.get("/{id}", response_model=schemas.CommentOut)
def get_comment(id: int, db: Session = Depends(get_db)):

    comment = db.query(models.Comments).filter(
        models.Comments.id == id
    ).first()

    if not comment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"comment with id: {id} not found"
        )

    return comment


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=schemas.CommentOut)
def create_comment(comment: schemas.Comment, db: Session = Depends(get_db)):

    post = db.query(models.Posts).filter(models.Posts.id == comment.post_id).first()

    if post is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"post with id: {comment.post_id} does not exist"
        )
    
    existing_comment = db.query(models.Comments).filter(models.Comments.reddit_id == comment.reddit_id).first()

    if existing_comment is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"comment with reddit_id {comment.reddit_id} already exists"
        )

    new_comment = models.Comments(**comment.model_dump())

    try:
        db.add(new_comment)
        db.commit()
        db.refresh(new_comment)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="database integrity error"
        )

    return new_comment


@router.delete(
    "/{id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def delete_comment(
    id: int,
    db: Session = Depends(get_db)
):

    comment = db.query(models.Comments).filter(
        models.Comments.id == id
    )

    if comment.first() is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"comment with id: {id} does not exist"
        )

    comment.delete(synchronize_session=False)

    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)