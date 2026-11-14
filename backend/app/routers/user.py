from fastapi import Depends, Response, status, HTTPException, APIRouter
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .. import models, schemas, oauth2, utils
from ..database import get_db

router = APIRouter(
    prefix="/users",
    tags=["User"]
)

@router.get("/me", response_model=schemas.UserOut)
def get_current_user(user: models.User = Depends(oauth2.get_current_user)):
    return user


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=schemas.UserOut)
def create_user(user: schemas.UserCreate, db: Session = Depends(get_db)):

    existing_username = db.query(models.User).filter(models.User.username == user.username).first()
    existing_email = db.query(models.User).filter(models.User.email == user.email).first()

    if existing_username is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
        detail=f"username {user.username} already exists")
    
    if existing_email is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
        detail=f"account with this email already exists")

    new_user = models.User(
        username=user.username,
        email=user.email,
        password_hash=utils.hash(user.password),
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="database integrity error"
        )

    return new_user


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_current_user(db: Session = Depends(get_db), current_user: models.User = Depends(oauth2.get_current_user)):
    try:
        searches = db.query(models.Search).filter(models.Search.user_id == current_user.id).all()
        for search in searches:
            db.query(models.SearchComment).filter(models.SearchComment.search_id == search.id).delete(synchronize_session=False)
            db.query(models.SearchPost).filter(models.SearchPost.search_id == search.id).delete(synchronize_session=False)
            db.query(models.SearchSubreddit).filter(models.SearchSubreddit.search_id == search.id).delete(synchronize_session=False)
            db.delete(search)
        db.delete(current_user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="database integrity error"
        )

    return Response(status_code=status.HTTP_204_NO_CONTENT)