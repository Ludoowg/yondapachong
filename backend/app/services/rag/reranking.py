import inspect

from sentence_transformers import CrossEncoder

from ...observability import observation

MODELE_RERANK = "BAAI/bge-reranker-v2-m3" # cross-encoder multilingue

reranker = None


def get_reranker():
    global reranker

    if reranker is None:
        reranker = CrossEncoder(MODELE_RERANK)

    return reranker

def _reranker_device(reranker_model) -> str:
    inner = getattr(reranker_model, "model", reranker_model)
    device = getattr(inner, "device", None)
    if device is not None and hasattr(device, "type"):
        return device.type
    try:
        return next(inner.parameters()).device.type
    except (StopIteration, AttributeError):
        return "cpu"


def _predict_batch_size(reranker_model):
    try:
        default = inspect.signature(reranker_model.predict).parameters["batch_size"].default
    except (KeyError, TypeError, ValueError):
        return None
    if default is inspect.Parameter.empty or not isinstance(default, int):
        return None
    return default


def reranking(question: str, candidats: list[tuple], k: int = 5):

    candidats = candidats[:20]

    list_text = [
        rag.text
        for rag, rrf_scores in candidats
    ]

    paires = [(question, candidat) for candidat in list_text]
    if reranker is None:
        with observation("reranker-model-loading", metadata={"model": MODELE_RERANK}) as loading:
            model = get_reranker()
            loading.update(metadata={"model": MODELE_RERANK, "device": _reranker_device(model)})
    else:
        model = get_reranker()

    with observation("reranking", metadata={"model": MODELE_RERANK}) as current:
        scores = model.predict(paires)
        classement = sorted(zip(candidats, scores), key=lambda x: x[1], reverse=True)
        results = classement[:k]
        metadata = {
            "model": MODELE_RERANK,
            "document_count": len(paires),
            "result_count": len(results),
            "device": _reranker_device(model),
        }
        batch_size = _predict_batch_size(model)
        if batch_size is not None:
            metadata["batch_size"] = batch_size
        current.update(metadata=metadata)
        return results