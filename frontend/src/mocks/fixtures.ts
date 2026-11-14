import type { Comment, Post, Source, Subreddit } from '../api/types';

/** Example content for the mock API. Threads and usernames are made up. */

const fetched = '2026-11-01T10:00:00Z';

export const subreddits: Subreddit[] = [
  {
    id: 1,
    reddit_id: 't5_saas',
    name: 'SaaS',
    title: 'SaaS',
    description: null,
    weekly_active_users: null,
    weekly_contributions: null,
    fetched_at: fetched,
  },
  {
    id: 2,
    reddit_id: 't5_startups',
    name: 'startups',
    title: 'Startups',
    description: null,
    weekly_active_users: null,
    weekly_contributions: null,
    fetched_at: fetched,
  },
  {
    id: 3,
    reddit_id: 't5_entrepreneur',
    name: 'Entrepreneur',
    title: 'Entrepreneur',
    description: null,
    weekly_active_users: null,
    weekly_contributions: null,
    fetched_at: fetched,
  },
];

export const posts: Post[] = [
  {
    id: 11,
    reddit_id: 't3_a1',
    subreddit_id: 1,
    author: 'founder_notes',
    title: 'What I learned from 20 customer interviews before writing code',
    content:
      'Ask about the last time they hit the problem, not whether they would use your product. People are bad at predicting their own behaviour but good at describing what they did last week.',
    url: 'https://www.reddit.com/r/SaaS/comments/example_a1/',
    created_at: '2026-08-12T09:00:00Z',
    fetched_at: fetched,
  },
  {
    id: 12,
    reddit_id: 't3_a2',
    subreddit_id: 2,
    author: 'growthcraft',
    title: 'Does landing page validation actually work?',
    content: 'I keep seeing people recommend a landing page and a waitlist. Is that a real signal?',
    url: 'https://www.reddit.com/r/startups/comments/example_a2/',
    created_at: '2026-09-02T09:00:00Z',
    fetched_at: fetched,
  },
  {
    id: 13,
    reddit_id: 't3_a3',
    subreddit_id: 3,
    author: 'quietbuilder',
    title: 'Stop asking “would you use this?”',
    content:
      'People are polite. Ask what they currently pay to solve the problem, and how much time it costs them.',
    url: 'https://www.reddit.com/r/Entrepreneur/comments/example_a3/',
    created_at: '2026-06-20T09:00:00Z',
    fetched_at: fetched,
  },
  {
    id: 14,
    reddit_id: 't3_a4',
    subreddit_id: 1,
    author: 'opsfirst',
    title: 'Concierge MVP before a single line of code',
    content: 'We delivered the service by hand for six weeks before automating anything.',
    url: 'https://www.reddit.com/r/SaaS/comments/example_a4/',
    created_at: '2026-07-08T09:00:00Z',
    fetched_at: fetched,
  },
];

export const comments: Comment[] = [
  {
    id: 21,
    reddit_id: 't1_c1',
    post_id: 12,
    author: 'growthcraft',
    title: 'Does landing page validation actually work?',
    content:
      'Signups are cheap. Put a real price on the page and see who clicks “Buy”. That is the signal.',
    url: 'https://www.reddit.com/r/startups/comments/example_a2/comment/c1/',
    created_at: '2026-09-03T09:00:00Z',
    fetched_at: fetched,
  },
  {
    id: 22,
    reddit_id: 't1_c2',
    post_id: 14,
    author: 'shipweekly',
    title: 'Concierge MVP before a single line of code',
    content: 'Count deposits and booked calls. Everything else, including compliments, is noise.',
    url: 'https://www.reddit.com/r/SaaS/comments/example_a4/comment/c2/',
    created_at: '2026-10-01T09:00:00Z',
    fetched_at: fetched,
  },
];

export const response = `Across these threads, founders mostly validate **before writing code**, and the advice converges on three moves.

**1. Talk to people who already have the problem.** Several founders recommend a dozen or more short conversations, asking how people solve the problem today rather than pitching the idea [SOURCE 1][SOURCE 3].

**2. Test willingness to pay early.** A landing page with real pricing, or a pre-order, gives a stronger signal than an email waitlist on its own [SOURCE 2].

**3. Deliver a manual version first.** A “concierge” MVP, where the service is done by hand, shows what is worth automating [SOURCE 4].

Some commenters warn that compliments in interviews are unreliable: they suggest counting commitments, such as deposits or booked calls, instead [SOURCE 5].`;

export const sources: Source[] = [
  { source_id: 1, rag_id: 101, post_id: 11, comment_id: null, url: posts[0]!.url },
  { source_id: 2, rag_id: 102, post_id: null, comment_id: 21, url: comments[0]!.url },
  { source_id: 3, rag_id: 103, post_id: 13, comment_id: null, url: posts[2]!.url },
  { source_id: 4, rag_id: 104, post_id: 14, comment_id: null, url: posts[3]!.url },
  { source_id: 5, rag_id: 105, post_id: null, comment_id: 22, url: comments[1]!.url },
];
