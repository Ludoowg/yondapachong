from app.services.rag import chunkation
from app.services.reddit import reddit_data_parse
from app import models

data = [
    {
        "dataType": "community",
        "id": "t5_testsub",
        "displayName": "TestSubreddit",
        "title": "Test Subreddit",
        "description": "A subreddit used for ingestion and chunking tests.",
        "weeklyActiveUsers": 100,
        "weeklyContributions": 50,
        "scrapedAt": "2026-10-19T10:00:00Z"
    },

    {
        "dataType": "post",
        "id": "t3_longpost",
        "parsedCommunityName": "TestSubreddit",
        "username": "long_post_author",
        "title": "A very long Reddit post for testing chunking",
        "body": """
            Building a reliable retrieval augmented generation system requires much more than simply sending a user question to a language model. The quality of the final answer depends heavily on how the source data is collected, cleaned, structured, indexed, retrieved, and finally presented to the language model. If the retrieval stage returns irrelevant information, even a very capable model may generate a poor or misleading answer. For that reason, developers should treat retrieval as a core part of the application rather than as a secondary implementation detail.

            One important step is document preparation. Raw data often arrives in different shapes and sizes. Some documents are extremely short, while others contain several thousand characters and discuss multiple topics. When a document is too long, splitting it into smaller chunks can make retrieval more precise. Each chunk should still contain enough context to preserve meaning, because a fragment that is too small may become ambiguous or useless. This is why chunk size and overlap are important design decisions in a RAG pipeline.

            Overlap is particularly useful when an important idea appears near the boundary between two chunks. Without overlap, the first chunk might contain the beginning of an explanation while the second chunk contains the conclusion. A small overlap repeats part of the text in both chunks, which reduces the chance of losing semantic context. However, overlap should not be excessive because duplicated text increases storage requirements and can cause retrieval systems to return several nearly identical chunks.

            After chunking, each chunk can be transformed into an embedding. An embedding is a numerical representation of the meaning of a piece of text. Texts with similar meanings tend to produce vectors that are closer together in vector space. This makes it possible to compare a user query with stored chunks and retrieve the most semantically relevant pieces of information. The system can then send only those relevant chunks to the language model instead of sending the entire database.

            Metadata remains important throughout this process. Each chunk should keep enough information to identify its original source. For a Reddit post, useful metadata may include the internal database identifier, Reddit identifier, subreddit identifier, URL, author, creation date, and chunk index. This makes it possible to trace the generated answer back to the original Reddit content and provide citations to the user.

            A strong RAG pipeline should also be tested carefully. Developers should verify that short documents create one chunk, long documents create multiple chunks, chunk overlap works correctly, and every chunk remains linked to its original source. Later tests should verify that embeddings are generated correctly, stored successfully, and retrieved in a meaningful order. Retrieval quality should be evaluated independently from answer generation so that problems can be diagnosed more easily.

            Finally, production systems often combine semantic retrieval with keyword-based retrieval. Semantic search is good at finding conceptually related text even when the exact same words are not used. Keyword methods such as BM25 can be better when the query contains exact product names, identifiers, or technical terms. Combining the two approaches can improve overall retrieval quality. A reranking stage can then reorder the retrieved candidates before the final context is sent to the language model.
            """.strip(),
        "url": "https://www.reddit.com/r/TestSubreddit/comments/longpost/",
        "createdAt": "2026-10-19T09:00:00Z",
        "scrapedAt": "2026-10-19T10:00:00Z"
    },

    {
        "dataType": "comment",
        "id": "t1_longcomment",
        "postId": "t3_longpost",
        "username": "long_comment_author",
        "title": "Long comment for chunking test",
        "url": "https://www.reddit.com/r/TestSubreddit/comments/longpost/longcomment/",
        "body": """
            I think one of the most difficult parts of building a useful AI search application is understanding the difference between storing information and indexing information. The relational database remains the source of truth because it contains the original posts, comments, identifiers, timestamps, and relationships. The vector representation exists for a different purpose: it allows the application to find semantically similar pieces of text quickly.

            For example, imagine that the database contains thousands of Reddit posts about SaaS, entrepreneurship, pricing, onboarding, churn, and product development. A user may ask a question using words that never appear exactly in the original documents. Traditional keyword search can miss useful results in this situation. Embeddings help because they capture semantic similarity rather than relying exclusively on identical words.

            Chunking becomes important when a post or comment contains several separate ideas. If the entire document is represented by a single embedding, the vector may represent an average of all those ideas and become less precise. Splitting the document into meaningful chunks allows the retrieval system to identify the exact part that is relevant to the user query. This is especially useful for long discussions where different paragraphs focus on different topics.

            The system should also avoid unnecessary work. If a document has already been chunked and embedded and the content has not changed, there is no reason to regenerate the embedding every time a new user performs a search. Instead, the application can reuse the existing vector representation. Only new or modified content should need to be processed again. This can significantly reduce computation time and cost.

            Another important concern is traceability. A retrieved chunk should never become disconnected from its original Reddit post or comment. The application should always know which source produced a chunk so that the final answer can include citations and so developers can inspect retrieval behavior during debugging. Good metadata and foreign key relationships make this possible.

            When the retrieval layer is reliable, the generation step becomes much easier. The application retrieves a small number of high-quality chunks, constructs a context window, and sends that context together with the user question to the language model. The model can then generate an answer grounded in the retrieved evidence instead of relying entirely on its internal knowledge. This is the core idea behind retrieval augmented generation.
            """.strip(),
        "createdAt": "2026-10-19T09:30:00Z",
        "scrapedAt": "2026-10-19T10:00:00Z"
    }
]

def test_post_chunk():
    chunks = chunkation.post_chunk("title", data[1]["body"])
    assert len(chunks) > 1
    assert chunks[0]["chunk_id"] == 0
    assert chunks[1]["chunk_id"] == 1
    assert all(chunk["text"] for chunk in chunks)

def test_comment_chunk():
    chunks = chunkation.comment_chunk(data[2]["body"])
    assert len(chunks) > 1
    assert chunks[0]["chunk_id"] == 0
    assert chunks[1]["chunk_id"] == 1
    assert all(chunk["text"] for chunk in chunks)

def test_long_post_and_comment_are_chunked(session):
    user = models.User(username="chunker", email="chunker@example.com", password_hash="hashed")
    session.add(user)
    session.flush()
    search = models.Search(user_id=user.id, query="chunks")
    session.add(search)
    session.commit()

    reddit_data_parse.parse_data(data, session, search)

    post = session.query(models.Posts).filter(
        models.Posts.reddit_id == "t3_longpost"
    ).first()

    comment = session.query(models.Comments).filter(
        models.Comments.reddit_id == "t1_longcomment"
    ).first()

    assert post is not None
    assert comment is not None

    post_chunks = session.query(models.RagChunk).filter(
        models.RagChunk.post_id == post.id
    ).all()

    comment_chunks = session.query(models.RagChunk).filter(
        models.RagChunk.comment_id == comment.id
    ).all()

    assert len(post_chunks) > 1
    assert len(comment_chunks) > 1

    assert all(chunk.post_id == post.id for chunk in post_chunks)
    assert all(chunk.comment_id == comment.id for chunk in comment_chunks)

