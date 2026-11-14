import { render } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { App } from '../App';
import type { Locale } from '../i18n/I18nProvider';
import { AppProviders, createQueryClient } from '../providers';

export function renderApp({
  route = '/',
  locale = 'en',
  token,
}: { route?: string; locale?: Locale; token?: string } = {}) {
  if (token) localStorage.setItem('yp.token', token);
  const queryClient = createQueryClient();
  return render(
    <MemoryRouter initialEntries={[route]}>
      <AppProviders queryClient={queryClient} locale={locale}>
        <App />
      </AppProviders>
    </MemoryRouter>,
  );
}

export const DEMO_TOKEN = 'mock-token-1';
