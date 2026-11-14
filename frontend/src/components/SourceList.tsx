import { useI18n } from '../i18n/I18nProvider';
import type { SourceView } from '../lib/sources';
import { ExternalIcon } from './icons';
import styles from './SourceList.module.css';

interface Props {
  sources: SourceView[];
  active: number | null;
  onActivate: (n: number | null) => void;
}

export function SourceList({ sources, active, onActivate }: Props) {
  const { t, formatDate } = useI18n();

  return (
    <section className={styles.rail} aria-labelledby="sources-title">
      <div className={styles.header}>
        <h2 id="sources-title" className={styles.title}>
          {t.search.sourcesTitle}
        </h2>
        <span className={styles.from}>{t.search.fromReddit}</span>
      </div>

      {sources.length === 0 ? (
        <p className={styles.empty}>{t.search.noSources}</p>
      ) : (
        <ol className={styles.list}>
          {sources.map((s) => (
            <li
              key={s.n}
              id={`source-${s.n}`}
              tabIndex={-1}
              className={`${styles.card} ${active === s.n ? styles.active : ''}`}
              onMouseEnter={() => onActivate(s.n)}
              onMouseLeave={() => onActivate(null)}
            >
              <div className={styles.meta}>
                <span className={styles.number}>{s.n}</span>
                {s.subreddit && <span className={styles.subreddit}>{s.subreddit}</span>}
                <span>·</span>
                <span>{s.kind === 'post' ? t.search.post : t.search.comment}</span>
              </div>
              {s.title && <h3 className={styles.cardTitle}>{s.title}</h3>}
              {s.excerpt && <p className={styles.excerpt}>{s.excerpt}</p>}
              <div className={styles.footer}>
                <span className={styles.byline}>
                  {[s.author, s.createdAt ? formatDate(s.createdAt) : null]
                    .filter(Boolean)
                    .join(' · ')}
                </span>
                {s.url && (
                  <a
                    href={s.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className={styles.open}
                    onFocus={() => onActivate(s.n)}
                    onBlur={() => onActivate(null)}
                  >
                    {t.search.openOnReddit}
                    <ExternalIcon size={12} />
                  </a>
                )}
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
