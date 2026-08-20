# Métriques du modèle NER (Étape 3c)

- Modèle évalué : `output/model-best`
- Jeu de dev : 30 articles, 159 entités de référence

## Scores globaux

| Métrique | Valeur |
|----------|--------|
| Precision | 0.854 |
| Recall | 0.849 |
| **F1** | **0.852** |

## Scores par label

| Label | Precision | Recall | F1 | Entités dans le dev | Prédites |
|-------|-----------|--------|----|---------------------|----------|
| WEAPON | 0.841 | 0.725 | 0.779 | 51 | 44 |
| MIL_UNIT | 0.880 | 0.786 | 0.830 | 28 | 25 |
| MIL_ORG | 0.854 | 0.950 | 0.899 | 80 | 89 |

## Lecture des résultats

Le support par label doit être lu **avec** le F1 : un label à faible support produit un score instable, où quelques entités déplacent le F1 de plusieurs points. MIL_UNIT est le label le plus rare du corpus TASS, ce qui justifie l'échantillonnage ciblé mis en place à l'étape 2 (`data/annotations/sample_units.jsonl`).

## Oubli catastrophique

Le modèle repart de `en_core_web_sm` (`source = "en_core_web_sm"` dans `config.cfg`). Comme les données d'entraînement ne contiennent que WEAPON, MIL_UNIT et MIL_ORG, le pipe NER ré-entraîné **perd les entités génériques** (PERSON, GPE, ORG…) : c'est de l'oubli catastrophique, attendu et assumé ici puisque seul notre schéma est exploité en aval. Deux contournements existent si les entités génériques sont nécessaires :

1. **Rehearsal** — ajouter aux données d'entraînement les entités génériques prédites par le modèle de base sur les mêmes textes.
2. **Pipe séparé** — conserver `en_core_web_sm` intact et ajouter un second composant NER dédié au schéma militaire.
