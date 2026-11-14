import styles from './Brand.module.css';

export function Brand({ inverted = false }: { inverted?: boolean }) {
  return (
    <span className={`${styles.brand} ${inverted ? styles.inverted : ''}`}>
      <span className={styles.mark} aria-hidden="true">
        <svg
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          strokeWidth="2.4"
          strokeLinecap="round"
        >
          <circle cx="11" cy="11" r="6" />
          <path d="M20 20l-4.2-4.2" />
        </svg>
      </span>
      <span className={styles.name}>yondapachong</span>
    </span>
  );
}
