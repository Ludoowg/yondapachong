# Captures d'écran pour le README

Ce guide liste les visuels à produire pour le `README.md`. L'objectif n'est pas de montrer chaque service AWS, mais d'apporter quelques preuves concrètes : le produit fonctionne, le pipeline RAG est instrumenté, la CI/CD déploie réellement, et l'infrastructure tourne.

Les diagrammes d'architecture, du pipeline RAG et de la CI/CD sont déjà dans le README en Mermaid. GitHub les affiche directement, donc aucune image n'est nécessaire pour eux.

## Arborescence

```text
docs/
├── README_SCREENSHOTS.md
└── images/
    ├── rag-answer.png            indispensable
    ├── github-actions-run.png    indispensable
    ├── langfuse-trace.png        indispensable
    ├── demo.gif                  recommandée
    ├── search-pending.png        recommandée
    ├── cloudfront-behaviors.png  recommandée
    ├── ecs-service.png           recommandée
    ├── auth.png                  facultative
    ├── target-group-healthy.png  facultative
    ├── ecr-images.png            facultative
    └── cloudwatch-logs.png       facultative
```

## Avant de capturer

- Crée un compte de démonstration dédié, par exemple `demo` / `demo@yondapachong.com`. N'utilise jamais ton adresse personnelle dans une capture.
- Choisis une question générique et utile, en anglais, par exemple « How do early-stage SaaS founders find their first customers? ». La réponse doit contenir plusieurs citations.
- Navigateur en plein écran, zoom à 100 %, largeur d'environ 1440 px, sans extensions visibles ni onglets personnels. Exporte en PNG.
- Dans la console AWS, masque l'ID de compte en haut à droite et ton nom d'utilisateur IAM. L'ID de compte figure déjà dans le workflow public ; le masquer reste plus propre.
- Ne capture jamais l'onglet « Environment variables » ou « Secrets » d'une task definition, une valeur Secrets Manager, une clé Langfuse, OpenAI ou Apify, ni un token de session Reddit.

Une fois l'image ajoutée dans `docs/images/`, décommente la ligne correspondante dans le `README.md`. Les emplacements sont déjà prêts sous forme de commentaires HTML, pour qu'aucune image cassée ne s'affiche en attendant.

---

## Indispensables

### 1. `rag-answer.png` : réponse RAG complète

- **Où :** https://yondapachong.com, connecté avec le compte de démo, sur une recherche terminée (`/search/<id>`).
- **Ce qu'elle doit montrer :** la question, la réponse avec plusieurs marqueurs de citation, la liste des sources Reddit en dessous, et la barre latérale avec quelques recherches dans l'historique. Si la page est trop haute, cadre de façon à voir la fin de la réponse et le début des sources.
- **Pourquoi :** c'est la preuve immédiate que le produit fonctionne de bout en bout, et elle montre en une image la fonctionnalité qui différencie le projet : des réponses vérifiables.
- **Place dans le README :** tout en haut, juste sous les liens.
- **À masquer :** l'adresse e-mail du compte si elle apparaît. Les pseudonymes Reddit éventuellement visibles dans les sources sont publics, mais floute-les si tu préfères ne pas exposer de tiers.

### 2. `github-actions-run.png` : exécution réussie du pipeline

- **Où :** GitHub → dépôt `yondapachong` → onglet **Actions** → workflow « yondapachong CI/CD pipeline » → dernière exécution verte sur `main`.
- **Ce qu'elle doit montrer :** la page de résumé de l'exécution avec le graphe des cinq jobs en vert (`backend-quality`, `backend-test`, `frontend-test-build`, `docker-build`, `frontend-deploy`), leurs dépendances et la durée totale.
- **Pourquoi :** elle prouve que la chaîne qualité, tests, scan, déploiement existe et fonctionne réellement, pas seulement dans un fichier YAML. C'est la capture la plus parlante pour un poste DevOps ou Cloud.
- **Place dans le README :** section CI/CD, sous le tableau des jobs. Ajoute-la aussi juste sous le diagramme CI/CD si tu veux la rendre plus visible.
- **À masquer :** rien de sensible normalement. Vérifie que les logs dépliés n'affichent pas l'ID de distribution CloudFront ou d'autres identifiants si tu ouvres un job.

### 3. `langfuse-trace.png` : trace d'une recherche

- **Où :** Langfuse → ton projet → **Tracing** → **Traces** → ouvre une trace `run-search-pipeline` récente et terminée.
- **Ce qu'elle doit montrer :** l'arbre des étapes déplié, avec la durée de chacune : l'appel de l'agent, `validate-reddit-urls`, `collect-reddit-data`, les embeddings, `retrieve-context` avec `vector-search`, `rrf-fusion` et `reranking`, puis `generate-final-answer`. Si possible, le panneau de droite ouvert sur la génération avec le nombre de tokens.
- **Pourquoi :** c'est la preuve d'un pipeline RAG instrumenté et débogable, ce qui distingue nettement un projet d'AI Engineering d'une démo. Elle montre aussi la décomposition réelle du pipeline décrite dans le README.
- **Place dans le README :** section « Evaluation and observability », paragraphe « Tracing ».
- **À masquer :** clés du projet Langfuse si une page de paramètres est visible, `user_id` si tu ne veux pas l'exposer. Les e-mails sont déjà masqués par l'application avant l'envoi.

---

## Recommandées

### 4. `demo.gif` : démonstration courte

- **Où :** https://yondapachong.com, compte de démo.
- **Ce qu'elle doit montrer :** en 15 à 25 secondes, la saisie d'une question, l'état « en cours », puis la réponse finale. Coupe l'attente au montage : le pipeline prend plusieurs dizaines de secondes. Termine par un clic sur une citation qui fait défiler jusqu'à la source.
- **Pourquoi :** un recruteur comprend le produit en quelques secondes sans créer de compte.
- **Place dans le README :** section Demo.
- **Outils :** Kap ou l'enregistreur intégré de macOS (Cmd+Maj+5), puis conversion en GIF de moins de 10 Mo. Une vidéo MP4 déposée dans une issue ou une release GitHub fonctionne aussi.
- **À masquer :** comme pour `rag-answer.png`.

### 5. `search-pending.png` : recherche en cours

- **Où :** https://yondapachong.com, juste après avoir lancé une recherche.
- **Ce qu'elle doit montrer :** le panneau d'attente avec les étapes, et le badge « running » dans l'historique.
- **Pourquoi :** montre le traitement asynchrone et la gestion des états côté interface. Facultative si tu fais le GIF.
- **Place dans le README :** section Demo, dans le tableau des captures secondaires.
- **À masquer :** l'e-mail du compte.

### 6. `cloudfront-behaviors.png` : routage CloudFront

- **Où :** Console AWS → **CloudFront** → **Distributions** → ta distribution → onglet **Behaviors**.
- **Ce qu'elle doit montrer :** le comportement `/api/*` vers l'origine ALB et le comportement par défaut vers l'origine S3.
- **Pourquoi :** c'est la meilleure preuve visuelle de l'architecture décrite : un seul domaine, le frontend sur S3 et l'API derrière le load balancer. Plus utile qu'une simple vue de la liste des distributions.
- **Place dans le README :** section Architecture, sous le tableau des composants.
- **À masquer :** l'ID de compte. Le nom DNS de l'ALB peut être masqué : il n'apporte rien et permet de contourner CloudFront.

### 7. `ecs-service.png` : service ECS actif

- **Où :** Console AWS → **Amazon ECS** → **Clusters** → `yondapachong-cluster` → **Services** → `yondapachong-backend-service`, onglet **Tasks** (ou **Deployments**).
- **Ce qu'elle doit montrer :** la tâche en statut `Running`, la révision de task definition, et si possible le déploiement terminé (« Completed »). Dans l'onglet **Tasks**, la colonne de santé indique si la tâche est saine.
- **Pourquoi :** prouve que le backend tourne sur Fargate et que les déploiements de la CI aboutissent.
- **Place dans le README :** section Architecture, à côté de `cloudfront-behaviors.png`.
- **À masquer :** l'ID de compte, les adresses IP privées des tâches, les ARN complets si tu préfères. N'ouvre pas le détail des variables d'environnement.

---

## Facultatives

### 8. `auth.png` : page de connexion

- **Où :** https://yondapachong.com/auth, déconnecté.
- **Ce qu'elle doit montrer :** le formulaire et le texte de présentation à côté.
- **Pourquoi :** soigné visuellement, mais apporte peu de preuve technique. À garder seulement si le tableau des captures secondaires paraît vide.
- **À masquer :** ne remplis pas le formulaire avec de vraies données.

### 9. `target-group-healthy.png` : cible ALB saine

- **Où :** Console AWS → **EC2** → **Load Balancing** → **Target Groups** → le target group du backend → onglet **Targets**.
- **Ce qu'elle doit montrer :** la cible en `healthy`, et le chemin de health check `/` dans l'onglet **Health checks**.
- **Pourquoi :** complète la capture ECS. N'en garde qu'une des deux si le README devient chargé.
- **À masquer :** l'ID de compte, les adresses IP privées des cibles.

### 10. `ecr-images.png` : images versionnées

- **Où :** Console AWS → **Amazon ECR** → **Private registry** → **Repositories** → `yondapachong/backend` → **Images**.
- **Ce qu'elle doit montrer :** plusieurs images taguées avec des SHA Git, avec leurs dates.
- **Pourquoi :** illustre la traçabilité commit → image. Le README l'explique déjà en texte ; la capture est un plus, pas une nécessité.
- **À masquer :** l'ID de compte dans l'URI du registre.

### 11. `cloudwatch-logs.png` : logs du démarrage

- **Où :** Console AWS → **CloudWatch** → **Logs** → **Log groups** → le groupe du service ECS → le flux de la tâche en cours.
- **Ce qu'elle doit montrer :** les lignes de démarrage, notamment « Reranker model BAAI/bge-reranker-v2-m3 loaded on cpu in … seconds » et « Application startup complete ».
- **Pourquoi :** montre le préchargement du modèle au démarrage et l'accès aux logs en production.
- **À masquer :** adresses IP, en-têtes, identifiants de requête, et toute ligne contenant une donnée utilisateur.

---

## Captures déconseillées

- **RDS :** la page de l'instance montre surtout un endpoint, une taille et des paramètres. Peu de valeur pour un recruteur, et l'endpoint est une information à ne pas publier.
- **VPC Resource map :** utile seulement si elle est lisible et montre clairement les subnets publics et privés et la NAT Gateway. Sinon, le diagramme Mermaid du README suffit.
- **Secrets Manager, IAM :** rien à montrer sans risquer d'exposer des noms de secrets, des politiques ou des ARN. Le README décrit leur rôle en texte.
- **Une capture par service AWS :** le README deviendrait un inventaire de console au lieu d'une démonstration.
- **Diagrammes exportés en image :** ils sont déjà en Mermaid. Un export PNG ne serait utile que pour un CV ou un post LinkedIn.
