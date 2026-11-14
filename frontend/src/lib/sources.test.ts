import { describe, expect, it } from 'vitest';
import type { Search } from '../api/types';
import * as fx from '../mocks/fixtures';
import { buildSourceViews, excerpt } from './sources';

const search: Search = {
  id: 1,
  user_id: 1,
  query: 'q',
  status: 'done',
  response: fx.response,
  sources: fx.sources,
  error: null,
  created_at: '2026-11-01T10:00:00Z',
  subreddits: fx.subreddits,
  posts: fx.posts,
  comments: fx.comments,
};

describe('buildSourceViews', () => {
  it('enriches a post source with its subreddit, author and excerpt', () => {
    const [first] = buildSourceViews(search);
    expect(first).toMatchObject({
      n: 1,
      kind: 'post',
      subreddit: 'r/SaaS',
      title: 'What I learned from 20 customer interviews before writing code',
      author: 'u/founder_notes',
      url: 'https://www.reddit.com/r/SaaS/comments/example_a1/',
    });
    expect(first?.excerpt).toMatch(/^Ask about the last time/);
  });

  it('finds the subreddit of a comment through its parent post', () => {
    const second = buildSourceViews(search)[1];
    expect(second).toMatchObject({
      n: 2,
      kind: 'comment',
      subreddit: 'r/startups',
      author: 'u/growthcraft',
    });
  });

  it('falls back to the URL alone when the Reddit item is missing', () => {
    const views = buildSourceViews({ ...search, posts: [], comments: [], subreddits: [] });
    expect(views[0]).toMatchObject({ n: 1, subreddit: null, title: null, url: fx.sources[0]!.url });
  });

  it('keeps the backend numbering, even with gaps', () => {
    const views = buildSourceViews({ ...search, sources: [fx.sources[2]!, fx.sources[0]!] });
    expect(views.map((v) => v.n)).toEqual([1, 3]);
  });

  it('returns nothing when there are no sources', () => {
    expect(buildSourceViews({ ...search, sources: null })).toEqual([]);
  });
});

describe('excerpt', () => {
  it('cuts long text on a word boundary', () => {
    const text = 'word '.repeat(100);
    const out = excerpt(text, 50)!;
    expect(out.length).toBeLessThanOrEqual(51);
    expect(out.endsWith('…')).toBe(true);
  });
});
