import { http, HttpResponse } from 'msw';
import { API_URL } from '../api/client';
import type { Search, SearchListItem, User } from '../api/types';
import * as fx from './fixtures';

/**
 * In-memory fake of the FastAPI backend, used by the tests and by `npm run dev:mock`.
 * It follows the real contract: 202 + polling, 409 while a search runs, 429 after 10/24 h.
 */

interface MockUser extends User {
  password: string;
}

interface MockSearch {
  id: number;
  userId: number;
  query: string;
  createdAt: number;
  deleted: boolean;
  outcome: 'done' | 'failed';
  error?: string;
}

export const mockConfig = {
  /** How long a new search stays "pending". */
  pipelineMs: 8000,
};

const db = {
  users: [] as MockUser[],
  searches: [] as MockSearch[],
  nextUserId: 1,
  nextSearchId: 1,
};

export function resetMockDb({ seed = true }: { seed?: boolean } = {}) {
  db.users = [{ id: 1, username: 'demo', email: 'demo@example.com', password: 'password123' }];
  db.nextUserId = 2;
  db.searches = [];
  db.nextSearchId = 1;
  if (seed) {
    const hour = 3600 * 1000;
    const now = Date.now();
    addSearch(1, 'How to price a B2B tool for small teams?', now - 7 * 24 * hour, 'done');
    addSearch(
      1,
      'Is a coding bootcamp still worth it?',
      now - 3 * 24 * hour,
      'failed',
      'The search could not be completed. Please try again later.',
    );
    addSearch(1, 'Best self-hosted alternatives to Notion?', now - 26 * hour, 'done');
  }
}

function addSearch(
  userId: number,
  query: string,
  createdAt: number,
  outcome: 'done' | 'failed',
  error?: string,
) {
  const search: MockSearch = {
    id: db.nextSearchId++,
    userId,
    query,
    createdAt,
    deleted: false,
    outcome,
    error,
  };
  db.searches.push(search);
  return search;
}

function statusOf(s: MockSearch) {
  return Date.now() - s.createdAt < mockConfig.pipelineMs ? 'pending' : s.outcome;
}

function userFrom(request: Request): MockUser | undefined {
  const token = request.headers.get('Authorization')?.replace(/^Bearer\s+/i, '');
  const id = token?.startsWith('mock-token-') ? Number(token.slice('mock-token-'.length)) : NaN;
  return db.users.find((u) => u.id === id);
}

const unauthorized = () =>
  HttpResponse.json({ detail: 'Could not validate credentials' }, { status: 401 });

function toDetail(s: MockSearch): Search {
  const status = statusOf(s);
  const done = status === 'done';
  return {
    id: s.id,
    user_id: s.userId,
    query: s.query,
    status,
    response: done ? fx.response : null,
    sources: done ? fx.sources : null,
    error:
      status === 'failed'
        ? (s.error ?? 'The search could not be completed. Please try again later.')
        : null,
    created_at: new Date(s.createdAt).toISOString(),
    subreddits: status === 'pending' ? [] : fx.subreddits,
    posts: status === 'pending' ? [] : fx.posts,
    comments: status === 'pending' ? [] : fx.comments,
  };
}

const url = (path: string) => `${API_URL}${path}`;

export const handlers = [
  http.post(url('/login'), async ({ request }) => {
    const form = new URLSearchParams(await request.text());
    const user = db.users.find(
      (u) => u.email === form.get('username') && u.password === form.get('password'),
    );
    if (!user) return HttpResponse.json({ detail: 'Invalid Credentials' }, { status: 401 });
    return HttpResponse.json({ access_token: `mock-token-${user.id}`, token_type: 'bearer' });
  }),

  http.post(url('/users/'), async ({ request }) => {
    const body = (await request.json()) as { username: string; email: string; password: string };
    if (db.users.some((u) => u.username === body.username)) {
      return HttpResponse.json(
        { detail: `username ${body.username} already exists` },
        { status: 409 },
      );
    }
    if (db.users.some((u) => u.email === body.email)) {
      return HttpResponse.json(
        { detail: 'account with this email already exists' },
        { status: 409 },
      );
    }
    const user: MockUser = { id: db.nextUserId++, ...body };
    db.users.push(user);
    return HttpResponse.json(
      { id: user.id, username: user.username, email: user.email },
      { status: 201 },
    );
  }),

  http.get(url('/users/me'), ({ request }) => {
    const user = userFrom(request);
    if (!user) return unauthorized();
    return HttpResponse.json({ id: user.id, username: user.username, email: user.email });
  }),

  http.get(url('/search/'), ({ request }) => {
    const user = userFrom(request);
    if (!user) return unauthorized();
    const items: SearchListItem[] = db.searches
      .filter((s) => s.userId === user.id && !s.deleted)
      .sort((a, b) => b.createdAt - a.createdAt)
      .map((s) => ({
        id: s.id,
        query: s.query,
        status: statusOf(s),
        created_at: new Date(s.createdAt).toISOString(),
      }));
    return HttpResponse.json(items);
  }),

  http.post(url('/search/'), async ({ request }) => {
    const user = userFrom(request);
    if (!user) return unauthorized();
    const { query } = (await request.json()) as { query: string };
    if (query.length < 3 || query.length > 255) {
      return HttpResponse.json(
        { detail: [{ loc: ['body', 'query'], msg: 'invalid length', type: 'string_too_short' }] },
        { status: 422 },
      );
    }
    const mine = db.searches.filter((s) => s.userId === user.id);
    if (mine.filter((s) => Date.now() - s.createdAt < 24 * 3600 * 1000).length >= 10) {
      return HttpResponse.json(
        { detail: 'You have reached the limit of 10 searches per 24 hours.' },
        { status: 429 },
      );
    }
    if (mine.some((s) => statusOf(s) === 'pending')) {
      return HttpResponse.json({ detail: 'Une recherche est déjà en cours.' }, { status: 409 });
    }
    // Lets you demo the failure state: any question containing "fail" fails.
    const fails = /fail/i.test(query);
    const s = addSearch(
      user.id,
      query,
      Date.now(),
      fails ? 'failed' : 'done',
      fails ? 'The search could not be completed. Please try again later.' : undefined,
    );
    return HttpResponse.json({ id: s.id, status: statusOf(s) }, { status: 202 });
  }),

  http.get(url('/search/:id'), ({ request, params }) => {
    const user = userFrom(request);
    if (!user) return unauthorized();
    const s = db.searches.find(
      (x) => x.id === Number(params.id) && x.userId === user.id && !x.deleted,
    );
    if (!s)
      return HttpResponse.json(
        { detail: `search with id ${params.id} not found` },
        { status: 404 },
      );
    return HttpResponse.json(toDetail(s));
  }),

  http.delete(url('/search/:id'), ({ request, params }) => {
    const user = userFrom(request);
    if (!user) return unauthorized();
    const s = db.searches.find(
      (x) => x.id === Number(params.id) && x.userId === user.id && !x.deleted,
    );
    if (!s)
      return HttpResponse.json(
        { detail: `search with id ${params.id} does not exist` },
        { status: 404 },
      );
    if (statusOf(s) === 'pending') {
      return HttpResponse.json(
        { detail: 'Une recherche en cours ne peut pas être supprimée.' },
        { status: 409 },
      );
    }
    s.deleted = true;
    return new HttpResponse(null, { status: 204 });
  }),
];

resetMockDb();
