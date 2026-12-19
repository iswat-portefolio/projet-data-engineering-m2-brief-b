from pathlib import Path
from datetime import datetime, timezone

import json
import csv
import shutil
import pandas as pd

from .config import COMMUNES_DIR

from .utils import (
    configurer_logger,
    calculer_sha256,
    save_json_atomic
)

logger = configurer_logger(
    "aquadata.ingestion.insee",
    "collecte_insee.log"
)

def lire_csv_robuste(chemin):

    """
    Lecture robuste d'un fichier CSV avec
    détection de l'encodage et du séparateur.
    """

    chemin = Path(chemin)

    if not chemin.is_file():
        raise FileNotFoundError(
            f"Fichier absent : {chemin}"
        )

    if chemin.stat().st_size == 0:
        raise ValueError("Le fichier est vide")

    encodages = [
        "utf-8-sig",
        "utf-8",
        "cp1252",
        "latin-1"
    ]

    erreurs = []

    for encodage in encodages:

        try:

            with chemin.open(
                "r",
                encoding=encodage
            ) as fichier:

                extrait = fichier.read(16384)

            dialecte = csv.Sniffer().sniff(
                extrait,
                delimiters=";,\t"
            )

            separateur = dialecte.delimiter

            df = pd.read_csv(
                chemin,
                sep=separateur,
                encoding=encodage,
                dtype=str,
                on_bad_lines="error"
            )

            if df.empty:

                raise ValueError(
                    "Le tableau est vide"
                )

            if df.shape[1] < 2:

                raise ValueError(
                    "Structure CSV invalide"
                )

            logger.info(
                "CSV lu | Encodage : %s | Separateur : %r",
                encodage,
                separateur
            )

            return df, encodage, separateur

        except (
            UnicodeError,
            csv.Error,
            pd.errors.ParserError,
            pd.errors.EmptyDataError,
            ValueError
        ) as erreur:

            erreurs.append(str(erreur))

            logger.warning(
                "Echec de lecture avec %s : %s",
                encodage,
                erreur
            )

    raise ValueError(
        f"Impossible de lire le CSV : {erreurs}"
    )


def collecter_communes(source_path):

    source_path = Path(source_path)

    logger.info(
        "DÉBUT | Collecte INSEE | %s",
        source_path.name
    )

    try:

        # 1. Vérification de l'existence

        if not source_path.is_file():

            raise FileNotFoundError(
                f"Fichier absent : {source_path}"
            )

        # 2. Vérification de la taille

        if source_path.stat().st_size == 0:

            raise ValueError(
                "Le fichier source est vide"
            )

        # 3. Calcul de l'empreinte

        empreinte = calculer_sha256(source_path)

        # 4. Détection du séparateur

        with source_path.open(
            "r",
            encoding="utf-8-sig"
        ) as fichier:

            extrait = fichier.read(8192)

        dialecte = csv.Sniffer().sniff(
            extrait,
            delimiters=";,\t"
        )

        separateur = dialecte.delimiter

        # 5. Lecture du fichier

        df = pd.read_csv(
            source_path,
            sep=separateur,
            encoding="utf-8-sig",
            dtype=str
        )

        if df.empty:

            raise ValueError(
                "Aucune donnée dans le fichier"
            )

        if len(df.columns) < 2:

            raise ValueError(
                "Structure CSV invalide"
            )

        # 6. Création du dossier Bronze

        destination_dir = (
            COMMUNES_DIR / empreinte[:12]
        )

        destination_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        destination = (
            destination_dir / source_path.name
        )

        # 7. Copie atomique ou réutilisation

        if destination.exists():

            if calculer_sha256(destination) != empreinte:

                raise RuntimeError(
                    "Le fichier Bronze est différent "
                    "du fichier source"
                )

            logger.info(
                "Fichier INSEE déjà collecté"
            )

        else:

            temporaire = destination.with_suffix(
                ".csv.tmp"
            )

            shutil.copy2(
                source_path,
                temporaire
            )

            if calculer_sha256(temporaire) != empreinte:

                raise RuntimeError(
                    "Erreur d'intégrité pendant la copie"
                )

            temporaire.replace(destination)

        # 8. Création des métadonnées

        empreinte_destination = calculer_sha256(destination)
        if empreinte_destination != empreinte:
            raise RuntimeError('Controle integrite echoue')

        metadata = {
            "integrite_validee": (empreinte_destination == empreinte),
            "source": "INSEE",
            "source_url": (
                "https://www.insee.fr/fr/"
                "statistiques/8680726"
            ),
            "millesime_population": 2023,
            "geographie": "2025-01-01",
            "fichier": source_path.name,
            "sha256": empreinte,
            "taille_octets": source_path.stat().st_size,
            "nombre_lignes": len(df),
            "nombre_colonnes": len(df.columns),
            "separateur": separateur,
            "date_collecte": datetime.now(
                timezone.utc
            ).isoformat(),
            "statut": "SUCCES"
        }

        save_json_atomic(
            metadata,
            destination_dir / "metadata.json"
        )

        logger.info(
            "SUCCÈS | INSEE | %s lignes | %s colonnes",
            len(df),
            len(df.columns)
        )

        return df, destination

    except Exception:

        logger.exception(
            "ÉCHEC | Collecte INSEE"
        )

        raise
