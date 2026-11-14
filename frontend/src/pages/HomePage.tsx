import { Link, useLocation } from 'react-router-dom';
import { SearchForm } from '../components/SearchForm';
import { useSearchHistory } from '../hooks/searches';
import { useI18n } from '../i18n/I18nProvider';
import styles from './HomePage.module.css';

export function HomePage() {
  const { t } = useI18n();
  const location = useLocation();
  const prefill = (location.state as { query?: string } | null)?.query ?? '';
  const history = useSearchHistory();
  const running = history.data?.find((s) => s.status === 'pending');

  return (
    <div className={styles.page}>
      <div className={styles.intro}>
        <span className={styles.eyebrow}>{t.home.eyebrow}</span>
        <h1 className={styles.title}>{t.home.title}</h1>
        <p className={styles.subtitle}>{t.home.subtitle}</p>
      </div>

      <SearchForm
        key={prefill}
        variant="hero"
        initialQuery={prefill}
        locked={Boolean(running)}
        autoFocus
      />

      {running && (
        <p className={styles.running} role="status">
          {t.errors.alreadyRunning} <Link to={`/search/${running.id}`}>{t.errors.viewRunning}</Link>
        </p>
      )}

      <ol className={styles.steps}>
        {t.home.steps.map((step, i) => (
          <li key={step.title} className={styles.step}>
            <span className={styles.stepNumber}>{String(i + 1).padStart(2, '0')}</span>
            <span className={styles.stepTitle}>{step.title}</span>
            <span className={styles.stepText}>{step.text}</span>
          </li>
        ))}
      </ol>
    </div>
  );
}
