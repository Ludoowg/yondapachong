from sentence_transformers import CrossEncoder

MODELE_RERANK = "BAAI/bge-reranker-v2-m3" # cross-encoder multilingue

reranker = None


def get_reranker():
    global reranker

    if reranker is None:
        reranker = CrossEncoder(MODELE_RERANK)

    return reranker

def reranking(question: str, candidats: list[tuple], k: int = 5):

    list_text = [
        rag.text
        for rag, rrf_scores in candidats
    ]

    paires = [(question, candidat) for candidat in list_text]
    model = get_reranker()
    scores = model.predict(paires)
    classement = sorted(zip(candidats, scores), key=lambda x: x[1], reverse=True)
    return classement[:k]