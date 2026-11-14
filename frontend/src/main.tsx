import '@fontsource-variable/geist';
import '@fontsource-variable/geist-mono';
import './styles/global.css';

import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import { App } from './App';
import { AppProviders, createQueryClient } from './providers';

async function enableMocking() {
  if (import.meta.env.VITE_MOCK_API !== 'true') return;
  const { worker } = await import('./mocks/browser');
  await worker.start({ onUnhandledFrame: 'bypass' });
}

void enableMocking().then(() => {
  createRoot(document.getElementById('root')!).render(
    <StrictMode>
      <BrowserRouter>
        <AppProviders queryClient={createQueryClient()}>
          <App />
        </AppProviders>
      </BrowserRouter>
    </StrictMode>,
  );
});
