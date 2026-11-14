import type { Messages } from './en';

const plural = (n: number, one: string, many: string) => (n <= 1 ? one : many);

export const fr: Messages = {
  langName: 'Français',
  langSwitchLabel: 'Langue',
  justNow: 'à l’instant',

  status: {
    pending: 'en cours',
    done: 'terminée',
    failed: 'échouée',
  },

  auth: {
    pitchTitle: 'Des réponses tirées de Reddit, chaque source à portée de clic.',
    pitchExampleLabel: 'exemple de réponse',
    pitchExample:
      'Une landing page avec un vrai prix donne un signal plus fiable qu’une simple liste d’attente',
    pitchExampleSource: 'commentaire',
    pitchFeatures: [
      'recherche Reddit en direct',
      'recherche hybride + reranking',
      'réponses sourcées',
    ],
    signInTitle: 'Bon retour',
    signInSubtitle: 'Connecte-toi pour lancer des recherches et retrouver ton historique.',
    registerTitle: 'Crée ton compte',
    registerSubtitle: 'Quelques secondes suffisent. Tu seras connecté directement.',
    tabSignIn: 'Connexion',
    tabRegister: 'Inscription',
    email: 'Email',
    password: 'Mot de passe',
    username: 'Pseudo',
    usernameHint: (min: number, max: number) => `${min} à ${max} caractères`,
    passwordHint: (min: number) => `Au moins ${min} caractères`,
    submitSignIn: 'Se connecter',
    submitRegister: 'Créer le compte',
    submitting: 'Un instant…',
    invalidCredentials: 'Email ou mot de passe incorrect.',
    usernameTaken: 'Ce pseudo est déjà pris.',
    emailTaken: 'Un compte existe déjà avec cet email.',
    emailInvalid: 'Saisis une adresse email valide.',
    usernameLength: (min: number, max: number) => `Utilise entre ${min} et ${max} caractères.`,
    passwordLength: (min: number) => `Utilise au moins ${min} caractères.`,
    sessionExpired: 'Ta session a expiré. Reconnecte-toi.',
  },

  sidebar: {
    newSearch: 'Nouvelle recherche',
    history: 'Historique',
    historyEmpty:
      'Aucune recherche pour l’instant. Tes questions et leurs réponses sourcées apparaîtront ici.',
    historyError: 'Impossible de charger l’historique.',
    logout: 'Se déconnecter',
    showHistory: 'Afficher l’historique',
    hideHistory: 'Masquer l’historique',
    deleteSearch: (query: string) => `Supprimer « ${query} »`,
  },

  home: {
    eyebrow: 'Reddit · recherche en direct · réponses sourcées',
    title: 'Pose une question. Obtiens une réponse construite à partir de vrais fils Reddit.',
    subtitle:
      'Chaque recherche collecte des posts et commentaires récents, classe les passages les plus pertinents et rédige une synthèse où chaque affirmation renvoie à sa source.',
    inputLabel: 'Pose une question',
    placeholder: 'Que pensent les développeurs de…',
    compactPlaceholder: 'Pose une question à Reddit…',
    submit: 'Rechercher',
    helper: (min: number, max: number, perDay: number) =>
      `${min} à ${max} caractères · une recherche à la fois · ${perDay} par 24 h`,
    examplesLabel: 'Essaie par exemple',
    examples: [
      'Comment les fondateurs SaaS valident-ils une idée ?',
      'Quelles alternatives auto-hébergées à Notion ?',
      'Un clavier mécanique vaut-il le coup pour coder ?',
    ],
    steps: [
      { title: 'Trouver', text: 'Un agent web choisit des recherches Reddit pertinentes.' },
      { title: 'Collecter', text: 'Posts et commentaires sont récupérés en direct.' },
      { title: 'Classer', text: 'BM25 + recherche sémantique, puis un reranker.' },
      { title: 'Répondre', text: 'Un LLM rédige une synthèse avec citations.' },
    ],
  },

  search: {
    sourcesCited: (n: number) => `${n} ${plural(n, 'source citée', 'sources citées')}`,
    postsAnalysed: (n: number) => `${n} ${plural(n, 'post analysé', 'posts analysés')}`,
    subreddits: (n: number) => `${n} ${plural(n, 'subreddit', 'subreddits')}`,
    sourcesTitle: 'Sources',
    fromReddit: 'depuis Reddit',
    openOnReddit: 'Ouvrir sur Reddit',
    post: 'post',
    comment: 'commentaire',
    citationLabel: (n: number) => `Source ${n}`,
    noSources:
      'Aucune source citée : les fils collectés ne contenaient pas assez d’informations pour répondre.',
    loadingTitle: 'Recherche sur Reddit et rédaction de la réponse',
    loadingTypical: 'en général 1 à 3 min',
    elapsed: (time: string) => `${time} écoulées`,
    loadingLeave:
      'Tu peux quitter cette page : la recherche continue et le résultat apparaîtra dans ton historique.',
    loadingSlow: 'Celle-ci prend plus de temps que d’habitude. Elle est toujours en cours.',
    loadingSteps: [
      { title: 'Trouver les fils', text: 'un agent web choisit des recherches Reddit' },
      { title: 'Collecter', text: 'posts et commentaires via Apify' },
      { title: 'Indexer', text: 'découpage et embeddings' },
      { title: 'Retrouver', text: 'BM25 + sémantique, fusionnés' },
      { title: 'Reclasser', text: 'un cross-encoder garde le top 5' },
      { title: 'Répondre', text: 'le LLM rédige avec citations' },
    ],
    failedTitle: 'Cette recherche n’a pas abouti',
    failedNote: 'Les recherches échouées comptent quand même dans la limite quotidienne.',
    retry: 'Relancer cette question',
    edit: 'Modifier la question',
    delete: 'Supprimer',
    notFoundTitle: 'Recherche introuvable',
    notFoundText: 'Elle a peut-être été supprimée, ou elle appartient à un autre compte.',
    backHome: 'Lancer une nouvelle recherche',
    loadError: 'Impossible de charger cette recherche.',
    tryAgain: 'Réessayer',
  },

  errors: {
    network: 'Impossible de joindre le serveur. Vérifie que l’API tourne, puis réessaie.',
    generic: 'Une erreur est survenue. Réessaie.',
    alreadyRunning: 'Une recherche est déjà en cours. Attends qu’elle se termine.',
    viewRunning: 'La voir',
    limitReached: (n: number) =>
      `Limite atteinte : ${n} recherches par 24 heures. Ton historique reste accessible.`,
    queryTooShort: (min: number) => `Utilise au moins ${min} caractères.`,
    queryTooLong: (max: number) => `Utilise au plus ${max} caractères.`,
    cannotDeletePending: 'Une recherche en cours ne peut pas être supprimée.',
    pipelineGeneric: 'La recherche n’a pas pu aboutir. Réessaie plus tard.',
    pipelineNoUrl: 'Aucun fil Reddit trouvé pour cette question. Essaie de la reformuler.',
    pipelineInterrupted: 'Cette recherche a été interrompue. Relance-la.',
  },
};
