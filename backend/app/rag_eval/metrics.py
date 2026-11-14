def recall_at_k(retrieved_ids, relevant_ids, k):
    top_k = retrieved_ids[:k]

    relevant_found = [
        eval_id
        for eval_id in top_k
        if eval_id in relevant_ids
    ]

    return len(relevant_found) / len(relevant_ids)


def reciprocal_rank(retrieved_ids, relevant_ids):
    for rank, eval_id in enumerate(retrieved_ids, start=1):
        if eval_id in relevant_ids:
            return 1 / rank

    return 0