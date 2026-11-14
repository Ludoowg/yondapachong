# Frontend

Web client for the Reddit RAG search API in `../backend`. You ask a question, the backend searches Reddit, indexes the threads and writes an answer; this app shows the answer with every source cited and clickable.

## Stack

- **Vite + React 19 + TypeScript** (strict)
- **React Router**: `/auth`, `/` and `/search/:id`
- **TanStack Query**: API calls, cache, and polling of `GET /search/{id}` while a search is `pending`
- **CSS Modules + CSS variables**: light and dark themes, no UI library
- **Built-in FR / EN switch**: typed dictionaries (`src/i18n`); TypeScript fails the build if a translation is missing
- **Vitest + Testing Library + MSW**: tests run against an in-memory fake of the API

## Getting started

Requires Node 20+.

```bash
cd frontend
npm install
cp .env.example .env   # VITE_API_URL=http://localhost:8000
npm run dev            # http://localhost:5173
```

The backend must allow this origin: set `CORS_ORIGINS=http://localhost:5173` in `backend/.env`.

### Demo without the backend

```bash
npm run dev:mock
```

Runs the app against a fake API in the browser (Mock Service Worker). Sign in with `demo@example.com` / `password123`. A new search stays "running" for 8 seconds, then returns an example answer; any question containing the word "fail" ends in the failed state. The threads and usernames in this mode are made up.

## Scripts

| Command             | What it does                             |
| ------------------- | ---------------------------------------- |
| `npm run dev`       | Dev server on port 5173                  |
| `npm run dev:mock`  | Dev server with the fake API             |
| `npm run build`     | Type check + production build in `dist/` |
| `npm test`          | Unit and integration tests               |
| `npm run lint`      | ESLint                                   |
| `npm run typecheck` | TypeScript only                          |

## How it talks to the API

| Screen                   | Calls                                                                       |
| ------------------------ | --------------------------------------------------------------------------- |
| Sign in / create account | `POST /login` (form, email in `username`), `POST /users/` then auto sign-in |
| Sidebar                  | `GET /users/me`, `GET /search/`, `DELETE /search/{id}`                      |
| New search               | `POST /search/` → `202 {id, status}` → navigate to `/search/{id}`           |
| Search page              | `GET /search/{id}` every 3 s while `pending`, then shows `done` or `failed` |

- The answer contains markers like `[SOURCE 2]`. They become clickable chips linked to the matching source card (`src/lib/citations.ts`). The text is never injected as HTML.
- `sources` only holds ids and a URL. The source cards get their subreddit, title, author and excerpt from the `posts`, `comments` and `subreddits` returned with the search (`src/lib/sources.ts`).
- Backend error messages are not shown as-is: the app picks a translated message from the HTTP status (401, 409, 422, 429) or from the known `error` texts of a failed search (`src/lib/errors.ts`).
- Any 401 signs the user out and shows "session expired".

## Known limits

- The JWT is kept in `localStorage`, because the API returns it in the response body. It is simple, but readable by any script running on the page if an XSS flaw ever existed.
- The API reports only `pending` / `done` / `failed`, so the loading screen lists the pipeline steps for context without ticking them off.
- The FR / EN switch translates the interface only. The generated answer follows the language of the question, and Reddit sources stay in their original language.

## Structure

```
src/
  api/          typed client, endpoints, types mirroring backend/app/schemas.py
  auth/         auth context, protected routes
  components/   sidebar, search form, answer, sources, loading panel…
  hooks/        data hooks (history, polling, create, delete)
  i18n/         en.ts, fr.ts, provider
  lib/          citations parser, source enrichment, error mapping
  mocks/        fake API used by tests and `dev:mock`
  pages/        AuthPage, HomePage, SearchPage, layout
  test/         integration tests
```
