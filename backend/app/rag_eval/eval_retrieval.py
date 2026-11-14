from langfuse import propagate_attributes

from app.database import Base
from app.database_test import TestingSessionLocal, engine
from app.observability import langfuse
from app.services.rag.embedding import generate_missing_embeddings

from . import metrics
from .retrieval_utils import get_retrieval_results, load_corpus, load_evaluation_dataset
from .seed_chunk_corpus import seed_chunk_corpus


def _eval_retrieval():

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()

    try:

        evaluation_dataset = load_evaluation_dataset()
        corpus = load_corpus()

        search, rag_id_to_eval_id = seed_chunk_corpus(db, corpus)

        generate_missing_embeddings(db)

        bm25_recalls = []
        bm25_rrs = []

        semantic_recalls = []
        semantic_rrs = []

        hybrid_recalls = []
        hybrid_rrs = []

        reranking_recalls = []
        reranking_rrs = []

        for evaluation in evaluation_dataset:

            query = evaluation["query"]
            relevant_ids = evaluation["relevant_ids"]

            results = get_retrieval_results(db, search, query, rag_id_to_eval_id)

            bm25_ids = results["bm25_ids"]
            semantic_ids = results["semantic_ids"]
            hybrid_ids = results["hybrid_ids"]
            reranking_ids = results["reranking_ids"]

            bm25_recall = metrics.recall_at_k(bm25_ids, relevant_ids, 5)
            semantic_recall = metrics.recall_at_k(semantic_ids, relevant_ids, 5)
            hybrid_recall = metrics.recall_at_k(hybrid_ids, relevant_ids, 5)
            reranking_recall = metrics.recall_at_k(reranking_ids, relevant_ids, 5)

            bm25_rr = metrics.reciprocal_rank(bm25_ids, relevant_ids)
            semantic_rr = metrics.reciprocal_rank(semantic_ids, relevant_ids)
            hybrid_rr = metrics.reciprocal_rank(hybrid_ids, relevant_ids)
            reranking_rr = metrics.reciprocal_rank(reranking_ids, relevant_ids)

            bm25_recalls.append(bm25_recall)
            semantic_recalls.append(semantic_recall)
            hybrid_recalls.append(hybrid_recall)
            reranking_recalls.append(reranking_recall)

            bm25_rrs.append(bm25_rr)
            semantic_rrs.append(semantic_rr)
            hybrid_rrs.append(hybrid_rr)
            reranking_rrs.append(reranking_rr)

            print("\nQUERY:", query)
            print("Relevant:", relevant_ids)

            print("\nBM25")
            print("IDs:", bm25_ids)
            print("Recall@5:", bm25_recall)
            print("RR:", bm25_rr)

            print("\nSemantic")
            print("IDs:", semantic_ids)
            print("Recall@5:", semantic_recall)
            print("RR:", semantic_rr)

            print("\nHybrid RRF")
            print("IDs:", hybrid_ids)
            print("Recall@5:", hybrid_recall)
            print("RR:", hybrid_rr)

            print("\nReranked")
            print("IDs:", reranking_ids)
            print("Recall@5:", reranking_recall)
            print("RR:", reranking_rr)

        bm25_mean_recall = (sum(bm25_recalls) / len(bm25_recalls))
        semantic_mean_recall = (sum(semantic_recalls) / len(semantic_recalls))
        hybrid_mean_recall = (sum(hybrid_recalls) / len(hybrid_recalls))
        reranking_mean_recall = (sum(reranking_recalls) / len(reranking_recalls))

        bm25_mrr = (sum(bm25_rrs) / len(bm25_rrs))
        semantic_mrr = (sum(semantic_rrs) / len(semantic_rrs))
        hybrid_mrr = (sum(hybrid_rrs) / len(hybrid_rrs))
        reranking_mrr = (sum(reranking_rrs) / len(reranking_rrs))

        print("\n===== GLOBAL RESULTS =====")

        print("\nBM25")
        print("Mean Recall@5:", bm25_mean_recall)
        print("MRR:", bm25_mrr)

        print("\nSemantic Search")
        print("Mean Recall@5:", semantic_mean_recall)
        print("MRR:", semantic_mrr)

        print("\nHybrid RRF")
        print("Mean Recall@5:", hybrid_mean_recall)
        print("MRR:", hybrid_mrr)

        print("\nReranked")
        print("Mean Recall@5:", reranking_mean_recall)
        print("MRR:", reranking_mrr)

    finally:
        db.close()
        langfuse.flush()


def eval_retrieval():
    with propagate_attributes(
        environment="evaluation",
        tags=["rag-evaluation", "retrieval-evaluation"],
    ):
        return _eval_retrieval()


if __name__ == "__main__":
    eval_retrieval()
