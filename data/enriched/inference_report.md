# Inférence sur le corpus (Étape 4)

- Modèle : `output/model-best`
- Articles traités : **10100** (articles d'entraînement exclus : 149)
- Articles avec au moins une entité : **9410** (93 %)
- Mentions brutes détectées : 51447 — écartées comme bruit : 12

| Label | Entités (dédupliquées par article) | Valeurs canoniques distinctes |
|-------|-----------------------------------|-------------------------------|
| WEAPON | 10486 | 2284 |
| MIL_UNIT | 3982 | 1136 |
| MIL_ORG | 21457 | 3199 |

## Top 20 — WEAPON

| Entité | Articles |
|--------|----------|
| HIMARS | 394 |
| D-30 | 276 |
| D-20 | 222 |
| 2S1 Gvozdika | 192 |
| Msta-B | 185 |
| M777 | 165 |
| Kalibr | 135 |
| Kalashnikov | 127 |
| F-16 | 121 |
| F-15 | 116 |
| Su-35 | 112 |
| Iskander | 109 |
| Grad | 87 |
| A-10 | 87 |
| S-300 | 79 |
| Uragan | 78 |
| Tochka-U | 76 |
| Leopard 2 | 74 |
| M113 | 74 |
| MiG-29 | 72 |

## Top 20 — MIL_UNIT

| Entité | Articles |
|--------|----------|
| Battlegroup East | 334 |
| Battlegroup West | 321 |
| Battlegroup South | 314 |
| Battlegroup Center | 291 |
| Battlegroup North | 199 |
| Battlegroup Dnepr | 124 |
| Akhmat | 50 |
| Nagorno-Karabakh | 36 |
| 11th Moscow Conference | 34 |
| 72nd mechanized brigade | 27 |
| Kalashnikov Group | 21 |
| Russia-Belarus | 20 |
| 67th mechanized brigade | 17 |
| 24th mechanized brigade | 16 |
| Sarmat intercontinental ballistic | 16 |
| 128th territorial defense brigade | 16 |
| Center group of forces | 15 |
| 2nd Army Corps | 15 |
| Russia-Belarus Union State | 14 |
| 72nd Mechanized Brigade | 14 |

## Top 20 — MIL_ORG

| Entité | Articles |
|--------|----------|
| Russian Defense Ministry | 3852 |
| Ukrainian Armed Forces | 1702 |
| Russian Armed Forces | 1595 |
| NATO | 612 |
| Russian Aerospace Forces | 494 |
| National Defense Management Center | 431 |
| Russian Navy | 336 |
| CSTO | 297 |
| Rostec | 295 |
| Russian Center for Reconciliation of the Opposing Parties in Syria | 284 |
| Pacific Fleet | 251 |
| FSB | 246 |
| Northern Fleet | 210 |
| Russian General Staff | 195 |
| Rosoboronexport | 190 |
| Russian Joint Coordination Headquarters for Humanitarian Response | 177 |
| Russian Security Council | 173 |
| MLRS | 135 |
| Black Sea Fleet | 133 |
| Pentagon | 126 |

## Que constate-t-on ? (question posée par le cours)

À compléter après lecture des sorties. Points à traiter obligatoirement :

1. **Précision vs rappel** — le modèle est-il plus enclin à manquer des entités (rappel faible) ou à en inventer (précision faible) ? Comparer avec les scores de `report/metrics.md`.
2. **Erreurs de frontière** — spans tronqués ou débordants (`Kalibr missiles` au lieu de `Kalibr`).
3. **Confusions de labels** — MIL_UNIT vs MIL_ORG sur les gardes nationales, les flottes et les groupements.
4. **Généralisation** — le modèle reconnaît-il des systèmes d'armes absents du jeu d'entraînement ? C'est le test réel du transfer learning.
5. **Effet de la normalisation** — comparer le nombre de valeurs distinctes avant et après application de `config/aliases.json`.

Procédure : `python src/s2c_review.py` sur un échantillon de sorties, catégoriser 20 erreurs, reporter les proportions dans le rapport final.
