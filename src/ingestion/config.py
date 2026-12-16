from pathlib import Path

# Racine du projet
ROOT = Path(__file__).resolve().parents[2]

# Configuration Hub'Eau
API_URL = (
    "https://hubeau.eaufrance.fr/api/v1/"
    "qualite_eau_potable/resultats_dis"
)

DEPARTEMENT = "78"

DATE_DEBUT = "2024-01-01"
DATE_FIN = "2025-12-31"

TAILLE_PAGE = 100
SEUIL_SUBDIVISION = 18000

TIMEOUT = 60
MAX_RETRIES = 3

SNAPSHOT = "yvelines_2024_2025_v1"

# Configuration des dossiers
INPUT_DIR = ROOT / "data" / "input"

BRONZE_DIR = ROOT / "data" / "bronze"
SILVER_DIR = ROOT / "data" / "silver"

HUBEAU_DIR = BRONZE_DIR / "hubeau" / SNAPSHOT
COMMUNES_DIR = BRONZE_DIR / "communes"

LOG_DIR = ROOT / "logs"

CHECKPOINT_DIR = ROOT / "checkpoints" / SNAPSHOT

REPORT_DIR = ROOT / "reports" / "ingestion"

PLAN_PATH = REPORT_DIR / f"plan_{SNAPSHOT}.json"

CONSOLIDATED_DIR = HUBEAU_DIR / "consolidated"

JSONL_PATH = (
    CONSOLIDATED_DIR /
    "analyses_hubeau_78_2024_2025.jsonl"
)

PARQUET_PATH = (
    CONSOLIDATED_DIR /
    "analyses_hubeau_78_2024_2025.parquet"
)

COMMUNES_PATH = (
    SILVER_DIR /
    "communes_yvelines_78.csv"
)


def initialiser_dossiers():

    for dossier in [
        INPUT_DIR,
        BRONZE_DIR,
        SILVER_DIR,
        HUBEAU_DIR,
        COMMUNES_DIR,
        LOG_DIR,
        CHECKPOINT_DIR,
        REPORT_DIR,
        CONSOLIDATED_DIR
    ]:

        dossier.mkdir(
            parents=True,
            exist_ok=True
        )
