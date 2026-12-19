# projet-data-engineering-m2-brief-b

# Contribution RGPD et contrôle qualité des données

## 1. Présentation

Cette partie du projet Data Engineering est consacrée à la protection des données personnelles des usagers et au contrôle de la qualité des données issues des signalements relatifs à la qualité de l'eau potable.

L'objectif est de préparer un jeu de données nettoyé, structuré et contrôlé, afin qu'il puisse être utilisé dans les prochaines étapes du pipeline de données.

## 2. Traitement RGPD

Le fichier `nettoyage_rgpd.py` réalise le nettoyage des données personnelles.

Les traitements effectués sont :

- Suppression des colonnes contenant des données personnelles directes : nom, prénom, téléphone, e-mail et adresse.
- Nettoyage des informations personnelles détectées dans les textes libres.
- Conservation des informations utiles à l'analyse des signalements.
- Préservation des identifiants techniques et des informations relatives aux communes.

Le fichier brut `signalements_usagers.csv` est exclu du suivi Git grâce au fichier `.gitignore`.

**Résultat :** le fichier `signalements_nettoyes.csv` contient 1 500 signalements et les six colonnes suivantes :

- `signalement_id`
- `date`
- `code_insee`
- `commune`
- `motif_declare`
- `texte`

## 3. Traitement des valeurs manquantes

L'analyse des données a identifié 150 valeurs manquantes dans la colonne `motif_declare`.

Ces valeurs ont été remplacées par la mention `Non renseigné`, sans supprimer les signalements concernés.

Les 1 500 lignes ont ainsi été conservées.

## 4. Contrôle qualité avec Great Expectations

Le fichier `controles_qualite.py` utilise Pandas et Great Expectations pour automatiser les contrôles qualité.

Les règles mises en place vérifient :

- La présence exacte des six colonnes attendues.
- L'unicité des identifiants `signalement_id`.
- L'absence de valeurs nulles dans les six colonnes.

La validation a été exécutée avec succès.

Le résultat est enregistré dans `rapport_qualite.json`.

## 5. Fichiers produits

| Fichier | Description |
|---|---|
| `generer_brief_B_signalements.py` | Génération des signalements fictifs |
| `nettoyage_rgpd.py` | Nettoyage des données personnelles |
| `signalements_nettoyes.csv` | Jeu de données nettoyé |
| `controles_qualite.py` | Contrôles automatisés avec Great Expectations |
| `rapport_qualite.json` | Rapport de validation |
| `.gitignore` | Exclusion du fichier brut |

## 6. Exécution

Installer les dépendances nécessaires :

```bash
python -m pip install pandas great_expectations Faker
```

Générer les données fictives :

```bash
python generer_brief_B_signalements.py --n 1500 --sortie signalements_usagers.csv
```

Nettoyer les données :

```bash
python nettoyage_rgpd.py
```

Exécuter les contrôles qualité :

```bash
python controles_qualite.py
```

Le rapport de validation est généré dans `rapport_qualite.json`.

## 7. Résultats

- 1 500 signalements traités.
- 5 colonnes contenant des identifiants directs supprimées.
- 150 motifs manquants remplacés par `Non renseigné`.
- 6 colonnes conservées.
- Validation Great Expectations réussie.

**Remarque :** le nettoyage des textes libres repose sur des règles de détection. Il constitue une première mesure de protection des données personnelles, mais ne garantit pas à lui seul une anonymisation complète ou une conformité RGPD intégrale.

## 8. Contribution

Travail réalisé sur la branche GitHub `eba/rgpd`.

Responsabilités : traitement RGPD des signalements, nettoyage des données personnelles et mise en place des contrôles qualité avec Great Expectations.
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
