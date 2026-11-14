import { useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { ApiError } from '../api/client';
import type { Search } from '../api/types';
import { Answer } from '../components/Answer';
import {
  AnswerSkeleton,
  PendingPanel,
  SourcesSkeleton,
  formatElapsed,
  useElapsedSeconds,
} from '../components/PendingPanel';
import { SearchForm } from '../components/SearchForm';
import { SourceList } from '../components/SourceList';
import { StatusBadge } from '../components/StatusBadge';
import { AlertIcon } from '../components/icons';
import { useCreateSearch, useDeleteSearch, useSearch, useSearchHistory } from '../hooks/searches';
import { useI18n } from '../i18n/I18nProvider';
import { genericError, pipelineError, searchSubmitError } from '../lib/errors';
import { buildSourceViews } from '../lib/sources';
import styles from './SearchPage.module.css';

export function SearchPage() {
  const { id: rawId } = useParams();
  const id = Number(rawId);
  const { t } = useI18n();
  const search = useSearch(id);
  const history = useSearchHistory();
  const anyRunning = Boolean(history.data?.some((s) => s.status === 'pending'));

  const notFound =
    !Number.isInteger(id) || (search.error instanceof ApiError && search.error.status === 404);

  return (
    <div className={styles.page}>
      <SearchForm key={id} variant="compact" locked={anyRunning} />

      {notFound ? (
        <Message title={t.search.notFoundTitle} text={t.search.notFoundText}>
          <Link to="/" className={styles.primaryLink}>
            {t.search.backHome}
          </Link>
        </Message>
      ) : search.isError && !search.data ? (
        <Message title={t.search.loadError} text={genericError(search.error, t)}>
          <button type="button" className={styles.primary} onClick={() => void search.refetch()}>
            {t.search.tryAgain}
          </button>
        </Message>
      ) : !search.data ? (
        <div className={styles.columns}>
          <div className={styles.article}>
            <AnswerSkeleton />
          </div>
          <div className={styles.rail}>
            <SourcesSkeleton />
          </div>
        </div>
      ) : (
        <SearchView search={search.data} />
      )}
    </div>
  );
}

function SearchView({ search }: { search: Search }) {
  const { t, formatRelative } = useI18n();
  const [active, setActive] = useState<number | null>(null);
  const sources = useMemo(() => buildSourceViews(search), [search]);
  const available = useMemo(() => new Set(sources.map((s) => s.n)), [sources]);

  return (
    <div className={styles.columns}>
      <article className={styles.article} aria-busy={search.status === 'pending'}>
        <header className={styles.header}>
          <h1 className={styles.question}>{search.query}</h1>
          <div className={styles.meta}>
            <StatusBadge status={search.status} />
            {search.status === 'pending' ? (
              <Elapsed since={search.created_at} />
            ) : (
              <>
                {search.status === 'done' && (
                  <>
                    <span>{t.search.sourcesCited(sources.length)}</span>
                    <span aria-hidden="true">·</span>
                    <span>{t.search.postsAnalysed(search.posts.length)}</span>
                    <span aria-hidden="true">·</span>
                    <span>{t.search.subreddits(search.subreddits.length)}</span>
                    <span aria-hidden="true">·</span>
                  </>
                )}
                <span>{formatRelative(search.created_at)}</span>
              </>
            )}
          </div>
        </header>

        {search.status === 'pending' && <PendingBody since={search.created_at} />}
        {search.status === 'failed' && <FailedPanel search={search} />}
        {search.status === 'done' && (
          <Answer
            response={search.response ?? ''}
            available={available}
            active={active}
            onActivate={setActive}
          />
        )}
      </article>

      {search.status !== 'failed' && (
        <div className={styles.rail}>
          {search.status === 'pending' ? (
            <SourcesSkeleton />
          ) : (
            <SourceList sources={sources} active={active} onActivate={setActive} />
          )}
        </div>
      )}
    </div>
  );
}

function Elapsed({ since }: { since: string }) {
  const { t } = useI18n();
  const seconds = useElapsedSeconds(since);
  return <span>{t.search.elapsed(formatElapsed(seconds))}</span>;
}

function PendingBody({ since }: { since: string }) {
  const seconds = useElapsedSeconds(since);
  return (
    <>
      <PendingPanel elapsed={seconds} />
      <AnswerSkeleton />
    </>
  );
}

function FailedPanel({ search }: { search: Search }) {
  const { t } = useI18n();
  const navigate = useNavigate();
  const retry = useCreateSearch();
  const remove = useDeleteSearch();
  const actionError = retry.error
    ? searchSubmitError(retry.error, t).message
    : remove.error
      ? genericError(remove.error, t)
      : null;

  return (
    <div role="alert" className={styles.failed}>
      <AlertIcon size={20} className={styles.failedIcon} />
      <div className={styles.failedBody}>
        <div className={styles.failedText}>
          <span className={styles.failedTitle}>{t.search.failedTitle}</span>
          <span>{pipelineError(search.error, t)}</span>
          <span className={styles.failedNote}>{t.search.failedNote}</span>
        </div>
        <div className={styles.actions}>
          <button
            type="button"
            className={styles.primary}
            disabled={retry.isPending}
            onClick={() => retry.mutate(search.query)}
          >
            {t.search.retry}
          </button>
          <button
            type="button"
            className={styles.secondary}
            onClick={() => navigate('/', { state: { query: search.query } })}
          >
            {t.search.edit}
          </button>
          <button
            type="button"
            className={styles.ghost}
            disabled={remove.isPending}
            onClick={() => remove.mutate(search.id, { onSuccess: () => navigate('/') })}
          >
            {t.search.delete}
          </button>
        </div>
        {actionError && <p className={styles.actionError}>{actionError}</p>}
      </div>
    </div>
  );
}

function Message({ title, text, children }: { title: string; text: string; children: ReactNode }) {
  return (
    <div className={styles.message}>
      <h1 className={styles.messageTitle}>{title}</h1>
      <p className={styles.messageText}>{text}</p>
      {children}
    </div>
  );
}
