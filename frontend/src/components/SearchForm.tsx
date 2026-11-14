import { useId, useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { LIMITS } from '../api/endpoints';
import { useCreateSearch, useSearchHistory } from '../hooks/searches';
import { useI18n } from '../i18n/I18nProvider';
import { searchSubmitError } from '../lib/errors';
import { SearchIcon } from './icons';
import styles from './SearchForm.module.css';

interface Props {
  variant: 'hero' | 'compact';
  initialQuery?: string;
  /** Locks the field while one of the user's searches is running. */
  locked?: boolean;
  autoFocus?: boolean;
}

export function SearchForm({
  variant,
  initialQuery = '',
  locked = false,
  autoFocus = false,
}: Props) {
  const { t } = useI18n();
  const inputId = useId();
  const errorId = useId();
  const [query, setQuery] = useState(initialQuery);
  const [clientError, setClientError] = useState<string | null>(null);
  const create = useCreateSearch();
  const history = useSearchHistory();
  const running = history.data?.find((s) => s.status === 'pending');

  const submit = (value: string) => {
    const trimmed = value.trim();
    if (trimmed.length < LIMITS.queryMin) {
      setClientError(t.errors.queryTooShort(LIMITS.queryMin));
      return;
    }
    setClientError(null);
    create.mutate(trimmed);
  };

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    submit(query);
  };

  const serverError = create.error ? searchSubmitError(create.error, t) : null;
  const message = clientError ?? serverError?.message ?? null;
  const busy = create.isPending;
  const disabled = locked || busy;

  return (
    <form className={`${styles.form} ${styles[variant]}`} onSubmit={onSubmit} noValidate>
      <label htmlFor={inputId} className="sr-only">
        {t.home.inputLabel}
      </label>
      <div className={`${styles.field} ${message ? styles.invalid : ''}`}>
        <SearchIcon size={variant === 'hero' ? 20 : 16} className={styles.icon} />
        <input
          id={inputId}
          type="text"
          value={query}
          maxLength={LIMITS.queryMax}
          autoFocus={autoFocus}
          autoComplete="off"
          disabled={locked}
          placeholder={
            locked
              ? t.errors.alreadyRunning
              : variant === 'hero'
                ? t.home.placeholder
                : t.home.compactPlaceholder
          }
          aria-invalid={message ? true : undefined}
          aria-describedby={message ? errorId : undefined}
          onChange={(e) => {
            setQuery(e.target.value);
            if (clientError) setClientError(null);
            if (create.error) create.reset();
          }}
          className={styles.input}
        />
        {variant === 'compact' && (
          <span className={styles.counter} aria-hidden="true">
            {query.length}/{LIMITS.queryMax}
          </span>
        )}
        {variant === 'hero' && (
          <button type="submit" className={styles.submitHero} disabled={disabled}>
            {t.home.submit}
          </button>
        )}
      </div>
      {variant === 'compact' && (
        <button type="submit" className={styles.submitCompact} disabled={disabled}>
          {t.home.submit}
        </button>
      )}

      {variant === 'hero' && (
        <div className={styles.helper} aria-hidden="true">
          <span>{t.home.helper(LIMITS.queryMin, LIMITS.queryMax, LIMITS.searchesPerDay)}</span>
          <span>
            {query.length}/{LIMITS.queryMax}
          </span>
        </div>
      )}

      {message && (
        <p id={errorId} role="alert" className={styles.error}>
          {message}
          {serverError?.kind === 'running' && running && (
            <>
              {' '}
              <Link to={`/search/${running.id}`}>{t.errors.viewRunning}</Link>
            </>
          )}
        </p>
      )}

      {variant === 'hero' && (
        <div className={styles.examples}>
          <span className={styles.examplesLabel}>{t.home.examplesLabel}</span>
          <div className={styles.exampleList}>
            {t.home.examples.map((example) => (
              <button
                key={example}
                type="button"
                className={styles.example}
                disabled={disabled}
                onClick={() => {
                  setQuery(example);
                  submit(example);
                }}
              >
                {example}
              </button>
            ))}
          </div>
        </div>
      )}
    </form>
  );
}
