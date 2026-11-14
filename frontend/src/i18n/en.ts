const plural = (n: number, one: string, many: string) => (n === 1 ? one : many);

export const en = {
  langName: 'English',
  langSwitchLabel: 'Language',
  justNow: 'just now',

  status: {
    pending: 'running',
    done: 'done',
    failed: 'failed',
  },

  auth: {
    pitchTitle: 'Answers from Reddit, with every source one click away.',
    pitchExampleLabel: 'example answer',
    pitchExample:
      'A landing page with real pricing gives a stronger signal than a waitlist on its own',
    pitchExampleSource: 'comment',
    pitchFeatures: ['live Reddit retrieval', 'hybrid search + reranking', 'cited answers'],
    signInTitle: 'Welcome back',
    signInSubtitle: 'Sign in to run searches and see your history.',
    registerTitle: 'Create your account',
    registerSubtitle: 'It takes a few seconds. You will be signed in right away.',
    tabSignIn: 'Sign in',
    tabRegister: 'Create account',
    email: 'Email',
    password: 'Password',
    username: 'Username',
    usernameHint: (min: number, max: number) => `${min} to ${max} characters`,
    passwordHint: (min: number) => `At least ${min} characters`,
    submitSignIn: 'Sign in',
    submitRegister: 'Create account',
    submitting: 'Please wait…',
    invalidCredentials: 'Email or password is incorrect.',
    usernameTaken: 'This username is already taken.',
    emailTaken: 'An account already exists for this email.',
    emailInvalid: 'Enter a valid email address.',
    usernameLength: (min: number, max: number) => `Use ${min} to ${max} characters.`,
    passwordLength: (min: number) => `Use at least ${min} characters.`,
    sessionExpired: 'Your session has expired. Please sign in again.',
  },

  sidebar: {
    newSearch: 'New search',
    history: 'History',
    historyEmpty: 'No searches yet. Your questions and their sourced answers will be listed here.',
    historyError: 'History could not be loaded.',
    logout: 'Log out',
    showHistory: 'Show history',
    hideHistory: 'Hide history',
    deleteSearch: (query: string) => `Delete “${query}”`,
  },

  home: {
    eyebrow: 'Reddit · live retrieval · cited answers',
    title: 'Ask a question. Get an answer built from real Reddit threads.',
    subtitle:
      'Each search collects fresh posts and comments, ranks the most relevant passages, and writes a summary where every claim links back to its source.',
    inputLabel: 'Ask a question',
    placeholder: 'What do developers think about…',
    compactPlaceholder: 'Ask Reddit a question…',
    submit: 'Search',
    helper: (min: number, max: number, perDay: number) =>
      `${min}–${max} characters · one search at a time · ${perDay} per 24 h`,
    examplesLabel: 'Try one of these',
    examples: [
      'How do SaaS founders validate an idea?',
      'Best self-hosted alternatives to Notion?',
      'Is a mechanical keyboard worth it for coding?',
    ],
    steps: [
      { title: 'Find', text: 'A web agent picks relevant Reddit searches.' },
      { title: 'Collect', text: 'Posts and comments are scraped live.' },
      { title: 'Rank', text: 'BM25 + semantic search, then a reranker.' },
      { title: 'Answer', text: 'An LLM writes a summary with citations.' },
    ],
  },

  search: {
    sourcesCited: (n: number) => `${n} ${plural(n, 'source', 'sources')} cited`,
    postsAnalysed: (n: number) => `${n} ${plural(n, 'post', 'posts')} analysed`,
    subreddits: (n: number) => `${n} ${plural(n, 'subreddit', 'subreddits')}`,
    sourcesTitle: 'Sources',
    fromReddit: 'from Reddit',
    openOnReddit: 'Open on Reddit',
    post: 'post',
    comment: 'comment',
    citationLabel: (n: number) => `Source ${n}`,
    noSources:
      'No source was cited: the collected threads did not contain enough information to answer.',
    loadingTitle: 'Searching Reddit and building your answer',
    loadingTypical: 'usually 1–3 min',
    elapsed: (time: string) => `${time} elapsed`,
    loadingLeave:
      'You can leave this page: the search keeps running and the result will appear in your history.',
    loadingSlow: 'This one is taking longer than usual. It is still running.',
    loadingSteps: [
      { title: 'Find threads', text: 'web agent picks Reddit searches' },
      { title: 'Collect', text: 'posts and comments via Apify' },
      { title: 'Index', text: 'chunking and embeddings' },
      { title: 'Retrieve', text: 'BM25 + semantic, fused' },
      { title: 'Rerank', text: 'cross-encoder keeps top 5' },
      { title: 'Answer', text: 'LLM writes with citations' },
    ],
    failedTitle: 'This search didn’t return an answer',
    failedNote: 'Failed searches still count toward the daily limit.',
    retry: 'Retry this question',
    edit: 'Edit question',
    delete: 'Delete',
    notFoundTitle: 'Search not found',
    notFoundText: 'It may have been deleted, or it belongs to another account.',
    backHome: 'Start a new search',
    loadError: 'This search could not be loaded.',
    tryAgain: 'Try again',
  },

  errors: {
    network: 'Cannot reach the server. Check that the API is running and try again.',
    generic: 'Something went wrong. Please try again.',
    alreadyRunning: 'A search is already running. Wait for it to finish.',
    viewRunning: 'View it',
    limitReached: (n: number) =>
      `Daily limit reached: you can run ${n} searches per 24 hours. Your history stays available.`,
    queryTooShort: (min: number) => `Use at least ${min} characters.`,
    queryTooLong: (max: number) => `Use at most ${max} characters.`,
    cannotDeletePending: 'A running search cannot be deleted.',
    pipelineGeneric: 'The search could not be completed. Please try again later.',
    pipelineNoUrl: 'No Reddit thread could be found for this question. Try rephrasing it.',
    pipelineInterrupted: 'This search was interrupted. Please try again.',
  },
};

export type Messages = typeof en;
