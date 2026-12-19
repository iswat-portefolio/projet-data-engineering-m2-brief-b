import pandas as pd
import great_expectations as gx

# 1. Charger les données
df = pd.read_csv("signalements_nettoyes.csv")

# 2. Créer le contexte Great Expectations
context = gx.get_context(mode="ephemeral")

# 3. Connecter le DataFrame à Great Expectations
source = context.data_sources.add_pandas(
    name="signalements_source"
)

asset = source.add_dataframe_asset(
    name="signalements"
)

batch_definition = asset.add_batch_definition_whole_dataframe(
    "tous_les_signalements"
)

# 4. Définir les règles de qualité
suite = gx.ExpectationSuite(
    name="suite_qualite_signalements"
)

suite.add_expectation(
    gx.expectations.ExpectTableColumnsToMatchSet(
        column_set=[
            "signalement_id",
            "date",
            "code_insee",
            "commune",
            "motif_declare",
            "texte"
        ],
        exact_match=True
    )
)

suite.add_expectation(
    gx.expectations.ExpectColumnValuesToBeUnique(
        column="signalement_id"
    )
)

for colonne in [
    "signalement_id",
    "date",
    "code_insee",
    "commune",
    "motif_declare",
    "texte"
]:
    suite.add_expectation(
        gx.expectations.ExpectColumnValuesToNotBeNull(
            column=colonne
        )
    )

# 5. Enregistrer la suite de règles
suite = context.suites.add(suite)

# 6. Créer et lancer la validation
validation = gx.ValidationDefinition(
    name="validation_signalements",
    data=batch_definition,
    suite=suite
)

resultat = validation.run(
    batch_parameters={"dataframe": df}
)

# 7. Afficher le résultat
print(resultat.describe())
print("\nValidation réussie :", resultat.success)


# 8. Enregistrer le rapport de validation
import json

rapport = resultat.describe()

with open("rapport_qualite.json", "w", encoding="utf-8") as fichier:
    json.dump(rapport, fichier, indent=4, ensure_ascii=False, default=str)

print("\nRapport enregistré dans rapport_qualite.json")