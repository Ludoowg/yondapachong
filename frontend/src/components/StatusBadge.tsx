import type { SearchStatus } from '../api/types';
import { useI18n } from '../i18n/I18nProvider';
import styles from './StatusBadge.module.css';

export function StatusDot({ status }: { status: SearchStatus }) {
  return <span className={`${styles.dot} ${styles[status]}`} aria-hidden="true" />;
}

export function StatusBadge({ status }: { status: SearchStatus }) {
  const { t } = useI18n();
  return (
    <span className={`${styles.badge} ${styles[status]}`}>
      <StatusDot status={status} />
      {t.status[status]}
    </span>
  );
}
