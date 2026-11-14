import { describe, expect, it } from 'vitest';
import { ApiError, NETWORK_ERROR_STATUS } from '../api/client';
import { en } from '../i18n/en';
import { fr } from '../i18n/fr';
import { authError, pipelineError, searchSubmitError } from './errors';

describe('searchSubmitError', () => {
  it('maps API statuses to translated messages', () => {
    expect(searchSubmitError(new ApiError(409, 'Une recherche est déjà en cours.'), en)).toEqual({
      message: en.errors.alreadyRunning,
      kind: 'running',
    });
    expect(searchSubmitError(new ApiError(429, 'limit'), fr).message).toBe(
      fr.errors.limitReached(10),
    );
    expect(searchSubmitError(new ApiError(NETWORK_ERROR_STATUS, null), en).message).toBe(
      en.errors.network,
    );
  });
});

describe('pipelineError', () => {
  it('translates the three known backend messages', () => {
    expect(pipelineError('No Reddit URL could be found for this search.', fr)).toBe(
      fr.errors.pipelineNoUrl,
    );
    expect(pipelineError('This search was interrupted. Please try again.', fr)).toBe(
      fr.errors.pipelineInterrupted,
    );
    expect(pipelineError('The search could not be completed. Please try again later.', fr)).toBe(
      fr.errors.pipelineGeneric,
    );
  });

  it('shows an unknown message as-is', () => {
    expect(pipelineError('Something new', en)).toBe('Something new');
  });
});

describe('authError', () => {
  it('points a 409 at the right field', () => {
    expect(authError(new ApiError(409, 'username bob already exists'), 'register', en).field).toBe(
      'username',
    );
    expect(
      authError(new ApiError(409, 'account with this email already exists'), 'register', en).field,
    ).toBe('email');
  });

  it('treats the login form `username` field as the email', () => {
    const err = new ApiError(422, [
      { loc: ['body', 'username'], msg: 'Field required', type: 'missing' },
    ]);
    expect(authError(err, 'login', en)).toEqual({ field: 'email', message: en.auth.emailInvalid });
  });
});
