from sqlalchemy.exc import IntegrityError
from fastapi import APIRouter, Depends, HTTPException, status, Response
from .. import schemas, models, oauth2
from ..services.reddit.apify_collector import apify_collector
from ..services.rag.embedding import generate_missing_embeddings
from ..services.rag.rag_pipeline import rag_pipeline
from ..services.reddit.reddit_data_parse import parse_data
from ..services.reddit.reddit_url_generator import reddit_url_generator
from ..database import get_db
from ..observability import langfuse
from sqlalchemy.orm import Session, joinedload
from ..services.rag import embedding

from langfuse import observe, propagate_attributes

router = APIRouter(
    prefix="/search",
    tags=["Search"]
)


def _delete_search_records(db: Session, search_id: int) -> None:
    db.query(models.SearchComment).filter(models.SearchComment.search_id == search_id).delete(synchronize_session=False)
    db.query(models.SearchPost).filter(models.SearchPost.search_id == search_id).delete(synchronize_session=False)
    db.query(models.SearchSubreddit).filter(models.SearchSubreddit.search_id == search_id).delete(synchronize_session=False)
    db.query(models.Search).filter(models.Search.id == search_id).delete(synchronize_session=False)

@router.get("/", response_model=list[schemas.Search])
def get_search(db: Session=Depends(get_db), user: models.User = Depends(oauth2.get_current_user)):

    search = db.query(models.Search).options(joinedload(models.Search.subreddits), joinedload(models.Search.posts), joinedload(models.Search.comments)).filter(models.Search.user_id == user.id).all()
    return search

@router.get("/{id}", response_model=schemas.Search)
def get_one_search(id : int, db: Session=Depends(get_db), user: models.User = Depends(oauth2.get_current_user)):

    search = db.query(models.Search).options(joinedload(models.Search.subreddits), joinedload(models.Search.posts), joinedload(models.Search.comments)).filter(models.Search.user_id == user.id, models.Search.id == id).first()
    if not search:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"search with id {id} not found")
    return search

@observe(
    name="run-search-pipeline",
    as_type="chain",
    capture_input=False,
    capture_output=False,
)
def run_search_pipeline(
    search_data: schemas.SearchCreate,
    db: Session,
    user: models.User,
) -> schemas.SearchResult:

    langfuse.update_current_span(
        input={"query": search_data.query},
        metadata={"route": "POST /search"},
    )

    query_into_search = {
        "user_id": user.id,
        "query": search_data.query,
        "embedding": embedding.vectorisation([f"query: {search_data.query}"])[0]
    }

    new_search = models.Search(**query_into_search)

    try:
        db.add(new_search)
        db.commit()
        db.refresh(new_search)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
        detail="database integrity error")

    search_id = new_search.id

    try:
        items = apify_collector(reddit_url_generator(search_data.query).urls)
        parse_data(items, db, new_search)
        generate_missing_embeddings(db)
        llm_response = rag_pipeline(new_search, db)

        new_search.response = llm_response.response
        new_search.sources = [
            source.model_dump()
            for source in llm_response.sources
        ]

        db.commit()
    except Exception:
        db.rollback()
        try:
            _delete_search_records(db, search_id)
            db.commit()
        except Exception:
            db.rollback()
        raise

    db.refresh(new_search)

    langfuse.update_current_span(
        output={
            "response": llm_response.response,
            "source_count": len(llm_response.sources),
        },
        metadata={"search_id": new_search.id},
    )

    return llm_response


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=schemas.SearchResult)
def create_search(search_data: schemas.SearchCreate, db: Session=Depends(get_db), user: models.User = Depends(oauth2.get_current_user)):
    with propagate_attributes(
        user_id=str(user.id),
        tags=["rag", "search"],
        metadata={"feature": "reddit-rag-search"},
    ):
        return run_search_pipeline(search_data, db, user)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_search(id: int, db: Session = Depends(get_db), user: models.User = Depends(oauth2.get_current_user)):

    search = db.query(models.Search).filter(models.Search.id == id, models.Search.user_id == user.id).first()

    if search is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"search with id {id} does not exist")

    try:
        _delete_search_records(db, id)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="database integrity error")

    return Response(status_code=status.HTTP_204_NO_CONTENT)