from dataclasses import dataclass

from sqlalchemy.orm import Session

from ... import models, schemas
from ...observability import langfuse

from langfuse import observe
from openai import OpenAI

client = OpenAI()
GENERATION_MODEL = "gpt-6-astra"


@dataclass
class GeneratedResponse:
    result: schemas.SearchResult
    raw_source_ids: list[int]
    context: str
    source_map: dict[int, dict]


def response_usage_details(response) -> dict[str, int]:
    usage = getattr(response, "usage", None)
    if usage is None:
        return {}

    return {
        "input": usage.input_tokens,
        "output": usage.output_tokens,
        "total": usage.total_tokens,
    }


def build_context_and_source_map(db: Session, reranking_result: list) -> tuple[str, dict[int, dict]]:
    context_parts = []
    source_map = {}

    for index, ((rag, rrf_score), rerank_score) in enumerate(reranking_result, start=1):
        url = None

        if rag.post_id is not None:
            post = db.query(models.Posts).filter(models.Posts.id == rag.post_id).first()
            if post is not None:
                url = post.url
        elif rag.comment_id is not None:
            comment = db.query(models.Comments).filter(models.Comments.id == rag.comment_id).first()
            if comment is not None:
                url = comment.url

        source_map[index] = {
            "source_id": index,
            "rag_id": rag.id,
            "post_id": rag.post_id,
            "comment_id": rag.comment_id,
            "url": url,
        }

        context_parts.append(
            f"""
            [SOURCE {index}]
            TEXT:
            {rag.text}

            URL:
            {url}
            """
        )

    return "\n\n".join(context_parts), source_map


@observe(
    name="generate-rag-response",
    as_type="chain",
    capture_input=False,
    capture_output=False,
)
def generate_response(db: Session, query: str, reranking_result: list) -> GeneratedResponse:
    context, source_map = build_context_and_source_map(db, reranking_result)

    langfuse.update_current_span(
        input={"query": query},
        metadata={
            "context_character_count": len(context),
            "reranked_chunk_count": len(reranking_result),
        },
    )

    messages = [
        {
            "role": "system",
            "content": """

                You are a Reddit research assistant,

                Answer the user's question using only the provided Reddit context.

                If the context does not contain enough information, say so.

                Cite the sources you use in the answer as [SOURCE 1], [SOURCE 2], etc.

                In the `sources` field, return only the sources actually used in the answer.

                Return in `source_ids` only the numeric IDs of the sources actually used in the answer.

                For example:
                [1, 3]

                Only return source IDs that were provided in the context.

                """,
        },
        {
            "role": "user",
            "content": f"""
                QUESTION:
                {query}

                CONTEXT:
                {context}
                """,
        },
    ]

    with langfuse.start_as_current_observation(
        as_type="generation",
        name="generate-final-answer",
        model=GENERATION_MODEL,
        input=messages,
        model_parameters={"response_format": "LLMSearchResult"},
    ) as generation:
        response = client.responses.parse(
            model=GENERATION_MODEL,
            input=messages,
            text_format=schemas.LLMSearchResult,
        )

        llm_response = response.output_parsed

        if llm_response is None:
            raise RuntimeError("The LLM did not return a valid search result")

        generation.update(
            output=llm_response.model_dump(),
            usage_details=response_usage_details(response),
        )

    used_sources = [
        source_map[source_id]
        for source_id in llm_response.source_ids
        if source_id in source_map
    ]

    result = schemas.SearchResult(
        query=llm_response.query,
        response=llm_response.response,
        sources=used_sources,
    )

    langfuse.update_current_span(
        output={
            "response": result.response,
            "source_ids": [source.source_id for source in result.sources],
        },
        metadata={
            "declared_source_count": len(llm_response.source_ids),
            "valid_source_count": len(used_sources),
        },
    )

    return GeneratedResponse(
        result=result,
        raw_source_ids=llm_response.source_ids,
        context=context,
        source_map=source_map,
    )
