#!/usr/bin/env python3
"""
Étape 3c — Évaluation du modèle : P / R / F1 global et par label.

Entrée : ./output/model-best  (ou --model)
         data/processed/dev.spacy
Sortie : report/metrics.md  +  affichage console

Usage:
    python src/eval_report.py --model ./output/model-best
"""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import spacy
from spacy.scorer import Scorer
from spacy.tokens import DocBin
from spacy.training import Example

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "data" / "processed" / "dev.spacy"
OUT = ROOT / "report" / "metrics.md"
LABELS = ("WEAPON", "MIL_UNIT", "MIL_ORG")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", type=Path, default=ROOT / "output" / "model-best")
    ap.add_argument("--dev", type=Path, default=DEV)
    ap.add_argument("--out", type=Path, default=OUT)
    args = ap.parse_args()

    nlp = spacy.load(args.model)
    db = DocBin().from_disk(args.dev)
    gold_docs = list(db.get_docs(nlp.vocab))

    examples = []
    for gold in gold_docs:
        pred = nlp(gold.text)
        examples.append(Example(pred, gold))

    scores = Scorer().score(examples)
    per_type = scores.get("ents_per_type", {})

    support = Counter(e.label_ for d in gold_docs for e in d.ents)
    predicted = Counter(ex.predicted.ents and e.label_
                        for ex in examples for e in ex.predicted.ents)

    lines = [
        "# Métriques du modèle NER (Étape 3c)",
        "",
        f"- Modèle évalué : `{args.model}`",
        f"- Jeu de dev : {len(gold_docs)} articles, {sum(support.values())} entités de référence",
        "",
        "## Scores globaux",
        "",
        "| Métrique | Valeur |",
        "|----------|--------|",
        f"| Precision | {scores['ents_p']:.3f} |",
        f"| Recall | {scores['ents_r']:.3f} |",
        f"| **F1** | **{scores['ents_f']:.3f}** |",
        "",
        "## Scores par label",
        "",
        "| Label | Precision | Recall | F1 | Entités dans le dev | Prédites |",
        "|-------|-----------|--------|----|---------------------|----------|",
    ]
    for label in LABELS:
        m = per_type.get(label, {"p": 0.0, "r": 0.0, "f": 0.0})
        lines.append(
            f"| {label} | {m['p']:.3f} | {m['r']:.3f} | {m['f']:.3f} "
            f"| {support[label]} | {predicted[label]} |"
        )

    lines += [
        "",
        "## Lecture des résultats",
        "",
        "Le support par label doit être lu **avec** le F1 : un label à faible support "
        "produit un score instable, où quelques entités déplacent le F1 de plusieurs points. "
        "MIL_UNIT est le label le plus rare du corpus TASS, ce qui justifie "
        "l'échantillonnage ciblé mis en place à l'étape 2 "
        "(`data/annotations/sample_units.jsonl`).",
        "",
        "## Oubli catastrophique",
        "",
        "Le modèle repart de `en_core_web_sm` (`source = \"en_core_web_sm\"` dans "
        "`config.cfg`). Comme les données d'entraînement ne contiennent que WEAPON, "
        "MIL_UNIT et MIL_ORG, le pipe NER ré-entraîné **perd les entités génériques** "
        "(PERSON, GPE, ORG…) : c'est de l'oubli catastrophique, attendu et assumé ici "
        "puisque seul notre schéma est exploité en aval. Deux contournements existent si "
        "les entités génériques sont nécessaires :",
        "",
        "1. **Rehearsal** — ajouter aux données d'entraînement les entités génériques "
        "prédites par le modèle de base sur les mêmes textes.",
        "2. **Pipe séparé** — conserver `en_core_web_sm` intact et ajouter un second "
        "composant NER dédié au schéma militaire.",
    ]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Global  P={scores['ents_p']:.3f}  R={scores['ents_r']:.3f}  F1={scores['ents_f']:.3f}")
    for label in LABELS:
        m = per_type.get(label, {"p": 0, "r": 0, "f": 0})
        print(f"  {label:9} P={m['p']:.3f} R={m['r']:.3f} F1={m['f']:.3f} "
              f"(support={support[label]})")
    print(f"-> {args.out}")


if __name__ == "__main__":
    main()
