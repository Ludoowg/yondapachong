import re

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app import models, schemas
from app.observability import langfuse
from app.services.rag.generation_utils import client, response_usage_details

from langfuse import observe, propagate_attributes

JUDGE_MODEL = "gpt-6-astra"

JUDGE_PROMPT = """
You are evaluating a RAG system.

Evaluate the generated answer only against the provided context.

Do not use outside knowledge.

Score each criterion from 0.0 to 1.0.

Answer relevance:
Does the answer directly address the user's question?

Faithfulness:
Are the factual claims in the answer supported by the provided context?

Hallucination score:
1.0 means no unsupported claims.
0.0 means major unsupported claims are present.

Do not reward information merely because it is factually plausible.
If it is not supported by the context, treat it as unsupported.

For every factual claim, ask: "Is this claim supported by the context?"
Do not ask whether the claim is true in the real world.
"""


class LLMJudgeResult(BaseModel):
    answer_relevance: float = Field(ge=0.0, le=1.0)
    faithfulness: float = Field(ge=0.0, le=1.0)
    hallucination_score: float = Field(ge=0.0, le=1.0)
    explanation: str


def citation_validity(raw_source_ids: list[int], source_map: dict[int, dict]) -> float:
    if not raw_source_ids:
        return 1.0

    valid_count = sum(source_id in source_map for source_id in raw_source_ids)
    return valid_count / len(raw_source_ids)


def citation_usage(result: schemas.SearchResult) -> float:
    if not result.sources:
        return 1.0

    used_count = sum(
        re.search(rf"\[SOURCE\s+{source.source_id}\]", result.response) is not None
        for source in result.sources
    )
    return used_count / len(result.sources)


def backend_source_integrity(db: Session, result: schemas.SearchResult) -> float:
    for source in result.sources:
        rag = db.query(models.RagChunk).filter(models.RagChunk.id == source.rag_id).first()
        if rag is None:
            return 0.0

        if rag.post_id != source.post_id or rag.comment_id != source.comment_id:
            return 0.0

        if rag.post_id is not None:
            post = db.query(models.Posts).filter(models.Posts.id == rag.post_id).first()
            if post is None or post.url != source.url:
                return 0.0
        elif rag.comment_id is not None:
            comment = db.query(models.Comments).filter(models.Comments.id == rag.comment_id).first()
            if comment is None or comment.url != source.url:
                return 0.0
        else:
            return 0.0

    return 1.0


def judge_response(
    query: str,
    context: str,
    result: schemas.SearchResult,
) -> LLMJudgeResult:
    with propagate_attributes(
        environment="evaluation",
        tags=["rag-evaluation", "llm-judge"],
    ):
        return _judge_response(query, context, result)


@observe(
    name="evaluate-rag-response",
    as_type="evaluator",
    capture_input=False,
    capture_output=False,
)
def _judge_response(query: str, context: str, result: schemas.SearchResult) -> LLMJudgeResult:
    citations = [source.model_dump() for source in result.sources]

    langfuse.update_current_span(
        input={
            "query": query,
            "response": result.response,
            "citations": citations,
        },
        metadata={"context_character_count": len(context)},
    )

    messages = [
        {"role": "system", "content": JUDGE_PROMPT},
        {
            "role": "user",
            "content": f"""
                USER QUESTION:
                {query}

                CONTEXT PROVIDED TO THE GENERATOR:
                {context}

                GENERATED ANSWER:
                {result.response}

                CITATIONS USED:
                {citations}
                """,
        },
    ]

    with langfuse.start_as_current_observation(
        as_type="generation",
        name="judge-rag-response",
        model=JUDGE_MODEL,
        input=messages,
        model_parameters={"response_format": "LLMJudgeResult"},
    ) as generation:
        response = client.responses.parse(
            model=JUDGE_MODEL,
            input=messages,
            text_format=LLMJudgeResult,
        )

        judge_result = response.output_parsed
        if judge_result is None:
            raise RuntimeError("The LLM judge did not return a valid result")

        generation.update(
            output=judge_result.model_dump(),
            usage_details=response_usage_details(response),
        )

    langfuse.update_current_span(output=judge_result.model_dump())

    return judge_result
