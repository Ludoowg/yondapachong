from sqlalchemy.orm import Session

from ... import models, schemas
from .generation_utils import generate_response
from .retrieval import retrieve


def rag_pipeline(search: models.Search, db: Session) -> schemas.SearchResult:

    retrieval_results = retrieve(db=db, search=search, query=search.query)
    generated = generate_response(db=db, query=search.query,reranking_result=retrieval_results["reranking_result"])

    return generated.result

