import type { Search } from '../api/types';

export interface SourceView {
  /** Number used by the citations in the answer. */
  n: number;
  kind: 'post' | 'comment';
  subreddit: string | null;
  title: string | null;
  author: string | null;
  createdAt: string | null;
  excerpt: string | null;
  url: string | null;
}

const EXCERPT_LENGTH = 180;

export function excerpt(text: string | null | undefined, max = EXCERPT_LENGTH): string | null {
  if (!text) return null;
  const clean = text.replace(/\s+/g, ' ').trim();
  if (clean.length <= max) return clean;
  const cut = clean.slice(0, max);
  const lastSpace = cut.lastIndexOf(' ');
  return `${cut.slice(0, lastSpace > max * 0.6 ? lastSpace : max)}…`;
}

/**
 * `search.sources` only carries ids and a URL. The posts, comments and subreddits
 * returned by GET /search/{id} let us show a title, an author and an excerpt.
 */
export function buildSourceViews(search: Search): SourceView[] {
  const posts = new Map(search.posts.map((p) => [p.id, p]));
  const comments = new Map(search.comments.map((c) => [c.id, c]));
  const subreddits = new Map(search.subreddits.map((s) => [s.id, s]));

  return [...(search.sources ?? [])]
    .sort((a, b) => a.source_id - b.source_id)
    .map((source) => {
      const comment = source.comment_id != null ? comments.get(source.comment_id) : undefined;
      const post = comment
        ? posts.get(comment.post_id)
        : source.post_id != null
          ? posts.get(source.post_id)
          : undefined;
      const subreddit = post ? subreddits.get(post.subreddit_id) : undefined;
      const item = comment ?? post;

      return {
        n: source.source_id,
        kind: source.comment_id != null ? 'comment' : 'post',
        subreddit: subreddit ? `r/${subreddit.name}` : null,
        title: comment?.title ?? post?.title ?? null,
        author: item?.author ? `u/${item.author}` : null,
        createdAt: item?.created_at ?? null,
        excerpt: excerpt(item?.content),
        url: source.url ?? item?.url ?? null,
      };
    });
}
