from unittest.mock import Mock, patch

import pytest
import requests

from src.ingestion import collect_hubeau as hb


def creer_reponse(status, contenu=None):

    response = Mock()

    response.status_code = status
    response.headers = {}

    response.json.return_value = contenu

    if status >= 400:

        response.raise_for_status.side_effect = (
            requests.exceptions.HTTPError(
                f"HTTP {status}",
                response=response
            )
        )

    else:

        response.raise_for_status.return_value = None

    return response


def test_reponse_http_206():

    reponse = creer_reponse(
        206,
        {
            "count": 1,
            "data": [{"code_commune": "78646"}],
            "next": None
        }
    )

    with patch.object(
        hb.session,
        "get",
        return_value=reponse
    ):

        resultat = hb.get_json_with_retry(
            hb.API_URL
        )

    assert resultat["count"] == 1

    assert len(resultat["data"]) == 1


def test_retry_http_503():

    erreur = creer_reponse(503)

    succes = creer_reponse(
        206,
        {
            "count": 1,
            "data": [{"code_commune": "78646"}],
            "next": None
        }
    )

    with patch.object(
        hb.session,
        "get",
        side_effect=[erreur, succes]
    ) as mock_get:

        with patch.object(
            hb.time,
            "sleep"
        ) as mock_sleep:

            resultat = hb.get_json_with_retry(
                hb.API_URL
            )

    assert mock_get.call_count == 2

    mock_sleep.assert_called_once_with(2)

    assert resultat["count"] == 1


def test_erreur_http_400():

    erreur = creer_reponse(400)

    with patch.object(
        hb.session,
        "get",
        return_value=erreur
    ) as mock_get:

        with pytest.raises(
            requests.exceptions.HTTPError
        ):

            hb.get_json_with_retry(
                hb.API_URL
            )

    assert mock_get.call_count == 1


def test_retry_apres_timeout():

    succes = creer_reponse(
        200,
        {
            "count": 0,
            "data": [],
            "next": None
        }
    )

    with patch.object(
        hb.session,
        "get",
        side_effect=[
            requests.exceptions.Timeout(),
            succes
        ]
    ) as mock_get:

        with patch.object(hb.time, "sleep"):

            resultat = hb.get_json_with_retry(
                hb.API_URL
            )

    assert mock_get.call_count == 2

    assert resultat["count"] == 0


def test_json_invalide():

    reponse = creer_reponse(
        200,
        {"contenu_invalide": []}
    )

    with patch.object(
        hb.session,
        "get",
        return_value=reponse
    ):

        with pytest.raises(ValueError):

            hb.get_json_with_retry(
                hb.API_URL
            )


def test_subdivision_automatique():

    with patch.object(
        hb,
        "compter_resultats",
        side_effect=[19791, 7569, 12222]
    ):

        plan = hb.planifier_lot(
            "2024-05-01",
            "2024-05-31"
        )

    assert len(plan) == 2

    assert plan[0]["date_debut"] == "2024-05-01"

    assert plan[0]["date_fin"] == "2024-05-16"

    assert plan[1]["date_debut"] == "2024-05-17"

    assert plan[1]["date_fin"] == "2024-05-31"

    assert sum(
        lot["nombre_attendu"]
        for lot in plan
    ) == 19791
