import logging
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response, status
from langfuse import observe, propagate_attributes
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from .. import models, oauth2, schemas
from ..database import SessionLocal, get_db
from ..observability import langfuse
from ..services.rag import embedding
from ..services.rag.embedding import generate_missing_embeddings
from ..services.rag.rag_pipeline import rag_pipeline
from ..services.reddit.apify_collector import apify_collector
from ..services.reddit.reddit_data_parse import parse_data
from ..services.reddit.reddit_url_generator import reddit_url_generator

logger = logging.getLogger(__name__)
NO_REDDIT_URL_MESSAGE = "The agent did not return any valid Reddit search URL"
PENDING_SEARCH_INDEX = "uq_searches_one_pending_per_user"

router = APIRouter(
    prefix="/search",
    tags=["Search"]
)

SEARCH_LIMIT = 10
SEARCH_WINDOW = timedelta(hours=24)


def _enforce_search_limit(db: Session, user_id: int) -> None:
    window_start = datetime.now(UTC) - SEARCH_WINDOW
    recent_searches = db.query(models.Search).filter(
        models.Search.user_id == user_id,
        models.Search.created_at >= window_start,
    ).count()

    if recent_searches >= SEARCH_LIMIT:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="You have reached the limit of 10 searches per 24 hours.",
        )


def _is_pending_search_conflict(error: IntegrityError) -> bool:
    orig = getattr(error, "orig", None)
    diag = getattr(orig, "diag", None)
    return getattr(diag, "constraint_name", None) == PENDING_SEARCH_INDEX


def _enforce_no_pending_search(db: Session, user_id: int) -> None:
    pending_search = db.query(models.Search).filter(
        models.Search.user_id == user_id,
        models.Search.status == "pending",
    ).first()
    if pending_search is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A search is already in progress.",
        )


def _pipeline_error_message(error: Exception) -> str:
    if isinstance(error, RuntimeError) and NO_REDDIT_URL_MESSAGE in str(error):
        return "No Reddit URL could be found for this search."
    return "The search could not be completed. Please try again later."


@router.get("/", response_model=list[schemas.SearchListItem])
def get_search(db: Session=Depends(get_db), user: models.User = Depends(oauth2.get_current_user)):

    return db.query(models.Search).filter(
        models.Search.user_id == user.id,
        models.Search.deleted_at.is_(None),
    ).order_by(models.Search.created_at.desc()).all()

@router.get("/{id}", response_model=schemas.Search)
def get_one_search(id : int, db: Session=Depends(get_db), user: models.User = Depends(oauth2.get_current_user)):

    search = db.query(models.Search).options(joinedload(models.Search.subreddits), joinedload(models.Search.posts), joinedload(models.Search.comments)).filter(models.Search.user_id == user.id, models.Search.id == id, models.Search.deleted_at.is_(None)).first()
    if not search:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"search with id {id} not found")
    return search

@observe(
    name="run-search-pipeline",
    as_type="chain",
    capture_input=False,
    capture_output=False,
)
def run_search_pipeline(search_id: int) -> None:
    db = SessionLocal()
    try:
        search = db.query(models.Search).filter(models.Search.id == search_id).first()
        if search is None:
            logger.warning("Search %s no longer exists; background pipeline skipped", search_id)
            return

        langfuse.update_current_span(
            input={"query": search.query},
            metadata={"route": "POST /search", "search_id": search_id},
        )

        try:
            with propagate_attributes(
                user_id=str(search.user_id),
                tags=["rag", "search", "background"],
                metadata={"feature": "reddit-rag-search"},
            ):
                items = apify_collector(reddit_url_generator(search.query).urls)
                parse_data(items, db, search)
                generate_missing_embeddings(db)
                llm_response = rag_pipeline(search, db)

            search.response = llm_response.response
            search.sources = [
                source.model_dump()
                for source in llm_response.sources
            ]
            search.status = "done"
            search.error = None
            db.commit()
            langfuse.update_current_span(
                output={
                    "status": "done",
                    "source_count": len(llm_response.sources),
                },
                metadata={"search_id": search_id},
            )
        except Exception as error:
            db.rollback()
            logger.exception("Search pipeline failed for search_id=%s", search_id)
            try:
                failed_search = db.query(models.Search).filter(models.Search.id == search_id).first()
                if failed_search is not None:
                    failed_search.status = "failed"
                    failed_search.error = _pipeline_error_message(error)
                    db.commit()
                    langfuse.update_current_span(
                        output={"status": "failed", "error": failed_search.error},
                        metadata={"search_id": search_id},
                    )
            except Exception:
                db.rollback()
                logger.exception("Could not persist failed status for search_id=%s", search_id)
    except Exception:
        db.rollback()
        logger.exception("Unexpected background task failure for search_id=%s", search_id)
    finally:
        db.close()


@router.post("/", status_code=status.HTTP_202_ACCEPTED, response_model=schemas.SearchAccepted)
def create_search(
    search_data: schemas.SearchCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: models.User = Depends(oauth2.get_current_user),
):
    _enforce_search_limit(db, user.id)
    _enforce_no_pending_search(db, user.id)

    new_search = models.Search(
        user_id=user.id,
        query=search_data.query,
        embedding=embedding.vectorisation([f"query: {search_data.query}"])[0],
        status="pending",
    )

    try:
        db.add(new_search)
        db.commit()
        db.refresh(new_search)
    except IntegrityError as error:
        db.rollback()
        if _is_pending_search_conflict(error):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A search is already in progress.",
            )
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="database integrity error",
        )

    background_tasks.add_task(run_search_pipeline, new_search.id)
    return schemas.SearchAccepted(id=new_search.id, status=new_search.status)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_search(id: int, db: Session = Depends(get_db), user: models.User = Depends(oauth2.get_current_user)):

    search = db.query(models.Search).filter(
        models.Search.id == id,
        models.Search.user_id == user.id,
        models.Search.deleted_at.is_(None),
    ).first()

    if search is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"search with id {id} does not exist")

    if search.status == "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A search in progress cannot be deleted.",
        )

    search.deleted_at = datetime.now(UTC)
    db.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)