import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models
from .database import SessionLocal
from .observability import langfuse
from .routers import user, auth, search

logger = logging.getLogger(__name__)
INTERRUPTED_SEARCH_MESSAGE = "This search was interrupted. Please try again."


def get_cors_origins() -> list[str]:
    configured_origins = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "").split(",")
        if origin.strip()
    ]
    return configured_origins 


def fail_interrupted_searches() -> None:
    db = SessionLocal()
    try:
        interrupted = db.query(models.Search).filter(models.Search.status == "pending").update(
            {"status": "failed", "error": INTERRUPTED_SEARCH_MESSAGE},
            synchronize_session=False,
        )
        db.commit()
        if interrupted:
            logger.warning("Marked %s interrupted searches as failed", interrupted)
    except Exception:
        db.rollback()
        logger.exception("Could not mark interrupted searches as failed")
        raise
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    fail_interrupted_searches()
    yield
    langfuse.flush()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(user.router)
app.include_router(auth.router)
app.include_router(search.router)


@app.get("/")
def root():
    return {"message": 'Hello world'}





    
