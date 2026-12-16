import json
import hashlib

import pytest

from src.ingestion.utils import (
    calculer_sha256,
    save_json_atomic
)


def test_sha256(tmp_path):

    fichier = tmp_path / "source.txt"

    fichier.write_bytes(b"AquaData")

    attendu = hashlib.sha256(
        b"AquaData"
    ).hexdigest()

    assert calculer_sha256(fichier) == attendu


def test_sha256_fichier_absent(tmp_path):

    fichier = tmp_path / "inexistant.txt"

    with pytest.raises(FileNotFoundError):

        calculer_sha256(fichier)


def test_sha256_contenu_modifie(tmp_path):

    fichier = tmp_path / "source.txt"

    fichier.write_bytes(b"version1")

    empreinte1 = calculer_sha256(fichier)

    fichier.write_bytes(b"version2")

    empreinte2 = calculer_sha256(fichier)

    assert empreinte1 != empreinte2


def test_sauvegarde_json(tmp_path):

    fichier = tmp_path / "rapport.json"

    donnees = {
        "projet": "AquaData",
        "statut": "SUCCES"
    }

    save_json_atomic(
        donnees,
        fichier
    )

    assert fichier.exists()

    contenu = json.loads(
        fichier.read_text(encoding="utf-8")
    )

    assert contenu == donnees


def test_absence_fichier_temporaire(tmp_path):

    fichier = tmp_path / "checkpoint.json"

    save_json_atomic(
        {"page": 3},
        fichier
    )

    temporaire = fichier.with_suffix(
        ".json.tmp"
    )

    assert fichier.exists()

    assert not temporaire.exists()


def test_actualisation_checkpoint(tmp_path):

    fichier = tmp_path / "checkpoint.json"

    save_json_atomic(
        {"page": 1},
        fichier
    )

    save_json_atomic(
        {"page": 3},
        fichier
    )

    contenu = json.loads(
        fichier.read_text(encoding="utf-8")
    )

    assert contenu["page"] == 3
