import argparse
import json
from pathlib import Path

import pandas as pd

from .config import (
    initialiser_dossiers,
    DATE_DEBUT,
    DATE_FIN,
    PLAN_PATH,
    SNAPSHOT,
    REPORT_DIR
)

from .utils import (
    configurer_logger,
    save_json_atomic
)

from .collect_hubeau import (
    planifier_lot,
    executer_collecte_globale,
    consolider_hubeau
)

from .collect_communes import (
    collecter_communes
)

logger = configurer_logger(
    "aquadata.ingestion.run",
    "run_ingestion.log"
)


def preparer_plan():

    if PLAN_PATH.exists():

        logger.info(
            "Réutilisation du plan existant"
        )

        return json.loads(
            PLAN_PATH.read_text(
                encoding="utf-8"
            )
        )

    plan = []

    periodes = pd.period_range(
        start=DATE_DEBUT,
        end=DATE_FIN,
        freq="M"
    )

    for periode in periodes:

        lots = planifier_lot(
            periode.start_time.strftime("%Y-%m-%d"),
            periode.end_time.strftime("%Y-%m-%d")
        )

        for lot in lots:

            lot["periode"] = str(periode)

            plan.append(lot)

    save_json_atomic(
        plan,
        PLAN_PATH
    )

    return plan


def run_hubeau():

    plan = preparer_plan()

    rapport = executer_collecte_globale()

    reussis = rapport[
        rapport["statut"] == "SUCCES"
    ]

    attendu = sum(
        lot["nombre_attendu"]
        for lot in plan
    )

    collecte = int(
        reussis["nombre_collecte"].sum()
    )

    if len(reussis) != len(plan):

        raise RuntimeError(
            "Certains lots ne sont pas validés"
        )

    if collecte != attendu:

        raise RuntimeError(
            "Collecte globale incomplète"
        )

    fichier = consolider_hubeau()

    logger.info(
        "HubEau terminé : %s",
        fichier
    )

    return fichier


def main():

    parser = argparse.ArgumentParser(
        description="Module ingestion AquaData"
    )

    parser.add_argument(
        "--source",
        choices=["hubeau", "insee", "all"],
        required=True
    )

    parser.add_argument(
        "--communes",
        type=Path,
        help="Chemin du fichier CSV INSEE"
    )

    args = parser.parse_args()

    if args.source in ["insee", "all"]:

        if args.communes is None:

            parser.error(
                "--communes est obligatoire "
                "pour la collecte INSEE"
            )

    initialiser_dossiers()

    if args.source in ["hubeau", "all"]:

        run_hubeau()

    if args.source in ["insee", "all"]:

        collecter_communes(
            args.communes
        )

    logger.info(
        "Ingestion terminée"
    )


if __name__ == "__main__":

    main()
