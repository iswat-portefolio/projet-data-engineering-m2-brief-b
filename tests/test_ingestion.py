import json

import pytest
import pandas as pd

from src.ingestion import collect_hubeau as hb

from src.ingestion.utils import save_json_atomic


def test_couverture_temporelle():

    periodes = pd.period_range(
        start="2024-01",
        end="2025-12",
        freq="M"
    )

    dates = []

    for periode in periodes:

        dates.extend(
            pd.date_range(
                periode.start_time.normalize(),
                periode.end_time.normalize(),
                freq="D"
            )
        )

    assert len(dates) == 731

    assert len(set(dates)) == 731

    assert min(dates) == pd.Timestamp("2024-01-01")

    assert max(dates) == pd.Timestamp("2025-12-31")


@pytest.fixture
def lot_sauvegarde(tmp_path, monkeypatch):

    monkeypatch.setattr(
        hb,
        "ROOT",
        tmp_path
    )

    dossier = tmp_path / "lot_test"

    dossier.mkdir()

    save_json_atomic(
        {
            "count": 2,
            "data": [
                {"id": 1},
                {"id": 2}
            ],
            "next": None
        },
        dossier / "page_00001.json"
    )

    checkpoint = (
        tmp_path / "checkpoints" /
        hb.SNAPSHOT / "lot_test.json"
    )

    save_json_atomic(
        {
            "complete": True,
            "page": 1,
            "nombre_attendu": 2,
            "nombre_collecte": 2
        },
        checkpoint
    )

    return dossier


def test_completude_lot(lot_sauvegarde):

    resultat = hb.verifier_fichiers_lot(
        lot_sauvegarde
    )

    assert resultat["nombre_collecte"] == 2

    assert resultat["nombre_pages"] == 1


def test_detection_page_manquante(lot_sauvegarde):

    page = lot_sauvegarde / "page_00001.json"

    page.unlink()

    with pytest.raises(AssertionError):

        hb.verifier_fichiers_lot(
            lot_sauvegarde
        )


def test_jointure_sans_perte():

    analyses = pd.DataFrame({
        "code_commune": ["78646", "78646", "78001"],
        "resultat": [7.2, 7.5, 6.9]
    })

    communes = pd.DataFrame({
        "code_insee": ["78646", "78001"],
        "population": [85000, 1200]
    })

    resultat = analyses.merge(
        communes,
        left_on="code_commune",
        right_on="code_insee",
        how="left",
        validate="many_to_one",
        indicator=True
    )

    assert len(resultat) == len(analyses)

    assert (
        resultat["_merge"] == "both"
    ).all()


def test_detection_code_commune_duplique():

    analyses = pd.DataFrame({
        "code_commune": ["78646"]
    })

    communes = pd.DataFrame({
        "code_insee": ["78646", "78646"]
    })

    with pytest.raises(pd.errors.MergeError):

        analyses.merge(
            communes,
            left_on="code_commune",
            right_on="code_insee",
            validate="many_to_one"
        )
