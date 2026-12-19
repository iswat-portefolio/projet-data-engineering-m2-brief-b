# projet-data-engineering-m2-brief-b

## Salimata Yasmine TRAORE — Collecte et ingestion des données

### Responsabilités

Conception et développement du module de collecte des données du projet AquaData.

### Travaux réalisés

- Exploration de l'API Hub'Eau et analyse de la structure des réponses JSON.
- Définition du périmètre géographique : département des Yvelines (78).
- Définition du périmètre temporel : années 2024 et 2025.
- Développement d'un mécanisme de pagination automatique.
- Gestion des erreurs HTTP et des nouvelles tentatives avec backoff exponentiel.
- Subdivision automatique des périodes volumineuses.
- Mise en place de checkpoints pour la reprise après interruption.
- Journalisation des événements et des erreurs.
- Développement du collecteur de fichiers CSV INSEE.
- Contrôle d'intégrité des fichiers par empreinte SHA-256.
- Industrialisation des fonctions du notebook en modules Python autonomes.
- Développement de 25 tests automatisés avec Pytest.
- Préparation de la mesure de couverture du code avec pytest-cov.

### Résultats techniques confirmés

- 373 071 résultats sanitaires annoncés lors de l'exploration initiale de Hub'Eau.
- 32 variables observées dans les échantillons.
- Collecte expérimentale de 831 résultats avec un taux de complétude de 100 %.
- Validation du mécanisme de retry, de sauvegarde des checkpoints et de reprise après interruption.
- Première exécution de la suite automatisée : 24 tests réussis sur 25.

### Technologies utilisées

Python, Pandas, Requests, JSON, CSV, Parquet, Logging, Pytest, pytest-cov, Git, GitHub et JupyterLab.

### Livrables

- Notebook d'exploration et de collecte.
- Scripts Python du module d'ingestion.
- Suite de tests automatisés.
- Rapports de collecte et de couverture disponibles.
- Métadonnées et contrôles de traçabilité.

### Utilisation de l'intelligence artificielle

ChatGPT a été utilisé pour accompagner la conception du collecteur, proposer des solutions techniques, identifier des risques et construire des scénarios de tests.

Les propositions ont été confrontées aux données réelles et aux résultats d'exécution afin d'identifier et de corriger les incompatibilités techniques.

### État de validation

La validation finale des volumes collectés, du référentiel INSEE et du rapport de couverture sera renseignée à partir des résultats effectifs de la campagne complète.
