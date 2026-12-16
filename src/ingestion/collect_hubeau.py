from pathlib import Path
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin, urlparse

import json
import time
import hashlib
import requests
import pandas as pd

from .config import *

from .utils import (
    configurer_logger,
    save_json_atomic
)

logger = configurer_logger(
    "aquadata.ingestion.hubeau",
    "collecte_hubeau.log"
)

session = requests.Session()

session.headers.update({
    "Accept": "application/json",
    "User-Agent": "AquaData-Pipeline-Etudiant/1.0"
})

def get_json_with_retry(
    url,
    params=None,
    max_retries=MAX_RETRIES,
    timeout=TIMEOUT
):
    """Interroge une API avec gestion des erreurs temporaires."""

    erreurs_temporaires = {
        429, 500, 502, 503, 504
    }

    for tentative in range(max_retries + 1):

        attente_serveur = 0

        try:

            response = session.get(
                url,
                params=params,
                timeout=timeout
            )

            response.raise_for_status()

            payload = response.json()

            if not isinstance(payload, dict):
                raise ValueError("Réponse JSON inattendue")

            if not isinstance(payload.get("data"), list):
                raise ValueError("Champ data invalide")

            if not isinstance(payload.get("count"), int):
                raise ValueError("Champ count invalide")

            logger.info(
                "HTTP %s | %s lignes récupérées",
                response.status_code,
                len(payload["data"])
            )

            return payload

        except requests.exceptions.HTTPError as erreur:

            status = erreur.response.status_code

            if status not in erreurs_temporaires:

                logger.error(
                    "Erreur HTTP non récupérable : %s",
                    status
                )

                raise

            raison = f"HTTP {status}"

            retry_after = erreur.response.headers.get(
                "Retry-After"
            )

            if retry_after:

                try:
                    attente_serveur = int(retry_after)

                except ValueError:
                    try:
                        date_reprise = parsedate_to_datetime(
                            retry_after
                        )

                        attente_serveur = max(
                            0,
                            (
                                date_reprise -
                                datetime.now(timezone.utc)
                            ).total_seconds()
                        )

                    except (ValueError, TypeError):
                        attente_serveur = 0

        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout
        ) as erreur:

            raison = type(erreur).__name__

        except ValueError:

            logger.exception(
                "Structure de réponse invalide"
            )

            raise

        if tentative == max_retries:

            logger.error(
                "Échec définitif après %s tentatives",
                max_retries + 1
            )

            raise RuntimeError(
                f"Collecte impossible : {raison}"
            )

        attente = max(
            2 ** (tentative + 1),
            attente_serveur
        )

        logger.warning(
            "%s | Retry %s/%s | Attente %.1f secondes",
            raison,
            tentative + 1,
            max_retries,
            attente
        )

        time.sleep(attente)


def compter_resultats(date_debut, date_fin):

    params = {
        "code_departement": DEPARTEMENT,
        "date_min_prelevement": date_debut,
        "date_max_prelevement": date_fin,
        "size": 1,
        "page": 1
    }

    payload = get_json_with_retry(
        API_URL,
        params=params
    )

    return payload["count"]


def planifier_lot(date_debut, date_fin):

    debut = pd.Timestamp(date_debut)
    fin = pd.Timestamp(date_fin)

    if debut > fin:
        raise ValueError("Période invalide")

    volume = compter_resultats(
        debut.strftime("%Y-%m-%d"),
        fin.strftime("%Y-%m-%d")
    )

    if volume <= SEUIL_SUBDIVISION:

        return [{
            "date_debut": debut.strftime("%Y-%m-%d"),
            "date_fin": fin.strftime("%Y-%m-%d"),
            "nombre_attendu": volume
        }]

    if debut == fin:

        raise RuntimeError(
            "Une journée dépasse le seuil. "
            "Un découpage géographique est nécessaire."
        )

    milieu = debut + timedelta(
        days=(fin - debut).days // 2
    )

    logger.warning(
        "Subdivision : %s - %s | %s résultats",
        date_debut,
        date_fin,
        volume
    )

    premiere_partie = planifier_lot(
        debut.strftime("%Y-%m-%d"),
        milieu.strftime("%Y-%m-%d")
    )

    deuxieme_partie = planifier_lot(
        (milieu + timedelta(days=1)).strftime("%Y-%m-%d"),
        fin.strftime("%Y-%m-%d")
    )

    return premiere_partie + deuxieme_partie


def collecter_lot(
    date_debut,
    date_fin,
    panne_simulee=None,
    snapshot=SNAPSHOT
):
    """
    Collecte les données Hub'Eau pour une période donnée.

    Fonctionnalités :
    - Pagination automatique
    - Gestion des erreurs HTTP
    - Sauvegarde des pages JSON
    - Checkpoint et reprise après interruption
    - Correction des liens HTTP vers HTTPS
    - Contrôle de complétude
    - Journalisation
    - Simulation d'une panne
    """

    # ==================================================
    # 1. CONFIGURATION DE LA REQUÊTE
    # ==================================================

    params = {
        "code_departement": DEPARTEMENT,
        "date_min_prelevement": date_debut,
        "date_max_prelevement": date_fin,
        "size": TAILLE_PAGE,
        "page": 1
    }

    config = {
        "url": API_URL,
        "params": params
    }

    empreinte = hashlib.sha256(
        json.dumps(
            config,
            sort_keys=True
        ).encode()
    ).hexdigest()[:12]

    lot_id = f"{date_debut}_{date_fin}_{empreinte}"

    # ==================================================
    # 2. CONFIGURATION DES CHEMINS
    # ==================================================

    dossier_lot = (
        BRONZE_DIR / "hubeau" / snapshot / lot_id
    )

    checkpoint_path = (
        ROOT / "checkpoints" /
        snapshot / f"{lot_id}.json"
    )

    dossier_lot.mkdir(
        parents=True,
        exist_ok=True
    )

    checkpoint_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # ==================================================
    # 3. CHARGEMENT OU CRÉATION DU CHECKPOINT
    # ==================================================

    if checkpoint_path.exists():

        state = json.loads(
            checkpoint_path.read_text(
                encoding="utf-8"
            )
        )

        if state["complete"]:

            logger.info(
                "Lot déjà terminé : %s",
                lot_id
            )

            return dossier_lot

        logger.info(
            "REPRISE | %s | Page %s",
            lot_id,
            state["page"]
        )

    else:

        state = {
            "config": config,
            "lot_id": lot_id,
            "page": 1,
            "next_url": API_URL,
            "premiere_requete": True,
            "nombre_collecte": 0,
            "nombre_attendu": None,
            "complete": False,
            "statut": "en_cours",
            "urls_traitees": [],
            "date_creation": datetime.now(
                timezone.utc
            ).isoformat()
        }

        save_json_atomic(
            state,
            checkpoint_path
        )

        logger.info(
            "DÉBUT | Lot %s",
            lot_id
        )

    # ==================================================
    # 4. DÉBUT DE LA COLLECTE PAGINÉE
    # ==================================================

    try:

        state["statut"] = "en_cours"
        state.pop("derniere_erreur", None)

        while not state["complete"]:

            page = state["page"]

            chemin_page = (
                dossier_lot /
                f"page_{page:05d}.json"
            )

            # ==========================================
            # 5. SIMULATION D'UNE INTERRUPTION
            # ==========================================

            if panne_simulee == page:

                logger.warning(
                    "Simulation d'une panne à la page %s",
                    page
                )

                raise RuntimeError(
                    f"Panne simulée à la page {page}"
                )

            # ==========================================
            # 6. RÉUTILISATION DES PAGES SAUVEGARDÉES
            # ==========================================

            if chemin_page.exists():

                payload = json.loads(
                    chemin_page.read_text(
                        encoding="utf-8"
                    )
                )

                logger.info(
                    "Page %s réutilisée",
                    page
                )

            else:

                payload = get_json_with_retry(
                    state["next_url"],
                    params=(
                        params
                        if state["premiere_requete"]
                        else None
                    )
                )

                save_json_atomic(
                    payload,
                    chemin_page
                )

                logger.info(
                    "Page %s sauvegardée",
                    page
                )

            # ==========================================
            # 7. VÉRIFICATION DE LA STRUCTURE
            # ==========================================

            if not isinstance(payload, dict):

                raise RuntimeError(
                    "Structure JSON invalide"
                )

            if not isinstance(
                payload.get("data"), list
            ):

                raise RuntimeError(
                    "Champ data absent ou invalide"
                )

            if not isinstance(
                payload.get("count"), int
            ):

                raise RuntimeError(
                    "Champ count absent ou invalide"
                )

            # ==========================================
            # 8. CONTRÔLE DU VOLUME ATTENDU
            # ==========================================

            nombre_attendu = state["nombre_attendu"]

            if nombre_attendu is None:

                nombre_attendu = payload["count"]

                if nombre_attendu > SEUIL_SUBDIVISION:

                    raise RuntimeError(
                        f"Lot trop volumineux : "
                        f"{nombre_attendu} résultats. "
                        "Subdivision nécessaire."
                    )

            if payload["count"] != nombre_attendu:

                raise RuntimeError(
                    "Le volume annoncé a changé "
                    "pendant la collecte."
                )

            nombre_lignes = len(payload["data"])

            prochain_total = (
                state["nombre_collecte"]
                + nombre_lignes
            )

            if prochain_total > nombre_attendu:

                raise RuntimeError(
                    "Nombre de lignes collectées "
                    "supérieur au total attendu."
                )

            # ==========================================
            # 9. RÉCUPÉRATION DU LIEN SUIVANT
            # ==========================================

            next_url = payload.get("next")

            # ==========================================
            # 10. CORRECTION ET VALIDATION DE L'URL
            # ==========================================

            if next_url:

                next_url = urljoin(
                    API_URL,
                    next_url
                )

                lien_initial = urlparse(API_URL)
                lien = urlparse(next_url)

                logger.debug(
                    "Lien de pagination reçu : %s",
                    next_url
                )

                # Correction HTTP vers HTTPS
                # uniquement pour la même API

                if (
                    lien.scheme == "http"
                    and lien.netloc == lien_initial.netloc
                    and lien.path.rstrip("/")
                    == lien_initial.path.rstrip("/")
                ):

                    next_url = lien._replace(
                        scheme="https"
                    ).geturl()

                    lien = urlparse(next_url)

                    logger.info(
                        "Lien de pagination converti "
                        "de HTTP vers HTTPS"
                    )

                # Vérification du protocole

                if lien.scheme != "https":

                    raise RuntimeError(
                        "Protocole non autorisé : "
                        f"{lien.scheme}"
                    )

                # Vérification du serveur

                if lien.netloc != lien_initial.netloc:

                    raise RuntimeError(
                        "Serveur de pagination inattendu : "
                        f"{lien.netloc}. "
                        f"Serveur attendu : "
                        f"{lien_initial.netloc}"
                    )

                # Vérification du chemin
                # Tolérance pour le slash final

                if (
                    lien.path.rstrip("/")
                    != lien_initial.path.rstrip("/")
                ):

                    raise RuntimeError(
                        "Chemin de pagination inattendu : "
                        f"{lien.path}. "
                        f"Chemin attendu : "
                        f"{lien_initial.path}"
                    )

                # Uniformisation du chemin

                next_url = lien._replace(
                    path=lien_initial.path,
                    fragment=""
                ).geturl()

                # Prévention des boucles de pagination

                if (
                    next_url == state["next_url"]
                    or next_url in state["urls_traitees"]
                ):

                    raise RuntimeError(
                        "Boucle de pagination détectée"
                    )

                if nombre_lignes == 0:

                    raise RuntimeError(
                        "Page vide alors qu'une page "
                        "suivante est annoncée."
                    )

            # ==========================================
            # 11. CONTRÔLE DE COMPLÉTUDE
            # ==========================================

            else:

                if prochain_total != nombre_attendu:

                    raise RuntimeError(
                        f"Collecte incomplète : "
                        f"{prochain_total}/"
                        f"{nombre_attendu} résultats."
                    )

            # ==========================================
            # 12. PRÉPARATION DU NOUVEAU CHECKPOINT
            # ==========================================

            nouvel_etat = {
                **state,
                "nombre_attendu": nombre_attendu,
                "nombre_collecte": prochain_total,
                "urls_traitees": (
                    state["urls_traitees"]
                    + [state["next_url"]]
                ),
                "date_mise_a_jour": datetime.now(
                    timezone.utc
                ).isoformat()
            }

            # ==========================================
            # 13. PRÉPARATION DE LA PAGE SUIVANTE
            # ==========================================

            if next_url:

                nouvel_etat["page"] = page + 1
                nouvel_etat["next_url"] = next_url
                nouvel_etat["premiere_requete"] = False
                nouvel_etat["statut"] = "en_cours"

            else:

                nouvel_etat["complete"] = True
                nouvel_etat["statut"] = "termine"
                nouvel_etat["next_url"] = None

                nouvel_etat["date_fin_collecte"] = (
                    datetime.now(
                        timezone.utc
                    ).isoformat()
                )

            # ==========================================
            # 14. SAUVEGARDE DU CHECKPOINT
            # ==========================================

            save_json_atomic(
                nouvel_etat,
                checkpoint_path
            )

            state = nouvel_etat

            logger.info(
                "%s | Page %s | %s lignes | Total %s/%s",
                lot_id,
                page,
                nombre_lignes,
                state["nombre_collecte"],
                state["nombre_attendu"]
            )

            if not state["complete"]:

                time.sleep(0.5)

        # ==============================================
        # 15. FIN DE LA COLLECTE
        # ==============================================

        logger.info(
            "SUCCÈS | %s | %s lignes collectées",
            lot_id,
            state["nombre_collecte"]
        )

        return dossier_lot

    # ==================================================
    # 16. GESTION DES ERREURS ET INTERRUPTIONS
    # ==================================================

    except (Exception, KeyboardInterrupt) as erreur:

        state["statut"] = "interrompu"

        state["derniere_erreur"] = str(erreur)

        state["date_mise_a_jour"] = (
            datetime.now(
                timezone.utc
            ).isoformat()
        )

        try:

            save_json_atomic(
                state,
                checkpoint_path
            )

        except Exception:

            logger.exception(
                "Impossible de sauvegarder "
                "le checkpoint après interruption"
            )

        logger.exception(
            "ÉCHEC | %s | Page %s | Erreur : %s",
            lot_id,
            state["page"],
            erreur
        )

        raise


def charger_lot(dossier_lot):

    lignes = []

    for fichier in sorted(
        Path(dossier_lot).glob("page_*.json")
    ):

        contenu = json.loads(
            fichier.read_text(
                encoding="utf-8"
            )
        )

        lignes.extend(contenu["data"])

    return pd.DataFrame(lignes)


def verifier_fichiers_lot(dossier_lot):

    dossier_lot = Path(dossier_lot)

    fichiers = sorted(
        dossier_lot.glob("page_*.json")
    )

    checkpoint_path = (
        ROOT / "checkpoints" /
        SNAPSHOT / f"{dossier_lot.name}.json"
    )

    etat = json.loads(
        checkpoint_path.read_text(
            encoding="utf-8"
        )
    )

    if not etat["complete"]:
        raise RuntimeError("Checkpoint incomplet")

    pages_attendues = [
        f"page_{i:05d}.json"
        for i in range(1, etat["page"] + 1)
    ]

    assert [f.name for f in fichiers] == pages_attendues, (
        "Pages manquantes ou supplémentaires"
    )

    nombre_lignes = 0

    for fichier in fichiers:

        contenu = json.loads(
            fichier.read_text(encoding="utf-8")
        )

        assert isinstance(contenu["data"], list)

        assert contenu["count"] == etat["nombre_attendu"]

        nombre_lignes += len(contenu["data"])

    assert nombre_lignes == etat["nombre_collecte"]
    assert nombre_lignes == etat["nombre_attendu"]

    return {
        "nombre_pages": len(fichiers),
        "nombre_collecte": nombre_lignes
    }


def executer_collecte_globale():

    plan = json.loads(
        PLAN_PATH.read_text(
            encoding="utf-8"
        )
    )

    rapport_global = []

    for numero, lot in enumerate(plan, start=1):

        debut = lot["date_debut"]
        fin = lot["date_fin"]
        attendu = lot["nombre_attendu"]

        logger.info(
            "LOT %s/%s | %s - %s | Attendu : %s",
            numero,
            len(plan),
            debut,
            fin,
            attendu
        )

        resultat = {
            "numero_lot": numero,
            "date_debut": debut,
            "date_fin": fin,
            "nombre_attendu": attendu,
            "nombre_collecte": None,
            "nombre_pages": None,
            "ecart": None,
            "statut": "EN_COURS",
            "erreur": None
        }

        try:

            dossier_lot = collecter_lot(
                date_debut=debut,
                date_fin=fin,
                snapshot=SNAPSHOT
            )

            verification = verifier_fichiers_lot(
                dossier_lot
            )

            collecte = verification["nombre_collecte"]

            resultat["nombre_collecte"] = collecte

            resultat["nombre_pages"] = (
                verification["nombre_pages"]
            )

            resultat["ecart"] = attendu - collecte

            if collecte != attendu:

                raise RuntimeError(
                    "Écart entre le plan et "
                    "les fichiers collectés"
                )

            resultat["statut"] = "SUCCES"

            logger.info(
                "LOT %s/%s TERMINÉ | %s lignes",
                numero,
                len(plan),
                collecte
            )

        except KeyboardInterrupt:

            resultat["statut"] = "INTERROMPU"
            resultat["erreur"] = "Interruption manuelle"

            rapport_global.append(resultat)

            save_json_atomic(
                rapport_global,
                REPORT_DIR / "rapport_collecte_global.json"
            )

            logger.warning(
                "Collecte globale interrompue"
            )

            raise

        except Exception as erreur:

            resultat["statut"] = "ECHEC"

            resultat["erreur"] = str(erreur)

            logger.exception(
                "Échec du lot %s",
                numero
            )

        rapport_global.append(resultat)

        # Sauvegarde du rapport après chaque lot

        save_json_atomic(
            rapport_global,
            REPORT_DIR / "rapport_collecte_global.json"
        )

        pd.DataFrame(
            rapport_global
        ).to_csv(
            REPORT_DIR / "rapport_collecte_global.csv",
            index=False,
            encoding="utf-8"
        )

    df_rapport = pd.DataFrame(
        rapport_global
    )

    return df_rapport


def consolider_hubeau():

    plan = json.loads(
        PLAN_PATH.read_text(encoding="utf-8")
    )

    total_attendu = sum(
        lot["nombre_attendu"]
        for lot in plan
    )

    total_lignes = 0

    temporaire = JSONL_PATH.with_suffix(".jsonl.tmp")

    with temporaire.open(
        "w", encoding="utf-8"
    ) as sortie:

        for lot in plan:

            dossier_lot = collecter_lot(
                date_debut=lot["date_debut"],
                date_fin=lot["date_fin"],
                snapshot=SNAPSHOT
            )

            verification = verifier_fichiers_lot(
                dossier_lot
            )

            if (
                verification["nombre_collecte"]
                != lot["nombre_attendu"]
            ):
                raise RuntimeError(
                    f"Volume incorrect : {dossier_lot.name}"
                )

            for fichier in sorted(
                dossier_lot.glob("page_*.json")
            ):

                contenu = json.loads(
                    fichier.read_text(encoding="utf-8")
                )

                for ligne in contenu["data"]:

                    sortie.write(
                        json.dumps(
                            ligne,
                            ensure_ascii=False
                        ) + "\n"
                    )

                    total_lignes += 1

    if total_lignes != total_attendu:
        raise RuntimeError(
            "Consolidation incomplète"
        )

    temporaire.replace(JSONL_PATH)

    logger.info(
        "Consolidation terminée : %s lignes",
        total_lignes
    )

    return JSONL_PATH
