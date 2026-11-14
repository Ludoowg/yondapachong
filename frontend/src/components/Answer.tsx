import { Fragment, useMemo } from 'react';
import type { MouseEvent } from 'react';
import { useI18n } from '../i18n/I18nProvider';
import { parseAnswer, type Segment } from '../lib/citations';
import styles from './Answer.module.css';

interface Props {
  response: string;
  /** Source numbers that exist in the source list. */
  available: Set<number>;
  active: number | null;
  onActivate: (n: number | null) => void;
}

export function Answer({ response, available, active, onActivate }: Props) {
  const blocks = useMemo(() => parseAnswer(response), [response]);

  const renderSegments = (segments: Segment[]) =>
    segments.map((seg, i) => {
      if (seg.type === 'text') return <Fragment key={i}>{seg.text}</Fragment>;
      if (seg.type === 'bold') return <strong key={i}>{seg.text}</strong>;
      return (
        <span key={i} className={styles.citeGroup}>
          {seg.ids.map((n) => (
            <Citation
              key={n}
              n={n}
              linked={available.has(n)}
              active={active === n}
              onActivate={onActivate}
            />
          ))}
        </span>
      );
    });

  return (
    <div className={styles.answer}>
      {blocks.map((block, i) =>
        block.type === 'paragraph' ? (
          <p key={i}>{renderSegments(block.segments)}</p>
        ) : (
          <ul key={i}>
            {block.items.map((item, j) => (
              <li key={j}>{renderSegments(item)}</li>
            ))}
          </ul>
        ),
      )}
    </div>
  );
}

function Citation({
  n,
  linked,
  active,
  onActivate,
}: {
  n: number;
  linked: boolean;
  active: boolean;
  onActivate: (n: number | null) => void;
}) {
  const { t } = useI18n();
  if (!linked) return <span className={`${styles.cite} ${styles.unlinked}`}>{n}</span>;

  const onClick = (e: MouseEvent<HTMLAnchorElement>) => {
    e.preventDefault();
    onActivate(n);
    const target = document.getElementById(`source-${n}`);
    target?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    target?.focus({ preventScroll: true });
  };

  return (
    <a
      href={`#source-${n}`}
      className={`${styles.cite} ${active ? styles.citeActive : ''}`}
      aria-label={t.search.citationLabel(n)}
      onClick={onClick}
      onMouseEnter={() => onActivate(n)}
      onMouseLeave={() => onActivate(null)}
      onFocus={() => onActivate(n)}
      onBlur={() => onActivate(null)}
    >
      {n}
    </a>
  );
}
