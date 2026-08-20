# Split train / dev (Étape 3a)

- Split au niveau **article**, ratio dev = 20%, seed = 42
- Train : **119** articles — Dev : **30** articles
- Spans perdus à la conversion DocBin : train 0, dev 0

| Label | Train | Dev |
|-------|-------|-----|
| WEAPON | 156 | 51 |
| MIL_UNIT | 81 | 28 |
| MIL_ORG | 285 | 80 |
| **Total** | **522** | **159** |

> Le split se fait au niveau article et non au niveau phrase : un même article réparti entre train et dev provoquerait une fuite de données (mêmes formulations, mêmes entités) et surestimerait les scores.

> **Lecture des métriques** : avec un dev de cette taille, les F1 par label sont sensibles à quelques entités. Le nombre d'entités de dev par label ci-dessus doit être cité dans le rapport à côté des scores.
