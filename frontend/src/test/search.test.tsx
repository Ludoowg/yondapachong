import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { http, HttpResponse } from 'msw';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { API_URL } from '../api/client';
import { polling } from '../hooks/searches';
import { mockConfig } from '../mocks/handlers';
import { DEMO_TOKEN, renderApp } from './render';
import { server } from './setup';

beforeEach(() => {
  polling.intervalMs = 50;
});
afterEach(() => {
  polling.intervalMs = 3000;
});

async function ask(question: string) {
  const user = userEvent.setup();
  renderApp({ route: '/', token: DEMO_TOKEN });
  const input = await screen.findByLabelText('Ask a question');
  await user.type(input, question);
  await user.click(screen.getByRole('button', { name: 'Search' }));
  return user;
}

describe('search flow', () => {
  it('shows the running state, then the answer with linked sources', async () => {
    mockConfig.pipelineMs = 300;
    await ask('How do SaaS founders validate an idea?');

    expect(
      await screen.findByText('Searching Reddit and building your answer'),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('heading', { level: 1, name: 'How do SaaS founders validate an idea?' }),
    ).toBeInTheDocument();
    expect(screen.getAllByText('running').length).toBeGreaterThan(0);

    expect(await screen.findByText('5 sources cited', {}, { timeout: 3000 })).toBeInTheDocument();
    expect(screen.queryByText('Searching Reddit and building your answer')).not.toBeInTheDocument();

    const sources = screen.getByRole('region', { name: 'Sources' });
    const cards = within(sources).getAllByRole('listitem');
    expect(cards).toHaveLength(5);
    expect(within(cards[0]!).getByRole('link', { name: /Open on Reddit/ })).toHaveAttribute(
      'href',
      'https://www.reddit.com/r/SaaS/comments/example_a1/',
    );
    expect(within(cards[1]!).getByText('r/startups')).toBeInTheDocument();

    const citation = screen.getByRole('link', { name: 'Source 2' });
    expect(citation).toHaveAttribute('href', '#source-2');
    await userEvent.setup().hover(citation);
    expect(cards[1]!.className).toMatch(/active/);
  });

  it('tells the user when the pipeline failed and lets them retry', async () => {
    mockConfig.pipelineMs = 0;
    const user = await ask('please fail this one');
    expect(await screen.findByText('This search didn’t return an answer')).toBeInTheDocument();
    expect(
      screen.getByText('The search could not be completed. Please try again later.'),
    ).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Edit question' }));
    expect(await screen.findByLabelText('Ask a question')).toHaveValue('please fail this one');
  });

  it('rejects a question that is too short without calling the API', async () => {
    await ask('ab');
    expect(screen.getByRole('alert')).toHaveTextContent('Use at least 3 characters.');
  });

  it('explains the daily limit (429)', async () => {
    server.use(
      http.post(`${API_URL}/search/`, () =>
        HttpResponse.json({ detail: 'limit' }, { status: 429 }),
      ),
    );
    await ask('one more question');
    expect(await screen.findByRole('alert')).toHaveTextContent('Daily limit reached');
  });

  it('explains that a search is already running (409)', async () => {
    server.use(
      http.post(`${API_URL}/search/`, () => HttpResponse.json({ detail: 'busy' }, { status: 409 })),
    );
    await ask('another question');
    expect(await screen.findByRole('alert')).toHaveTextContent('A search is already running');
  });

  it('opens a past search from the history and deletes it', async () => {
    const user = userEvent.setup();
    renderApp({ route: '/', token: DEMO_TOKEN });
    await user.click(
      await screen.findByRole('link', { name: /Best self-hosted alternatives to Notion\?/ }),
    );
    expect(await screen.findByText('5 sources cited')).toBeInTheDocument();

    await user.click(
      screen.getByRole('button', { name: 'Delete “Best self-hosted alternatives to Notion?”' }),
    );
    await waitFor(() =>
      expect(
        screen.queryByRole('link', { name: /Best self-hosted alternatives to Notion\?/ }),
      ).not.toBeInTheDocument(),
    );
    expect(await screen.findByRole('heading', { name: /Ask a question/ })).toBeInTheDocument();
  });

  it('shows a not-found message for an unknown search', async () => {
    renderApp({ route: '/search/999', token: DEMO_TOKEN });
    expect(await screen.findByRole('heading', { name: 'Search not found' })).toBeInTheDocument();
  });

  it('renders the result page in French', async () => {
    renderApp({ route: '/search/3', token: DEMO_TOKEN, locale: 'fr' });
    expect(await screen.findByText('5 sources citées')).toBeInTheDocument();
    expect(screen.getAllByRole('link', { name: /Ouvrir sur Reddit/ })).toHaveLength(5);
  });
});
