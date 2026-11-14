import { setupWorker } from 'msw/browser';
import { handlers } from './handlers';

// Demo account for `npm run dev:mock`: demo@example.com / password123
export const worker = setupWorker(...handlers);
