import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import type { ReactNode } from 'react';
import { en, type Messages } from './en';
import { fr } from './fr';

export type Locale = 'en' | 'fr';

const dictionaries: Record<Locale, Messages> = { en, fr };
const STORAGE_KEY = 'yp.locale';

function initialLocale(): Locale {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === 'en' || saved === 'fr') return saved;
  } catch {
    /* storage unavailable */
  }
  const browser = typeof navigator !== 'undefined' ? navigator.language : 'en';
  return browser.toLowerCase().startsWith('fr') ? 'fr' : 'en';
}

interface I18nValue {
  locale: Locale;
  t: Messages;
  setLocale: (locale: Locale) => void;
  formatRelative: (iso: string) => string;
  formatDate: (iso: string) => string;
}

const I18nContext = createContext<I18nValue | null>(null);

const UNITS: [Intl.RelativeTimeFormatUnit, number][] = [
  ['year', 365 * 24 * 3600],
  ['month', 30 * 24 * 3600],
  ['week', 7 * 24 * 3600],
  ['day', 24 * 3600],
  ['hour', 3600],
  ['minute', 60],
];

export function I18nProvider({
  children,
  locale: forced,
}: {
  children: ReactNode;
  locale?: Locale;
}) {
  const [locale, setLocaleState] = useState<Locale>(() => forced ?? initialLocale());

  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);

  const setLocale = useCallback((next: Locale) => {
    setLocaleState(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      /* ignore */
    }
  }, []);

  const value = useMemo<I18nValue>(() => {
    const rtf = new Intl.RelativeTimeFormat(locale, { numeric: 'auto' });
    const dtf = new Intl.DateTimeFormat(locale, { month: 'short', year: 'numeric' });
    return {
      locale,
      t: dictionaries[locale],
      setLocale,
      formatRelative: (iso) => {
        const seconds = (new Date(iso).getTime() - Date.now()) / 1000;
        for (const [unit, size] of UNITS) {
          if (Math.abs(seconds) >= size) return rtf.format(Math.round(seconds / size), unit);
        }
        return dictionaries[locale].justNow;
      },
      formatDate: (iso) => dtf.format(new Date(iso)),
    };
  }, [locale, setLocale]);

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18nValue {
  const value = useContext(I18nContext);
  if (!value) throw new Error('useI18n must be used inside <I18nProvider>');
  return value;
}
