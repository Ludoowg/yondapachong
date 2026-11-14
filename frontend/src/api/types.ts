// Mirrors backend/app/schemas.py. Keep in sync when the API changes.

export type SearchStatus = 'pending' | 'done' | 'failed';

export interface User {
  id: number;
  username: string;
  email: string;
}

export interface Token {
  access_token: string;
  token_type: string;
}

export interface Source {
  /** Number used in the answer text, e.g. "[SOURCE 2]". */
  source_id: number;
  rag_id: number;
  post_id: number | null;
  comment_id: number | null;
  url: string | null;
}

export interface Subreddit {
  id: number;
  reddit_id: string;
  name: string;
  title: string | null;
  description: string | null;
  weekly_active_users: number | null;
  weekly_contributions: number | null;
  fetched_at: string;
}

export interface Post {
  id: number;
  reddit_id: string;
  subreddit_id: number;
  author: string | null;
  title: string;
  content: string | null;
  url: string;
  created_at: string;
  fetched_at: string;
}

export interface Comment {
  id: number;
  reddit_id: string;
  post_id: number;
  author: string | null;
  title: string;
  content: string | null;
  url: string;
  created_at: string;
  fetched_at: string;
}

/** GET /search/{id} */
export interface Search {
  id: number;
  user_id: number;
  query: string;
  status: SearchStatus;
  response: string | null;
  sources: Source[] | null;
  error: string | null;
  created_at: string;
  subreddits: Subreddit[];
  posts: Post[];
  comments: Comment[];
}

/** GET /search/ */
export interface SearchListItem {
  id: number;
  query: string;
  status: SearchStatus;
  created_at: string;
}

/** POST /search/ (202) */
export interface SearchAccepted {
  id: number;
  status: SearchStatus;
}

export interface RegisterInput {
  username: string;
  email: string;
  password: string;
}

export interface LoginInput {
  email: string;
  password: string;
}
