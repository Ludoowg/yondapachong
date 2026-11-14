import { useEffect, useState } from 'react';
import { useI18n } from '../i18n/I18nProvider';
import styles from './PendingPanel.module.css';

const SLOW_AFTER_SECONDS = 4 * 60;

export function formatElapsed(totalSeconds: number): string {
  const s = Math.max(0, Math.floor(totalSeconds));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

export function useElapsedSeconds(since: string): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, []);
  return (now - new Date(since).getTime()) / 1000;
}

/**
 * The API only reports pending/done/failed, so the steps describe what runs;
 * they are not ticked off one by one.
 */
export function PendingPanel({ elapsed }: { elapsed: number }) {
  const { t } = useI18n();

  return (
    <div className={styles.panel}>
      <div className={styles.head}>
        <div className={styles.titleRow}>
          <span className={styles.title}>{t.search.loadingTitle}</span>
          <span className={styles.typical}>{t.search.loadingTypical}</span>
        </div>
        <div role="progressbar" aria-label={t.search.loadingTitle} className={styles.track}>
          <div className={styles.bar} />
        </div>
      </div>
      <ol className={styles.steps}>
        {t.search.loadingSteps.map((step, i) => (
          <li key={step.title} className={styles.step}>
            <span className={styles.stepNumber}>{String(i + 1).padStart(2, '0')}</span>
            <span>
              <span className={styles.stepTitle}>{step.title}</span>{' '}
              <span className={styles.stepText}>{step.text}</span>
            </span>
          </li>
        ))}
      </ol>
      <p className={styles.note}>
        {elapsed > SLOW_AFTER_SECONDS ? `${t.search.loadingSlow} ` : ''}
        {t.search.loadingLeave}
      </p>
    </div>
  );
}

export function AnswerSkeleton() {
  return (
    <div className={styles.skeleton} aria-hidden="true">
      {[92, 100, 84, 96, 60].map((w, i) => (
        <div key={i} className={styles.line} style={{ width: `${w}%` }} />
      ))}
    </div>
  );
}

export function SourcesSkeleton() {
  return (
    <div className={styles.sources} aria-hidden="true">
      {[0, 1, 2, 3].map((i) => (
        <div key={i} className={styles.sourceCard}>
          <div className={styles.line} style={{ width: '40%', height: 10 }} />
          <div className={styles.line} style={{ width: '90%', height: 12 }} />
          <div className={styles.line} style={{ width: '70%', height: 10 }} />
        </div>
      ))}
    </div>
  );
}
