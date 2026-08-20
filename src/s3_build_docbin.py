#!/usr/bin/env python3
"""
Étape 3a — Split train/dev + conversion au format binaire spaCy (DocBin).

Entrée : data/annotations/annotations.json   (format spaCy)
Sortie : data/processed/train.spacy
         data/processed/dev.spacy
         data/processed/split_report.md

Le split se fait au niveau ARTICLE (jamais au niveau phrase) : deux passages
du même article dans train et dev créeraient une fuite et gonflerait
artificiellement les scores.

Usage:
    python src/s3_build_docbin.py --dev-ratio 0.2 --seed 42
"""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

import spacy
from spacy.tokens import DocBin

ROOT = Path(__file__).resolve().parents[1]
ANN = ROOT / "data" / "annotations" / "annotations.json"
OUTDIR = ROOT / "data" / "processed"
LABELS = ("WEAPON", "MIL_UNIT", "MIL_ORG")


def to_docbin(nlp, rows: list) -> tuple[DocBin, Counter, int]:
    db = DocBin()
    counts = Counter()
    dropped = 0
    for text, ann in rows:
        doc = nlp.make_doc(text)
        spans = []
        for start, end, label in ann["entities"]:
            span = doc.char_span(start, end, label=label, alignment_mode="contract")
            if span is None:
                dropped += 1
                continue
            spans.append(span)
            counts[label] += 1
        doc.ents = spacy.util.filter_spans(spans)
        db.add(doc)
    return db, counts, dropped


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev-ratio", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--outdir", type=Path, default=OUTDIR)
    args = ap.parse_args()

    data = json.loads(ANN.read_text(encoding="utf-8"))
    rng = random.Random(args.seed)
    idx = list(range(len(data)))
    rng.shuffle(idx)

    n_dev = max(1, round(len(data) * args.dev_ratio))
    dev_rows = [data[i] for i in idx[:n_dev]]
    train_rows = [data[i] for i in idx[n_dev:]]

    nlp = spacy.blank("en")
    args.outdir.mkdir(parents=True, exist_ok=True)

    db_tr, c_tr, drop_tr = to_docbin(nlp, train_rows)
    db_dv, c_dv, drop_dv = to_docbin(nlp, dev_rows)
    db_tr.to_disk(args.outdir / "train.spacy")
    db_dv.to_disk(args.outdir / "dev.spacy")

    lines = [
        "# Split train / dev (Étape 3a)",
        "",
        f"- Split au niveau **article**, ratio dev = {args.dev_ratio:.0%}, seed = {args.seed}",
        f"- Train : **{len(train_rows)}** articles — Dev : **{len(dev_rows)}** articles",
        f"- Spans perdus à la conversion DocBin : train {drop_tr}, dev {drop_dv}",
        "",
        "| Label | Train | Dev |",
        "|-------|-------|-----|",
    ]
    for label in LABELS:
        lines.append(f"| {label} | {c_tr[label]} | {c_dv[label]} |")
    lines += [
        f"| **Total** | **{sum(c_tr.values())}** | **{sum(c_dv.values())}** |",
        "",
        "> Le split se fait au niveau article et non au niveau phrase : un même article "
        "réparti entre train et dev provoquerait une fuite de données (mêmes formulations, "
        "mêmes entités) et surestimerait les scores.",
        "",
        "> **Lecture des métriques** : avec un dev de cette taille, les F1 par label sont "
        "sensibles à quelques entités. Le nombre d'entités de dev par label ci-dessus doit "
        "être cité dans le rapport à côté des scores.",
    ]
    (args.outdir / "split_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[s3] train={len(train_rows)} docs {dict(c_tr)} -> {args.outdir/'train.spacy'}")
    print(f"[s3] dev  ={len(dev_rows)} docs {dict(c_dv)} -> {args.outdir/'dev.spacy'}")
    print(f"[s3] spans perdus: train={drop_tr} dev={drop_dv}")


if __name__ == "__main__":
    main()
