import { useId, useState } from 'react';
import type { FormEvent } from 'react';
import { LIMITS } from '../api/endpoints';
import { useAuth } from '../auth/AuthProvider';
import { Brand } from '../components/Brand';
import { LanguageSwitch } from '../components/LanguageSwitch';
import { useI18n } from '../i18n/I18nProvider';
import { authError, type AuthField } from '../lib/errors';
import styles from './AuthPage.module.css';

type Mode = 'login' | 'register';
type FieldErrors = Partial<Record<AuthField, string>>;

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export function AuthPage() {
  const { t } = useI18n();
  const { login, register, sessionExpired } = useAuth();
  const [mode, setMode] = useState<Mode>('login');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState<FieldErrors>({});
  const [submitting, setSubmitting] = useState(false);
  const ids = { username: useId(), email: useId(), password: useId(), form: useId() };

  const validate = (): FieldErrors => {
    const next: FieldErrors = {};
    if (!EMAIL_RE.test(email.trim())) next.email = t.auth.emailInvalid;
    if (mode === 'register') {
      const u = username.trim();
      if (u.length < LIMITS.usernameMin || u.length > LIMITS.usernameMax) {
        next.username = t.auth.usernameLength(LIMITS.usernameMin, LIMITS.usernameMax);
      }
      if (password.length < LIMITS.passwordMin)
        next.password = t.auth.passwordLength(LIMITS.passwordMin);
    } else if (!password) {
      next.password = t.auth.invalidCredentials;
    }
    return next;
  };

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const found = validate();
    setErrors(found);
    if (Object.keys(found).length > 0) return;

    setSubmitting(true);
    try {
      if (mode === 'login') await login({ email: email.trim(), password });
      else await register({ username: username.trim(), email: email.trim(), password });
      // On success the token changes and <RedirectIfAuthed> navigates away.
    } catch (err) {
      const { field, message } = authError(err, mode, t);
      setErrors({ [field]: message });
      setSubmitting(false);
    }
  };

  const switchMode = (next: Mode) => {
    setMode(next);
    setErrors({});
  };

  const fieldProps = (field: Exclude<AuthField, 'form'>, hint?: string) => ({
    id: ids[field],
    'aria-invalid': errors[field] ? true : undefined,
    'aria-describedby': errors[field] || hint ? `${ids[field]}-msg` : undefined,
    className: `${styles.input} ${errors[field] ? styles.inputInvalid : ''}`,
  });

  const message = (field: Exclude<AuthField, 'form'>, hint?: string) =>
    errors[field] ? (
      <span id={`${ids[field]}-msg`} className={styles.fieldError}>
        {errors[field]}
      </span>
    ) : hint ? (
      <span id={`${ids[field]}-msg`} className={styles.hint}>
        {hint}
      </span>
    ) : null;

  return (
    <div className={styles.page}>
      <section className={styles.pitch}>
        <Brand inverted />
        <div className={styles.pitchBody}>
          <p className={styles.pitchTitle}>{t.auth.pitchTitle}</p>
          <div className={styles.example} aria-hidden="true">
            <span className={styles.exampleLabel}>{t.auth.pitchExampleLabel}</span>
            <p className={styles.exampleText}>
              {t.auth.pitchExample} <span className={styles.exampleCite}>2</span>
            </p>
            <div className={styles.exampleSource}>
              <span className={styles.exampleNumber}>2</span>
              <span className={styles.exampleSub}>r/startups</span>
              <span>· {t.auth.pitchExampleSource}</span>
            </div>
          </div>
        </div>
        <ul className={styles.features}>
          {t.auth.pitchFeatures.map((f) => (
            <li key={f}>{f}</li>
          ))}
        </ul>
      </section>

      <section className={styles.formSide}>
        <div className={styles.lang}>
          <LanguageSwitch />
        </div>
        <div className={styles.card}>
          <div className={styles.heading}>
            <h1 className={styles.title}>
              {mode === 'login' ? t.auth.signInTitle : t.auth.registerTitle}
            </h1>
            <p className={styles.subtitle}>
              {mode === 'login' ? t.auth.signInSubtitle : t.auth.registerSubtitle}
            </p>
          </div>

          {sessionExpired && (
            <p role="status" className={styles.notice}>
              {t.auth.sessionExpired}
            </p>
          )}

          <div
            className={styles.tabs}
            role="group"
            aria-label={`${t.auth.tabSignIn} / ${t.auth.tabRegister}`}
          >
            <button
              type="button"
              aria-pressed={mode === 'login'}
              className={styles.tab}
              onClick={() => switchMode('login')}
            >
              {t.auth.tabSignIn}
            </button>
            <button
              type="button"
              aria-pressed={mode === 'register'}
              className={styles.tab}
              onClick={() => switchMode('register')}
            >
              {t.auth.tabRegister}
            </button>
          </div>

          <form
            className={styles.form}
            onSubmit={onSubmit}
            noValidate
            aria-describedby={errors.form ? ids.form : undefined}
          >
            {mode === 'register' && (
              <div className={styles.field}>
                <label htmlFor={ids.username} className={styles.label}>
                  {t.auth.username}
                </label>
                <input
                  {...fieldProps('username', 'hint')}
                  type="text"
                  autoComplete="username"
                  value={username}
                  maxLength={LIMITS.usernameMax}
                  onChange={(e) => setUsername(e.target.value)}
                />
                {message('username', t.auth.usernameHint(LIMITS.usernameMin, LIMITS.usernameMax))}
              </div>
            )}

            <div className={styles.field}>
              <label htmlFor={ids.email} className={styles.label}>
                {t.auth.email}
              </label>
              <input
                {...fieldProps('email')}
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
              {message('email')}
            </div>

            <div className={styles.field}>
              <label htmlFor={ids.password} className={styles.label}>
                {t.auth.password}
              </label>
              <input
                {...fieldProps('password', mode === 'register' ? 'hint' : undefined)}
                type="password"
                autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                value={password}
                maxLength={LIMITS.passwordMax}
                onChange={(e) => setPassword(e.target.value)}
              />
              {message(
                'password',
                mode === 'register' ? t.auth.passwordHint(LIMITS.passwordMin) : undefined,
              )}
            </div>

            {errors.form && (
              <p id={ids.form} role="alert" className={styles.formError}>
                {errors.form}
              </p>
            )}

            <button type="submit" className={styles.submit} disabled={submitting}>
              {submitting
                ? t.auth.submitting
                : mode === 'login'
                  ? t.auth.submitSignIn
                  : t.auth.submitRegister}
            </button>
          </form>
        </div>
      </section>
    </div>
  );
}
