import json

import pytest

from src.ingestion import collect_communes as cm

from src.ingestion.utils import calculer_sha256


@pytest.fixture
def source_csv(tmp_path):

    fichier = tmp_path / "communes.csv"

    fichier.write_text(
        "code_insee;commune;population\n"
        "78646;Versailles;85000\n"
        "01001;Exemple;500\n",
        encoding="utf-8"
    )

    return fichier


def test_fichier_absent(tmp_path):

    with pytest.raises(FileNotFoundError):

        cm.collecter_communes(
            tmp_path / "absent.csv"
        )


def test_fichier_vide(tmp_path):

    fichier = tmp_path / "vide.csv"

    fichier.touch()

    with pytest.raises(ValueError):

        cm.collecter_communes(fichier)


def test_lecture_csv(source_csv):

    df, encodage, separateur = (
        cm.lire_csv_robuste(source_csv)
    )

    assert len(df) == 2

    assert separateur == ";"

    assert "code_insee" in df.columns


def test_conservation_codes_insee(source_csv):

    df, _, _ = cm.lire_csv_robuste(
        source_csv
    )

    assert "01001" in df["code_insee"].tolist()


def test_collecte_integrite(
    source_csv,
    tmp_path,
    monkeypatch
):

    monkeypatch.setattr(
        cm,
        "COMMUNES_DIR",
        tmp_path / "bronze"
    )

    df, destination = cm.collecter_communes(
        source_csv
    )

    assert destination.exists()

    assert len(df) == 2

    assert (
        calculer_sha256(source_csv)
        == calculer_sha256(destination)
    )

    metadata = json.loads(
        (destination.parent / "metadata.json")
        .read_text(encoding="utf-8")
    )

    assert metadata["integrite_validee"] is True


def test_collecte_idempotente(
    source_csv,
    tmp_path,
    monkeypatch
):

    monkeypatch.setattr(
        cm,
        "COMMUNES_DIR",
        tmp_path / "bronze"
    )

    df1, destination1 = cm.collecter_communes(
        source_csv
    )

    df2, destination2 = cm.collecter_communes(
        source_csv
    )

    assert destination1 == destination2

    assert df1.equals(df2)

    assert len(
        list(
            (tmp_path / "bronze")
            .rglob("*.csv")
        )
    ) == 1
