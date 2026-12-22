# Yondapachong

A web app that answers questions from live Reddit discussions, with every claim linked to the post or comment it comes from.

Reddit holds a lot of first-hand experience (founders, developers, customers), but it is scattered across subreddits and buried in long threads. Yondapachong collects the threads that matter for a question, indexes them, retrieves the most relevant passages and writes a short answer that cites them, so the reader can check each point at its source.

**[Live app](https://yondapachong.com)** · [Frontend README](frontend/README.md)

![A completed search: the answer with inline citations, the Reddit sources on the right and the search history on the left](docs/images/yondapachongresult.png)

*A completed search, interface in French. Each numbered marker in the answer points to a source on the right, which links to the original Reddit post or comment.*

## Contents

- [Key features](#key-features)
- [Demo](#demo)
- [Architecture](#architecture)
- [RAG pipeline](#rag-pipeline)
- [Evaluation and observability](#evaluation-and-observability)
- [Tech stack](#tech-stack)
- [Security](#security)
- [CI/CD](#cicd)
- [Local development](#local-development)
- [Engineering decisions](#engineering-decisions)
- [Limitations and next steps](#limitations-and-next-steps)
- [Repository layout](#repository-layout)

## Key features

- **Accounts:** sign-up and sign-in, with JWT-authenticated API calls. Each user only sees their own searches.
- **Live Reddit collection:** every question triggers a fresh collection of posts and comments, so answers are not limited to a pre-built dataset.
- **Hybrid retrieval:** keyword search (BM25) and semantic search (pgvector) are combined, then reordered by a cross-encoder reranker.
- **Answers with citations:** the answer marks its sources inline as `[SOURCE n]`. In the interface, each marker jumps to the matching source, which links to the original Reddit post or comment.
- **Asynchronous processing:** the API accepts a search immediately (`202 Accepted`) and runs the pipeline in the background. The interface polls the search and shows its state as running, done or failed.
- **Search history:** past searches are listed in a sidebar and can be deleted. Deletion is a soft delete.
- **Usage guards:** 10 searches per user every 24 hours, and one running search per user at a time.
- **Clear failures:** a failed search stores a user-facing reason, and searches interrupted by a restart are marked as failed instead of staying "running" forever.
- **Bilingual interface:** English and French.
- **Offline demo mode:** `npm run dev:mock` runs the whole interface against an in-browser fake API.

## Demo

The app is deployed at **[yondapachong.com](https://yondapachong.com)**. An account is required to run a search.

<!-- Demo GIF: add docs/images/demo.gif (question → running → answer), then uncomment. -->
<!-- ![Demo: asking a question and getting a cited answer](docs/images/demo.gif) -->

While a search runs, the interface shows its progress and blocks a second search until the first one finishes:

![A search in progress, with the pipeline steps and the elapsed time](docs/images/yondaresultpending.png)

To try the interface without any API key, run the frontend in mock mode ([instructions](#frontend)) and sign in with `demo@example.com` / `password123`.

## Architecture

![End-to-end architecture: CI/CD, AWS infrastructure, RAG pipeline and external services](docs/images/awsschema.png)

| Component | Role |
| --- | --- |
| CloudFront | Single HTTPS entry point. Serves the React build from S3 and forwards `/api/*` to the load balancer, so the browser talks to one origin and needs no CORS. |
| S3 | Hosts the static frontend build. |
| Application Load Balancer | Routes API traffic to the healthy ECS task, using `GET /` as health check. |
| ECS Fargate | Runs the FastAPI container: the REST API, the background search pipeline and the two local ML models. |
| RDS PostgreSQL + pgvector | Stores users, searches, Reddit content, text chunks and their embeddings, and runs the vector search. |
| ECR | Stores backend images, one per commit, tagged with the Git SHA. |
| Secrets Manager | Holds the application secrets injected into the task as environment variables. |
| NAT Gateway | Gives the task outbound access to OpenAI, Apify, Langfuse and the model downloads. |
| CloudWatch Logs | Collects container logs. |

The AWS resources were created in the console. They are not described as code in this repository; the GitHub Actions workflow only updates the existing ECS service, S3 bucket and CloudFront distribution.

## RAG pipeline

![RAG pipeline: indexing of Reddit content, then hybrid retrieval, reranking and cited generation](docs/images/ragpipeline.png)

A search goes from a question to a cited answer in six steps. Steps 1 to 6 run in a background task after the API has already answered the request.

**0. Create the search** (`routers/search.py`). The API checks the daily limit and that no other search is running for this user, saves the search as `pending`, schedules the pipeline and returns `202` with the search id. The interface polls `GET /search/{id}` every 3 seconds.

**1. Find relevant threads** (`services/reddit/reddit_url_generator.py`). An OpenAI Agents SDK agent with a web search tool proposes Reddit search URLs for the question. They are filtered (HTTPS, `reddit.com`, search pages only, no direct post links), deduplicated and capped at 7.
*Why:* Reddit content is spread across many subreddits. Letting an agent choose where to look gives the scraper targeted entry points instead of a single generic keyword search.

**2. Collect posts and comments** (`services/reddit/apify_collector.py`). An Apify Reddit scraper fetches up to 3 posts per URL and their comments, capped at 30 items per run, through residential proxies.
*Why:* scraping Reddit reliably needs proxies and maintenance. Delegating it to Apify keeps that complexity out of the API.

**3. Store, chunk and embed** (`services/reddit/reddit_data_parse.py`, `services/rag/chunkation.py`, `services/rag/embedding.py`). Subreddits, posts and comments are stored once, keyed by their Reddit id, and linked to every search that found them. Their text is split into chunks of 1,000 characters with 120 characters of overlap, cut at a sentence or word boundary when possible. Chunks without a vector are embedded with `intfloat/multilingual-e5-small` (384 dimensions), using the model's `passage:` / `query:` prefixes.
*Why:* chunks keep each passage focused enough to be retrieved and cited precisely. Deduplication means a thread found by several searches is embedded only once.

**4. Hybrid retrieval** (`services/rag/bm25.py`, `semantic_search.py`, `hybrid_search.py`). Both searches only look at chunks linked to the current search.
- BM25 returns the 30 best keyword matches.
- pgvector returns the 30 chunks closest to the question by cosine distance.
- Reciprocal rank fusion (k = 60) merges the two rankings using positions only, so the BM25 and cosine scores never need to be put on the same scale.

*Why hybrid:* BM25 catches exact terms (product names, acronyms, error messages) that embeddings can blur; vector search catches passages that say the same thing in other words. Each one covers the other's blind spots.

**5. Rerank** (`services/rag/reranking.py`). The 20 best fused chunks are scored against the question by `BAAI/bge-reranker-v2-m3`, a multilingual cross-encoder, and the top 5 are kept. The model is loaded when the API starts, so the first search does not pay for it.
*Why:* the first stage compares the question and each passage separately, which is fast but approximate. A cross-encoder reads the question and the passage together, which is more accurate but too slow for the whole corpus, so it only runs on a short list.

**6. Generate the answer** (`services/rag/generation_utils.py`). The model receives the question and the 5 passages labelled `[SOURCE 1]` to `[SOURCE 5]`, with instructions to answer only from them and to say when they are not enough. It returns a structured output (`LLMSearchResult`) containing the answer and the ids of the sources it used. Ids that were not in the context are discarded, and each remaining id is mapped back to its chunk, post or comment, and Reddit URL.
*Why:* structured output makes the citations machine-readable, and checking ids server-side prevents the answer from pointing to sources that were never given to the model.

**Errors and statuses.** Any exception in the pipeline rolls back the transaction and marks the search `failed` with a short, user-facing reason; the full error goes to the logs and to the Langfuse trace. When the API starts, searches still marked `pending` (interrupted by a restart or a deployment) are marked `failed`, which also releases the user's "one running search" slot.

## Evaluation and observability

**Offline evaluation** (`backend/app/rag_eval/`). A fixed corpus of 30 chunks and 10 questions with hand-labelled relevant chunks measures retrieval quality at each stage:

- Recall@5 and reciprocal rank for BM25, vector search, fusion and reranking, so the contribution of each step can be compared.
- On 5 questions, the generated answers are checked deterministically (cited ids exist in the context, the answer cites at least one source, saved sources match database rows) and scored by an LLM judge for relevance, faithfulness and hallucination.

```bash
cd backend
source .venv/bin/activate
python -m app.rag_eval.eval_retrieval
python -m app.rag_eval.eval_llm_response
```

Both scripts run against the `<DATABASE_NAME>_test` database and recreate its tables. The generation evaluation calls the OpenAI API.

Retrieval results on this dataset:

| Stage | Mean Recall@5 | MRR |
| --- | --- | --- |
| BM25 | 0.95 | 0.93 |
| Vector search | 1.00 | 1.00 |
| Hybrid (RRF) | 1.00 | 0.95 |
| Hybrid + reranker | 1.00 | 1.00 |

How to read these numbers:

- **The dataset is small and nearly saturated.** The 30 chunks cover six unrelated topics (SaaS, MMA, Kubernetes, rabbits, security, travel), so vector search alone already finds every relevant chunk. It is a regression check that each stage works, not a benchmark that proves hybrid search beats vector search.
- **The one hard query shows each stage's role.** For "How can I make my rabbit happier and less bored?", BM25 ranks travel chunks first because the wording differs from the relevant passages (Recall@5 0.5, reciprocal rank 0.33). Fusion inherits part of that error: both relevant chunks stay in the top 5, but the first of them only appears at rank 2. The reranker reads the question and each passage together and puts the relevant chunks back at ranks 1 and 2.
- **Next step:** a larger dataset built from real collected threads, with several close chunks on the same topic, to measure where hybrid retrieval and reranking actually make a difference.

**Tracing.** Every search is traced in Langfuse as one tree: the agent call and URL validation, the Apify run, document and query embeddings, each retrieval stage, reranking and the final generation, with timings, result counts and token usage. Email addresses and API-key-like strings are masked before spans are sent.

![Langfuse trace of a production search, with the duration of each pipeline step](docs/images/langfuse.png)

In this production trace, the search took 4 min 23 s in total: 3 min 44 s for the Apify collection, about 20 s for reranking on CPU, 7 s for the agent and 7 s for the final answer. The trace is what shows where the time goes, and points to scraping as the first thing to optimise.

## Tech stack

| Layer | Technologies | Purpose |
| --- | --- | --- |
| Frontend | React 19, TypeScript, Vite, React Router, TanStack Query, CSS Modules | Search interface, history, polling of running searches, FR / EN |
| Backend | Python 3.14, FastAPI, Pydantic, SQLAlchemy 2, Alembic | REST API, validation, ORM, versioned schema migrations |
| Database | PostgreSQL, pgvector | Relational data and vector similarity search in the same database |
| AI / RAG | OpenAI Agents SDK, OpenAI Responses API, Apify, Hugging Face Transformers, Sentence Transformers, BM25 | Thread discovery, collection, embeddings, retrieval, reranking, cited generation |
| Infrastructure | Docker, ECS Fargate, ECR, RDS, S3, CloudFront, ALB, Route 53, ACM, VPC, NAT Gateway | Container hosting, managed database, static hosting, HTTPS and routing |
| CI/CD | GitHub Actions | Quality checks, tests, image build, deployment of backend and frontend |
| Security | JWT (PyJWT), Argon2 (pwdlib), IAM with GitHub OIDC, Secrets Manager, Trivy, pip-audit, npm audit | Authentication, password storage, keyless deployment, secret storage, vulnerability scanning |
| Observability | Langfuse, CloudWatch Logs | LLM and pipeline traces, container logs |
| Testing | pytest with a real PostgreSQL + pgvector, Vitest, Testing Library, MSW | Backend and frontend automated tests |

## Security

**Implemented in the code**

- Passwords are hashed with Argon2. Login returns a signed JWT with an expiry; all search endpoints and the account endpoints (`/users/me`) require it. Only sign-up and login are public.
- Every search query is filtered by the authenticated user, so a user cannot read or delete another user's searches; unknown or foreign ids return `404`.
- Request bodies are validated by Pydantic (email format, length limits on usernames, passwords and questions).
- URLs returned by the agent are validated before being passed to the scraper, and source ids returned by the LLM are checked against the context.
- The frontend renders answers without injecting HTML.
- Langfuse spans are scrubbed of email addresses and API-key-like strings.
- Secrets are read from environment variables; `.env` files are git-ignored and only `.env.example` templates are committed.

**In the delivery pipeline**

- GitHub Actions assumes an IAM role through OpenID Connect. No AWS access keys are stored in GitHub.
- Python dependencies are audited with `pip-audit`, npm dependencies with `npm audit`, and the Docker image is scanned with Trivy. A fixable high or critical vulnerability fails the pipeline before anything is pushed.

**In the AWS configuration** (set up in the console, not versioned here)

- Application secrets are stored in Secrets Manager and injected into the ECS task.
- The task runs in a VPC behind the load balancer, with outbound traffic through a NAT Gateway.
- HTTPS is terminated at CloudFront with an ACM certificate.

Known gaps are listed in [Limitations](#limitations-and-next-steps).

## CI/CD

The workflow is [`.github/workflows/github-actions.yml`](.github/workflows/github-actions.yml). It runs on every push to `main`.

| Job | Depends on | What it does |
| --- | --- | --- |
| `backend-quality` | — | Ruff lint, `pip-audit` on `requirements.txt` |
| `backend-test` | — | Starts a `pgvector/pgvector` PostgreSQL service, enables the extension, runs `pytest -m "not integration"` |
| `frontend-test-build` | — | `npm ci`, `npm audit --audit-level=high`, ESLint, Vitest, type check and production build; uploads the build as an artifact |
| `docker-build` | the three jobs above | Builds the backend image for `linux/amd64`, scans it with Trivy, assumes the AWS role via OIDC, pushes the image to ECR tagged with the commit SHA, renders a new ECS task definition from the current one with the new image, deploys it and waits for the service to be stable |
| `frontend-deploy` | `frontend-test-build`, `docker-build` | Downloads the build artifact, syncs it to S3 with `--delete`, invalidates the CloudFront cache |

![A successful run of the pipeline: the three check jobs, then the Docker build and deployment, then the frontend deployment](docs/images/githubaction.png)

A few choices worth noting:

- **Nothing is deployed unless every check passes.** The three check jobs run in parallel; deployment only starts when all of them succeed.
- **Backend first, then frontend.** The frontend is published only after the new backend is stable, so a new interface never goes live in front of an old API.
- **No long-lived AWS keys.** GitHub issues a short-lived OIDC token, AWS exchanges it for temporary credentials of a dedicated role. There is no key to rotate or leak.
- **Traceable images.** Each image is tagged with the commit SHA, so any running task can be traced back to its exact code, and a rollback is a redeploy of a previous tag.
- **Real database in tests.** Backend tests run against PostgreSQL with pgvector rather than SQLite, so vector queries and the partial unique index are exercised as in production.

Database migrations are not part of the pipeline; they are applied with `alembic upgrade head` using the backend image.

## Local development

### Prerequisites

- Python 3.14
- Node.js 22
- Docker, for PostgreSQL with pgvector
- To run real searches: an OpenAI API key, an Apify token and a Reddit session token. Langfuse keys are optional for tracing.

### Database

```bash
docker run -d --name yondapachong-db -p 5432:5432 \
  -e POSTGRES_PASSWORD=postgres pgvector/pgvector:pg16

docker exec yondapachong-db psql -U postgres -c "CREATE DATABASE yondapachongdb"
docker exec yondapachong-db psql -U postgres -c "CREATE DATABASE yondapachongdb_test"
docker exec yondapachong-db psql -U postgres -d yondapachongdb -c "CREATE EXTENSION vector"
docker exec yondapachong-db psql -U postgres -d yondapachongdb_test -c "CREATE EXTENSION vector"
```

The `_test` database is used by the backend tests and the evaluation scripts.

### Backend

```bash
cd backend
python3.14 -m venv .venv
source .venv/bin/activate
pip install torch==2.14.1 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-dev.txt
cp .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

PyTorch is installed separately to get the CPU-only build, as in the Dockerfile. The API runs on `http://localhost:8000` with interactive documentation at `/docs`. The first start downloads the reranker model, and the first search downloads the embedding model.

Variables in `backend/.env`:

| Variable | Purpose |
| --- | --- |
| `DATABASE_HOSTNAME`, `DATABASE_PORT`, `DATABASE_USERNAME`, `DATABASE_PASSWORD`, `DATABASE_NAME` | PostgreSQL connection. Tests use `<DATABASE_NAME>_test`. |
| `SECRET_KEY`, `ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT signing key, algorithm (for example `HS256`) and token lifetime |
| `OPENAI_API_KEY` | Agent and answer generation |
| `APIFY_API_TOKEN`, `REDDIT_SESSION_TOKEN` | Reddit collection through Apify |
| `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_BASE_URL`, `LANGFUSE_TRACING_ENVIRONMENT` | Tracing |
| `CORS_ORIGINS` | Comma-separated allowed origins, for example `http://localhost:5173` |

### Frontend

```bash
cd frontend
npm ci
cp .env.example .env    # VITE_API_URL=http://localhost:8000
npm run dev             # http://localhost:5173
```

Or, without the backend:

```bash
npm run dev:mock        # sign in with demo@example.com / password123
```

More in the [frontend README](frontend/README.md).

### Tests and checks

```bash
# backend, from backend/ with the virtualenv active
pytest -m "not integration"
pip install ruff pip-audit && ruff check . && pip-audit -r requirements.txt

# frontend, from frontend/
npm test
npm run lint
npm run build
```

Tests marked `integration` call the real OpenAI API and are excluded from CI.

## Engineering decisions

- **FastAPI.** Typed request and response models generate validation and OpenAPI documentation from the same code, and its dependency injection keeps authentication and database sessions out of the route logic.
- **PostgreSQL with pgvector instead of a separate vector database.** Chunks, their vectors and the search they belong to live in the same database, so "the 30 nearest chunks for this search" is one SQL query with a join, inside the same transactions as the rest of the data. At this scale, a second datastore would add cost and synchronisation work without a clear benefit.
- **Hybrid retrieval with rank fusion.** Keyword and semantic search fail on different queries. Reciprocal rank fusion combines them without tuning weights or normalising incompatible scores.
- **A reranker on a short list.** Retrieval is tuned for recall (30 + 30 candidates), the cross-encoder for precision on the top 20. Only 5 passages reach the LLM, which keeps the prompt short and the citations meaningful.
- **Local open-source models for embeddings and reranking.** No per-call cost and no data sent out for these steps, and multilingual models because questions and threads are not always in English. The trade-off is memory and CPU in the API container.
- **Background tasks instead of a queue.** A search takes from one to several minutes, so the API returns `202` immediately and the client polls. FastAPI's `BackgroundTasks` was enough for a first version and avoids running a broker and a worker service; the consequences are listed below.
- **Database-level concurrency guard.** "One running search per user" is enforced by a partial unique index (`WHERE status = 'pending'`), not only by an application check, so two simultaneous requests cannot both start a search.
- **ECS Fargate.** Runs the existing Docker image without managing servers or a Kubernetes cluster, and rolling deployments come from the ECS service.
- **GitHub OIDC for deployment.** Removes the most common CI secret, long-lived AWS keys, at the cost of a one-time IAM trust setup.

## Limitations and next steps

**Current limitations**

- **The pipeline runs inside the API process.** A search in progress is lost if the task restarts or is replaced by a deployment; it is then marked as failed at the next start. Long searches also share CPU and memory with API requests.
- **No timeouts on external calls.** The agent and the Apify run are awaited without an explicit time limit, so a stuck external call keeps the search pending until it returns or the task restarts.
- **Dependence on scraping.** Collection depends on Apify, residential proxies and a Reddit session token. Results vary with what Reddit returns, and the volume per search is deliberately small (up to 30 items) to limit cost and latency.
- **Heavy container.** Both ML models run on CPU in the API container, which needs several GB of memory and loads the reranker at every start.
- **Always-on infrastructure.** The load balancer, NAT Gateway, RDS instance and Fargate task are billed even when the app is idle.
- **Manual infrastructure and migrations.** AWS resources are not described as code, and migrations are applied by hand.
- **Token storage.** The JWT is kept in `localStorage`, readable by any script running on the page. There is no refresh token or server-side revocation.
- **Retrieval is per search.** Only chunks collected for the current search are searched; content collected by earlier searches is not reused for new questions.

**Next steps**

1. Move the pipeline to a queue and a separate worker (for example SQS with a dedicated ECS service), with retries and timeouts on external calls.
2. Describe the AWS infrastructure with Terraform or AWS CDK, and run migrations as a pipeline step.
3. Build a harder evaluation set from real collected threads and run the evaluation in CI.
4. Move authentication to an HttpOnly cookie.

## Repository layout

```text
backend/
├── app/
│   ├── main.py                 FastAPI app, startup tasks, CORS
│   ├── models.py, schemas.py   SQLAlchemy models, Pydantic schemas
│   ├── oauth2.py, utils.py     JWT and password hashing
│   ├── observability.py        Langfuse client, span masking
│   ├── routers/                auth, users, search
│   ├── services/reddit/        URL agent, Apify collector, ingestion
│   ├── services/rag/           chunking, embeddings, BM25, vector search, fusion, reranking, generation
│   └── rag_eval/               evaluation corpus, dataset, metrics, scripts
├── alembic/                    database migrations
├── tests/                      pytest suite
└── Dockerfile
frontend/                       React client (see frontend/README.md)
.github/workflows/              CI/CD pipeline
docs/                           screenshots and documentation assets
```
