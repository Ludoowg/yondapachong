from app.services.rag.embedding import vectorisation, generate_missing_embeddings
from app import models

texts = [
    "passage: Python is a programming language often used for backend development, automation, data science, and artificial intelligence.",

    "passage: Building a SaaS product requires understanding customer problems, validating demand, developing the product, and finding a sustainable business model.",

    "passage: Mixed martial arts combines striking, wrestling, grappling, and submissions. Fighters need good conditioning, technique, and tactical awareness."
]

def test_vectorisation():
    embeddings = vectorisation(texts)
    assert len(embeddings) == len(texts)
    for embedding in embeddings:
        assert len(embedding) == 384
        assert all(isinstance(value, float) for value in embedding)


def test_generate_missing_embeddings(session):

    chunk1 = models.RagChunk(
        source_type="post",
        chunk_index=0,
        text="Python is useful for backend development.",
        start_char=0,
        end_char=41,
        embedding=None
    )

    chunk2 = models.RagChunk(
        source_type="comment",
        chunk_index=0,
        text="SaaS founders need to validate customer demand.",
        start_char=0,
        end_char=47,
        embedding=None
    )

    session.add_all([chunk1, chunk2])
    session.commit()

    generate_missing_embeddings(session)

    session.refresh(chunk1)
    session.refresh(chunk2)

    assert chunk1.embedding is not None
    assert chunk2.embedding is not None

    assert len(chunk1.embedding) == 384
    assert len(chunk2.embedding) == 384