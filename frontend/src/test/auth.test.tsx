import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { describe, expect, it } from 'vitest';
import { API_URL } from '../api/client';
import { DEMO_TOKEN, renderApp } from './render';
import { server } from './setup';

describe('authentication', () => {
  it('redirects to sign-in when there is no token', async () => {
    renderApp({ route: '/' });
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument();
  });

  it('shows an error on wrong credentials', async () => {
    const user = userEvent.setup();
    renderApp({ route: '/auth' });
    await user.type(screen.getByLabelText('Email'), 'demo@example.com');
    await user.type(screen.getByLabelText('Password'), 'wrong-password');
    await user.click(screen.getAllByRole('button', { name: 'Sign in' }).at(-1)!);
    expect(await screen.findByText('Email or password is incorrect.')).toBeInTheDocument();
  });

  it('signs in and lands on the search page with the history', async () => {
    const user = userEvent.setup();
    renderApp({ route: '/auth' });
    await user.type(screen.getByLabelText('Email'), 'demo@example.com');
    await user.type(screen.getByLabelText('Password'), 'password123');
    await user.click(screen.getAllByRole('button', { name: 'Sign in' }).at(-1)!);
    expect(await screen.findByRole('heading', { name: /Ask a question/ })).toBeInTheDocument();
    expect(await screen.findByText('Best self-hosted alternatives to Notion?')).toBeInTheDocument();
    expect(await screen.findByText('demo')).toBeInTheDocument();
  });

  it('creates an account and signs in right away', async () => {
    const user = userEvent.setup();
    renderApp({ route: '/auth' });
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    await user.type(screen.getByLabelText('Username'), 'newbie');
    await user.type(screen.getByLabelText('Email'), 'newbie@example.com');
    await user.type(screen.getByLabelText('Password'), 'password123');
    await user.click(screen.getAllByRole('button', { name: 'Create account' }).at(-1)!);
    expect(await screen.findByText('newbie')).toBeInTheDocument();
    expect(await screen.findByText(/No searches yet/)).toBeInTheDocument();
  });

  it('shows a taken username under the username field', async () => {
    const user = userEvent.setup();
    renderApp({ route: '/auth' });
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    await user.type(screen.getByLabelText('Username'), 'demo');
    await user.type(screen.getByLabelText('Email'), 'other@example.com');
    await user.type(screen.getByLabelText('Password'), 'password123');
    await user.click(screen.getAllByRole('button', { name: 'Create account' }).at(-1)!);
    expect(await screen.findByText('This username is already taken.')).toBeInTheDocument();
    expect(screen.getByLabelText('Username')).toHaveAttribute('aria-invalid', 'true');
  });

  it('validates the form before calling the API', async () => {
    const user = userEvent.setup();
    renderApp({ route: '/auth' });
    await user.click(screen.getByRole('button', { name: 'Create account' }));
    await user.type(screen.getByLabelText('Username'), 'ab');
    await user.type(screen.getByLabelText('Email'), 'not-an-email');
    await user.type(screen.getByLabelText('Password'), 'short');
    await user.click(screen.getAllByRole('button', { name: 'Create account' }).at(-1)!);
    expect(screen.getByText('Use 3 to 50 characters.')).toBeInTheDocument();
    expect(screen.getByText('Enter a valid email address.')).toBeInTheDocument();
    expect(screen.getByText('Use at least 8 characters.')).toBeInTheDocument();
  });

  it('signs the user out when the API answers 401', async () => {
    server.use(
      http.get(`${API_URL}/search/`, () =>
        HttpResponse.json({ detail: 'expired' }, { status: 401 }),
      ),
    );
    renderApp({ route: '/', token: DEMO_TOKEN });
    expect(
      await screen.findByText('Your session has expired. Please sign in again.'),
    ).toBeInTheDocument();
    expect(localStorage.getItem('yp.token')).toBeNull();
  });

  it('switches the interface to French', async () => {
    const user = userEvent.setup();
    renderApp({ route: '/auth' });
    await user.click(screen.getByRole('button', { name: 'FR' }));
    expect(screen.getByRole('heading', { name: 'Bon retour' })).toBeInTheDocument();
    expect(document.documentElement.lang).toBe('fr');
    expect(localStorage.getItem('yp.locale')).toBe('fr');
  });
});
