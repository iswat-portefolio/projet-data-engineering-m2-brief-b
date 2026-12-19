from pathlib import Path

import logging
import hashlib
import json

from .config import LOG_DIR


def configurer_logger(nom, fichier_log):

    LOG_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    logger = logging.getLogger(nom)

    logger.setLevel(logging.INFO)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    file_handler = logging.FileHandler(
        LOG_DIR / fichier_log,
        encoding="utf-8"
    )

    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()

    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


def calculer_sha256(chemin):

    chemin = Path(chemin)

    if not chemin.is_file():

        raise FileNotFoundError(
            f"Fichier absent : {chemin}"
        )

    sha256 = hashlib.sha256()

    with chemin.open("rb") as fichier:

        for bloc in iter(
            lambda: fichier.read(1024 * 1024),
            b""
        ):

            sha256.update(bloc)

    return sha256.hexdigest()


def save_json_atomic(contenu, chemin):

    chemin = Path(chemin)

    chemin.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    temporaire = chemin.with_suffix(
        chemin.suffix + ".tmp"
    )

    with temporaire.open(
        "w",
        encoding="utf-8"
    ) as fichier:

        json.dump(
            contenu,
            fichier,
            ensure_ascii=False,
            indent=2
        )

    temporaire.replace(chemin)
