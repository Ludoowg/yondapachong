import { apiFetch } from './client';
import type {
  LoginInput,
  RegisterInput,
  Search,
  SearchAccepted,
  SearchListItem,
  Token,
  User,
} from './types';

export const api = {
  /** OAuth2 password form: the backend reads the email from the `username` field. */
  login: ({ email, password }: LoginInput) =>
    apiFetch<Token>('/login', { method: 'POST', form: { username: email, password }, auth: false }),

  register: (input: RegisterInput) =>
    apiFetch<User>('/users/', { method: 'POST', json: input, auth: false }),

  me: () => apiFetch<User>('/users/me'),

  listSearches: () => apiFetch<SearchListItem[]>('/search/'),

  getSearch: (id: number) => apiFetch<Search>(`/search/${id}`),

  createSearch: (query: string) =>
    apiFetch<SearchAccepted>('/search/', { method: 'POST', json: { query } }),

  deleteSearch: (id: number) => apiFetch<void>(`/search/${id}`, { method: 'DELETE' }),
};

export const queryKeys = {
  me: ['me'] as const,
  searches: ['searches'] as const,
  search: (id: number) => ['search', id] as const,
};

/** Must match the backend's limits (schemas.py and routers/search.py). */
export const LIMITS = {
  queryMin: 3,
  queryMax: 255,
  usernameMin: 3,
  usernameMax: 50,
  passwordMin: 8,
  passwordMax: 128,
  searchesPerDay: 10,
} as const;
