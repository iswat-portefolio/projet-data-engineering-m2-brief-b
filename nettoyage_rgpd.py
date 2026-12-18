
import csv
import re
import argparse
from pathlib import Path


# Colonnes contenant directement des données personnelles
COLONNES_PERSONNELLES = [
    "nom",
    "prenom",
    "telephone",
    "email",
    "adresse",
]


def nettoyer_texte(texte):
    """Supprime les informations personnelles détectables dans le texte libre."""

    if not texte:
        return ""

    # Supprimer les phrases contenant une adresse postale déclarée
    texte = re.sub(
        r"(?i)\s*Mon adresse\s*:\s*[^.!?\n]*[.!?]?",
        "",
        texte,
    )

        # Supprimer les phrases contenant une identité et un email
    texte = re.sub(
        r"(?i)\s*Je suis\s+[^,.!?]*[,;]?\s*"
        r"écrivez-moi\s+à\s+"
        r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\.?",
        "",
        texte,
    )

    # Supprimer les numéros de téléphone après une demande de rappel
    texte = re.sub(
        r"(?i)\s*Rappelez-moi\s+au\s+"
        r"[+()\d\s.-]{8,}",
        "",
        texte,
    )

    # Supprimer les adresses email restantes
    texte = re.sub(
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "",
        texte,
    )

    # Supprimer les numéros de téléphone français détectables
    texte = re.sub(
        r"(?<!\d)(?:\+33\s?|0)[1-9](?:[\s.-]?\d{2}){4}(?!\d)",
        "",
        texte,
    )

    # Supprimer les mentions d'une personne sous la forme « Mme Nom »
    texte = re.sub(
        r"(?i)\s*Ma voisine\s+Mme\s+[A-Za-zÀ-ÿ'-]+[^.!?\n]*[.!?]?",
        "",
        texte,
    )

    # Nettoyer les espaces et la ponctuation résiduelle
    texte = re.sub(r"\s+", " ", texte)
    texte = re.sub(r"\s+([,.!?])", r"\1", texte)

    return texte.strip()


def nettoyer_fichier(fichier_entree, fichier_sortie):

    with open(fichier_entree, "r", encoding="utf-8-sig", newline="") as f:
        lecteur = csv.DictReader(f)

        if not lecteur.fieldnames:
            raise ValueError("Le fichier CSV ne contient pas d'en-têtes.")

        colonnes_absentes = {"texte", *COLONNES_PERSONNELLES} - set(lecteur.fieldnames)
        if colonnes_absentes:
            raise ValueError(
                f"Colonnes attendues absentes : {sorted(colonnes_absentes)}"
            )

        colonnes_sortie = [
            colonne for colonne in lecteur.fieldnames
            if colonne not in COLONNES_PERSONNELLES
        ]

        lignes = list(lecteur)

    nombre_lignes = len(lignes)

    for ligne in lignes:
        ligne["texte"] = nettoyer_texte(ligne["texte"])

    with open(fichier_sortie, "w", encoding="utf-8", newline="") as f:
        redacteur = csv.DictWriter(f, fieldnames=colonnes_sortie)
        redacteur.writeheader()

        for ligne in lignes:
            redacteur.writerow({
                colonne: ligne[colonne]
                for colonne in colonnes_sortie
            })

    print(f"Nettoyage terminé : {nombre_lignes} signalements traités.")
    print(f"Fichier produit : {fichier_sortie}")
    print(f"Colonnes conservées : {', '.join(colonnes_sortie)}")
    print(f"Colonnes personnelles supprimées : {', '.join(COLONNES_PERSONNELLES)}")


if __name__ == "__main__":

    parser = argparse.ArgumentParser(
        description="Nettoyage RGPD des signalements d'usagers."
    )

    parser.add_argument(
        "--entree",
        default="signalements_usagers.csv",
        help="Fichier CSV brut."
    )

    parser.add_argument(
        "--sortie",
        default="signalements_nettoyes.csv",
        help="Fichier CSV nettoyé."
    )

    args = parser.parse_args()

    nettoyer_fichier(args.entree, args.sortie)
