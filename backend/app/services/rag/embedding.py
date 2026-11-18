import contextvars
import time

import torch
import torch.nn.functional as F
from sqlalchemy.orm import Session
from torch import Tensor
from transformers import AutoModel, AutoTokenizer

from ... import models
from ...observability import _has_parent_span, observation

MODELE = 'intfloat/multilingual-e5-small'
tokenizer = None
model = None
_untraced_load_ms: contextvars.ContextVar[float | None] = contextvars.ContextVar(
    "untraced_embedding_load_ms",
    default=None,
)
_untraced_vectorisation: contextvars.ContextVar[dict | None] = contextvars.ContextVar(
    "untraced_vectorisation",
    default=None,
)

def get_tokenizer():
    global tokenizer

    if tokenizer is None:
        tokenizer = AutoTokenizer.from_pretrained(MODELE)

    return tokenizer

def get_model():
    global model

    if model is None:
        model = AutoModel.from_pretrained(MODELE)

    return model


def _model_device(module) -> str:
    try:
        return next(module.parameters()).device.type
    except (StopIteration, AttributeError):
        return "cpu"


def consume_untraced_load_ms():
    duration = _untraced_load_ms.get()
    _untraced_load_ms.set(None)
    return duration


def consume_untraced_vectorisation():
    details = _untraced_vectorisation.get()
    _untraced_vectorisation.set(None)
    return details


def ensure_loaded() -> None:
    if tokenizer is not None and model is not None:
        return

    with observation(
        "embedding-model-loading",
        metadata={"model": MODELE},
    ) as current:
        get_tokenizer()
        loaded = get_model()
        current.update(metadata={"model": MODELE, "device": _model_device(loaded)})
    if current.span is None:
        _untraced_load_ms.set(current.metadata.get("duration_ms"))


def embedding_metadata(text_count: int, dimensions: int | None, reused: bool) -> dict:
    metadata = {
        "model": MODELE,
        "text_count": text_count,
        "dimensions": dimensions,
        "device": _model_device(model) if model is not None else None,
        "batch_size": text_count,
        "model_reused": reused,
    }
    prior_load = consume_untraced_load_ms()
    if prior_load is not None:
        metadata["prior_untraced_model_load_ms"] = prior_load
    prior_vectorisation = consume_untraced_vectorisation()
    if prior_vectorisation is not None:
        metadata["prior_untraced_vectorisation_ms"] = prior_vectorisation["duration_ms"]
        metadata["prior_untraced_vectorisation_text_count"] = prior_vectorisation["text_count"]
        metadata["prior_untraced_vectorisation_dimensions"] = prior_vectorisation["dimensions"]
    return metadata


def vectorisation(texts: list[str]) -> list[list[float]]:

    def average_pool(last_hidden_states: Tensor, attention_mask: Tensor) -> Tensor:
        last_hidden = last_hidden_states.masked_fill(~attention_mask[..., None].bool(), 0.0)
        return last_hidden.sum(dim=1) / attention_mask.sum(dim=1)[..., None]


    # Each input text should start with "query: " or "passage: ", even for non-English texts.
    # For tasks other than retrieval, you can simply use the "query: " prefix.
    # input_texts = ['query: how much protein should a female eat',
    #             'query: 南瓜的家常做法',
    #             "passage: As a general guideline, the CDC's average requirement of protein for women ages 19 to 70 is 46 grams per day. But, as you can see from this chart, you'll need to increase that if you're expecting or training for a marathon. Check out the chart below to see how much protein you should be eating each day.",
    #             "passage: 1.清炒南瓜丝 原料:嫩南瓜半个 调料:葱、盐、白糖、鸡精 做法: 1、南瓜用刀薄薄的削去表面一层皮,用勺子刮去瓤 2、擦成细丝(没有擦菜板就用刀慢慢切成细丝) 3、锅烧热放油,入葱花煸出香味 4、入南瓜丝快速翻炒一分钟左右,放盐、一点白糖和鸡精调味出锅 2.香葱炒南瓜 原料:南瓜1只 调料:香葱、蒜末、橄榄油、盐 做法: 1、将南瓜去皮,切成片 2、油锅8成热后,将蒜末放入爆香 3、爆香后,将南瓜片放入,翻炒 4、在翻炒的同时,可以不时地往锅里加水,但不要太多 5、放入盐,炒匀 6、南瓜差不多软和绵了之后,就可以关火 7、撒入香葱,即可出锅"]

    

    ensure_loaded()
    started = time.perf_counter()

    # Tokenize the input texts
    tokenizer = get_tokenizer()
    batch_dict = tokenizer(texts, max_length=512, padding=True, truncation=True, return_tensors='pt')

    with torch.no_grad():
        model = get_model()
        outputs = model(**batch_dict)
        
    embeddings = average_pool(outputs.last_hidden_state, batch_dict['attention_mask'])

    # normalize embeddings
    embeddings = F.normalize(embeddings, p=2, dim=1)
    # scores = (embeddings[:2] @ embeddings[2:].T) * 100
    # print(scores.tolist())y

    vectors = embeddings.tolist()
    if not _has_parent_span():
        _untraced_vectorisation.set({
            "duration_ms": round((time.perf_counter() - started) * 1000, 3),
            "text_count": len(texts),
            "dimensions": len(vectors[0]) if vectors else None,
        })
    return vectors


def generate_missing_embeddings(db: Session):

    chunks = (db.query(models.RagChunk).filter(models.RagChunk.embedding.is_(None)).all())

    if not chunks:
        return 

    texts = [
        f"passage: {chunk.text}"
        for chunk in chunks
    ]

    reused = model is not None and tokenizer is not None
    ensure_loaded()
    with observation("document-embeddings", as_type="embedding", model=MODELE) as current:
        embeddings = vectorisation(texts)
        dimensions = len(embeddings[0]) if embeddings else None
        current.update(
            metadata=embedding_metadata(len(texts), dimensions, reused),
            output={"text_count": len(texts), "dimensions": dimensions},
        )

    for chunk, vector in zip(chunks, embeddings):
        chunk.embedding = vector

    db.commit()

