from langfuse import propagate_attributes

from app.database import Base
from app.database_test import TestingSessionLocal, engine
from app.observability import langfuse
from app.services.rag.embedding import generate_missing_embeddings
from app.services.rag.generation_utils import generate_response

from .llm_response_utils import (
    backend_source_integrity,
    citation_usage,
    citation_validity,
    judge_response,
)
from .retrieval_utils import get_retrieval_results, load_corpus, load_evaluation_dataset
from .seed_chunk_corpus import seed_chunk_corpus

MAX_EVAL_QUERIES = 5


def mean(scores: list[float]) -> float:
    return sum(scores) / len(scores) if scores else 0.0


def _eval_llm_response():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    try:
        corpus = load_corpus()
        evaluation_dataset = load_evaluation_dataset()
        search, rag_id_to_eval_id = seed_chunk_corpus(db, corpus)

        generate_missing_embeddings(db)

        answer_relevance_scores = []
        faithfulness_scores = []
        hallucination_scores = []
        citation_validity_scores = []
        citation_usage_scores = []
        backend_integrity_scores = []

        for evaluation in evaluation_dataset[:MAX_EVAL_QUERIES]:
            query = evaluation["query"]

            retrieval_results = get_retrieval_results(db, search, query, rag_id_to_eval_id)

            generated = generate_response(db, query, retrieval_results["reranking_result"])

            validity_score = citation_validity(generated.raw_source_ids, generated.source_map)
            usage_score = citation_usage(generated.result)
            integrity_score = backend_source_integrity(db, generated.result)

            judge_result = judge_response(query, generated.context, generated.result)

            citation_validity_scores.append(validity_score)
            citation_usage_scores.append(usage_score)
            backend_integrity_scores.append(integrity_score)
            answer_relevance_scores.append(judge_result.answer_relevance)
            faithfulness_scores.append(judge_result.faithfulness)
            hallucination_scores.append(judge_result.hallucination_score)

            print("\nQUERY:")
            print(query)

            print("\nGENERATED RESPONSE:")
            print(generated.result.response)

            print("\nSOURCES:")
            for source in generated.result.sources:
                eval_id = rag_id_to_eval_id.get(source.rag_id, "unknown")
                print(f"{source.source_id} → {eval_id}")

            print("\nDETERMINISTIC CHECKS:")
            print("Citation validity:", validity_score)
            print("Citation usage:", usage_score)
            print("Backend source integrity:", integrity_score)

            print("\nLLM JUDGE:")
            print("Answer relevance:", judge_result.answer_relevance)
            print("Faithfulness:", judge_result.faithfulness)
            print("Hallucination score:", judge_result.hallucination_score)

            print("\nJudge explanation:")
            print(judge_result.explanation)

        print("\n===== GENERATION EVALUATION =====")

        print("\nMean Answer Relevance:")
        print(mean(answer_relevance_scores))

        print("\nMean Faithfulness:")
        print(mean(faithfulness_scores))

        print("\nMean Hallucination Score:")
        print(mean(hallucination_scores))

        print("\nMean Citation Validity:")
        print(mean(citation_validity_scores))

        print("\nMean Citation Usage:")
        print(mean(citation_usage_scores))

        print("\nMean Backend Source Integrity:")
        print(mean(backend_integrity_scores))

    finally:
        db.close()
        langfuse.flush()


def eval_llm_response():
    with propagate_attributes(
        environment="evaluation",
        tags=["rag-evaluation"],
    ):
        return _eval_llm_response()


if __name__ == "__main__":
    eval_llm_response()
