import { useState } from 'react';
import { Link, NavLink, useMatch, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthProvider';
import { useDeleteSearch, useSearchHistory } from '../hooks/searches';
import { useI18n } from '../i18n/I18nProvider';
import { genericError } from '../lib/errors';
import { Brand } from './Brand';
import { LanguageSwitch } from './LanguageSwitch';
import { StatusDot } from './StatusBadge';
import { MenuIcon, PlusIcon, TrashIcon } from './icons';
import styles from './Sidebar.module.css';

export function Sidebar() {
  const { t, formatRelative } = useI18n();
  const { user, logout } = useAuth();
  const history = useSearchHistory();
  const remove = useDeleteSearch();
  const navigate = useNavigate();
  const match = useMatch('/search/:id');
  const currentId = match ? Number(match.params.id) : null;
  const [open, setOpen] = useState(false);

  const onDelete = (id: number) => {
    remove.mutate(id, {
      onSuccess: () => {
        if (id === currentId) navigate('/');
      },
    });
  };

  return (
    <aside className={styles.sidebar}>
      <div className={styles.top}>
        <Link to="/" className={styles.brandLink}>
          <Brand />
        </Link>
        <button
          type="button"
          className={styles.menuButton}
          aria-expanded={open}
          aria-controls="history-panel"
          onClick={() => setOpen((v) => !v)}
        >
          <MenuIcon />
          <span className="sr-only">{open ? t.sidebar.hideHistory : t.sidebar.showHistory}</span>
        </button>
      </div>

      <div id="history-panel" className={`${styles.panel} ${open ? styles.open : ''}`}>
        <Link to="/" className={styles.newSearch} onClick={() => setOpen(false)}>
          <PlusIcon />
          {t.sidebar.newSearch}
        </Link>

        <nav aria-labelledby="history-title" className={styles.history}>
          <h2 id="history-title" className={styles.label}>
            {t.sidebar.history}
          </h2>

          {history.isPending && (
            <ul className={styles.list} aria-hidden="true">
              {[0, 1, 2].map((i) => (
                <li key={i} className={styles.skeleton} />
              ))}
            </ul>
          )}

          {history.isError && <p className={styles.empty}>{t.sidebar.historyError}</p>}

          {history.data && history.data.length === 0 && (
            <p className={styles.empty}>{t.sidebar.historyEmpty}</p>
          )}

          {history.data && history.data.length > 0 && (
            <ul className={styles.list}>
              {history.data.map((item) => (
                <li key={item.id} className={styles.item}>
                  <NavLink
                    to={`/search/${item.id}`}
                    className={({ isActive }) => `${styles.link} ${isActive ? styles.active : ''}`}
                    onClick={() => setOpen(false)}
                  >
                    <span className={styles.query}>{item.query}</span>
                    <span className={styles.meta}>
                      <StatusDot status={item.status} />
                      <span className={styles.metaText}>
                        {t.status[item.status]} · {formatRelative(item.created_at)}
                      </span>
                    </span>
                  </NavLink>
                  {item.status !== 'pending' && (
                    <button
                      type="button"
                      className={styles.delete}
                      aria-label={t.sidebar.deleteSearch(item.query)}
                      title={t.sidebar.deleteSearch(item.query)}
                      disabled={remove.isPending && remove.variables === item.id}
                      onClick={() => onDelete(item.id)}
                    >
                      <TrashIcon size={14} />
                    </button>
                  )}
                </li>
              ))}
            </ul>
          )}
          {remove.isError && (
            <p role="alert" className={styles.deleteError}>
              {genericError(remove.error, t)}
            </p>
          )}
        </nav>

        <div className={styles.footer}>
          <LanguageSwitch />
          <div className={styles.account}>
            <span className={styles.username}>{user?.username ?? ' '}</span>
            <button type="button" className={styles.logout} onClick={logout}>
              {t.sidebar.logout}
            </button>
          </div>
        </div>
      </div>
    </aside>
  );
}
