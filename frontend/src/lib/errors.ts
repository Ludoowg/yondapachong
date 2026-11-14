import { ApiError, NETWORK_ERROR_STATUS } from '../api/client';
import { LIMITS } from '../api/endpoints';
import type { Messages } from '../i18n/en';

/**
 * The backend's messages are not shown as-is: we pick our own translated message
 * from the HTTP status, so the FR/EN switch covers errors too.
 */
export function searchSubmitError(
  err: unknown,
  t: Messages,
): { message: string; kind?: 'running' } {
  if (!(err instanceof ApiError)) return { message: t.errors.generic };
  switch (err.status) {
    case NETWORK_ERROR_STATUS:
      return { message: t.errors.network };
    case 409:
      return { message: t.errors.alreadyRunning, kind: 'running' };
    case 429:
      return { message: t.errors.limitReached(LIMITS.searchesPerDay) };
    case 422:
      return { message: t.errors.queryTooShort(LIMITS.queryMin) };
    case 401:
      return { message: t.auth.sessionExpired };
    default:
      return { message: t.errors.generic };
  }
}

export function genericError(err: unknown, t: Messages): string {
  if (err instanceof ApiError) {
    if (err.status === NETWORK_ERROR_STATUS) return t.errors.network;
    if (err.status === 401) return t.auth.sessionExpired;
    if (err.status === 409) return t.errors.cannotDeletePending;
  }
  return t.errors.generic;
}

/** The `error` field of a failed search holds one of three known backend messages. */
export function pipelineError(error: string | null, t: Messages): string {
  if (!error) return t.errors.pipelineGeneric;
  const e = error.toLowerCase();
  if (e.includes('no reddit url')) return t.errors.pipelineNoUrl;
  if (e.includes('interrupted')) return t.errors.pipelineInterrupted;
  if (e.includes('could not be completed')) return t.errors.pipelineGeneric;
  return error;
}

export type AuthField = 'email' | 'password' | 'username' | 'form';

export function authError(
  err: unknown,
  mode: 'login' | 'register',
  t: Messages,
): { field: AuthField; message: string } {
  if (!(err instanceof ApiError)) return { field: 'form', message: t.errors.generic };
  if (err.status === NETWORK_ERROR_STATUS) return { field: 'form', message: t.errors.network };
  if (err.status === 401) return { field: 'password', message: t.auth.invalidCredentials };
  if (err.status === 409 && typeof err.detail === 'string') {
    if (err.detail.toLowerCase().includes('username'))
      return { field: 'username', message: t.auth.usernameTaken };
    return { field: 'email', message: t.auth.emailTaken };
  }
  if (err.status === 422) {
    const loc = Array.isArray(err.detail) ? err.detail[0]?.loc : undefined;
    const field = loc?.[loc.length - 1];
    // The login form sends the email in a field named `username` (OAuth2 password flow).
    if (field === 'email' || (mode === 'login' && field === 'username')) {
      return { field: 'email', message: t.auth.emailInvalid };
    }
    if (field === 'username') {
      return { field, message: t.auth.usernameLength(LIMITS.usernameMin, LIMITS.usernameMax) };
    }
    if (field === 'password' && mode === 'register') {
      return { field, message: t.auth.passwordLength(LIMITS.passwordMin) };
    }
  }
  return { field: 'form', message: t.errors.generic };
}
