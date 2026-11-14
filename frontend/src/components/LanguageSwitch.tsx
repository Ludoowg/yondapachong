import { useI18n, type Locale } from '../i18n/I18nProvider';
import styles from './LanguageSwitch.module.css';

const LOCALES: { code: Locale; label: string }[] = [
  { code: 'en', label: 'EN' },
  { code: 'fr', label: 'FR' },
];

export function LanguageSwitch({ tone = 'default' }: { tone?: 'default' | 'dark' }) {
  const { locale, setLocale, t } = useI18n();
  return (
    <div
      role="group"
      aria-label={t.langSwitchLabel}
      className={`${styles.switch} ${tone === 'dark' ? styles.dark : ''}`}
    >
      {LOCALES.map(({ code, label }) => (
        <button
          key={code}
          type="button"
          lang={code}
          aria-pressed={locale === code}
          className={styles.option}
          onClick={() => setLocale(code)}
        >
          {label}
        </button>
      ))}
    </div>
  );
}
