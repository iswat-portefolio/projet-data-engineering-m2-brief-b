import json

import pytest

from src.ingestion import collect_hubeau as hb


@pytest.fixture
def environnement_test(tmp_path, monkeypatch):

    monkeypatch.setattr(
        hb,
        "ROOT",
        tmp_path
    )

    monkeypatch.setattr(
        hb,
        "BRONZE_DIR",
        tmp_path / "bronze"
    )

    monkeypatch.setattr(
        hb,
        "TAILLE_PAGE",
        2
    )

    monkeypatch.setattr(
        hb.time,
        "sleep",
        lambda secondes: None
    )

    return tmp_path


def test_interruption_reprise_idempotence(
    environnement_test,
    monkeypatch
):

    racine = environnement_test

    lien_page2 = (
        hb.API_URL.replace(
            "https://",
            "http://"
        )
        + "?page=2"
    )

    reponses = [
        {
            "count": 3,
            "data": [
                {"id": 1},
                {"id": 2}
            ],
            "next": lien_page2
        },
        {
            "count": 3,
            "data": [
                {"id": 3}
            ],
            "next": None
        }
    ]

    appels = []

    def faux_get(url, params=None):

        appels.append(url)

        return reponses.pop(0)

    monkeypatch.setattr(
        hb,
        "get_json_with_retry",
        faux_get
    )

    # Première exécution : panne volontaire

    with pytest.raises(
        RuntimeError,
        match="Panne simulée"
    ):

        hb.collecter_lot(
            "2025-01-01",
            "2025-01-07",
            panne_simulee=2,
            snapshot="test"
        )

    checkpoints = list(
        (racine / "checkpoints" / "test")
        .glob("*.json")
    )

    assert len(checkpoints) == 1

    etat = json.loads(
        checkpoints[0].read_text(
            encoding="utf-8"
        )
    )

    assert etat["page"] == 2

    assert etat["nombre_collecte"] == 2

    assert etat["complete"] is False

    # Deuxième exécution : reprise

    dossier = hb.collecter_lot(
        "2025-01-01",
        "2025-01-07",
        snapshot="test"
    )

    assert appels[1].startswith("https://")

    etat_final = json.loads(
        checkpoints[0].read_text(
            encoding="utf-8"
        )
    )

    assert etat_final["complete"] is True

    assert etat_final["nombre_collecte"] == 3

    assert len(
        list(dossier.glob("page_*.json"))
    ) == 2

    df = hb.charger_lot(dossier)

    assert len(df) == 3

    assert df["id"].tolist() == [1, 2, 3]

    # Troisième exécution : idempotence

    hb.collecter_lot(
        "2025-01-01",
        "2025-01-07",
        snapshot="test"
    )

    assert len(appels) == 2
