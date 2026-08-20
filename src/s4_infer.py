#!/usr/bin/env python3
"""
Étape 4 — Inférence sur le corpus + normalisation des entités.

Entrées : ./output/model-best  (ou --model)
          data/interim/corpus.jsonl
          config/aliases.json
Sorties : data/enriched/articles_enriched.jsonl
          data/enriched/inference_report.md

Chaque article enrichi contient :
  - les métadonnées d'origine (id, date, title, url, tags)
  - `entities` : listes dédupliquées et NORMALISÉES par label (pour Elasticsearch)
  - `entities_raw` : mentions brutes avec offsets (pour la traçabilité — on doit
    pouvoir remonter de l'agrégat au passage exact de l'article source)

Les articles ayant servi à l'entraînement sont exclus par défaut : mesurer des
tendances sur les textes vus à l'entraînement biaiserait l'analyse.

Usage:
    python src/s4_infer.py --model ./output/model-best
    python src/s4_infer.py --limit 2000 --include-train
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import spacy

ROOT = Path(__file__).resolve().parents[1]
CORPUS = ROOT / "data" / "interim" / "corpus.jsonl"
ANN_DIR = ROOT / "data" / "annotations"
ALIASES = ROOT / "config" / "aliases.json"
OUT = ROOT / "data" / "enriched" / "articles_enriched.jsonl"
REPORT = ROOT / "data" / "enriched" / "inference_report.md"

LABELS = ("WEAPON", "MIL_UNIT", "MIL_ORG")
FIELD = {"WEAPON": "weapon", "MIL_UNIT": "mil_unit", "MIL_ORG": "mil_org"}
_WS = re.compile(r"\s+")
_TRAIL = re.compile(r"^[\s\"'`(\[]+|[\s\"'`)\].,;:]+$")


def norm_key(s: str) -> str:
    return _WS.sub(" ", _TRAIL.sub("", s)).strip().lower()


def load_aliases() -> dict[str, dict[str, str]]:
    raw = json.loads(ALIASES.read_text(encoding="utf-8"))
    return {label: raw.get(label, {}) for label in LABELS}


def canonical(surface: str, label: str, aliases: dict) -> str | None:
    """Forme canonique d'une mention, ou None si la mention est du bruit."""
    cleaned = _WS.sub(" ", _TRAIL.sub("", surface)).strip()
    if len(cleaned) < 2 or cleaned.isdigit():
        return None
    return aliases[label].get(cleaned.lower(), cleaned)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", type=Path, default=ROOT / "output" / "model-best")
    ap.add_argument("--corpus", type=Path, default=CORPUS)
    ap.add_argument("--out", type=Path, default=OUT)
    ap.add_argument("--limit", type=int, default=0, help="0 = tout le corpus")
    ap.add_argument("--batch-size", type=int, default=64)
    ap.add_argument("--include-train", action="store_true",
                    help="Ne pas exclure les articles vus à l'entraînement")
    args = ap.parse_args()

    aliases = load_aliases()

    seen_ids: set[int] = set()
    if not args.include_train:
        for f in ANN_DIR.glob("sample*.jsonl"):
            for line in f.open(encoding="utf-8"):
                seen_ids.add(json.loads(line)["id"])

    articles = []
    for line in args.corpus.open(encoding="utf-8"):
        row = json.loads(line)
        if row["id"] in seen_ids:
            continue
        articles.append(row)
        if args.limit and len(articles) >= args.limit:
            break

    nlp = spacy.load(args.model)

    stats = Counter()
    per_label = Counter()
    top: dict[str, Counter] = {label: Counter() for label in LABELS}
    docs_with_ents = 0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8") as fh:
        texts = (a["text"] for a in articles)
        for art, doc in zip(articles, nlp.pipe(texts, batch_size=args.batch_size)):
            buckets: dict[str, list[str]] = defaultdict(list)
            raw: list[dict] = []

            for ent in doc.ents:
                if ent.label_ not in LABELS:
                    continue
                stats["ents_raw"] += 1
                canon = canonical(ent.text, ent.label_, aliases)
                if canon is None:
                    stats["ents_dropped_noise"] += 1
                    continue
                raw.append({
                    "label": ent.label_,
                    "text": ent.text,
                    "canonical": canon,
                    "start": ent.start_char,
                    "end": ent.end_char,
                })
                if canon not in buckets[ent.label_]:
                    buckets[ent.label_].append(canon)

            entities = {FIELD[label]: buckets.get(label, []) for label in LABELS}
            n = sum(len(v) for v in entities.values())
            if n:
                docs_with_ents += 1
            for label in LABELS:
                per_label[label] += len(entities[FIELD[label]])
                top[label].update(entities[FIELD[label]])

            fh.write(json.dumps({
                "id": art["id"],
                "date": art["date"],
                "year": art["year"],
                "month": art["month"],
                "title": art["title"],
                "lead": art.get("lead", ""),
                "url": art["url"],
                "tags": art["tags"],
                "text": art["text"],
                "entities": entities,
                "entity_count": n,
                "entities_raw": raw,
            }, ensure_ascii=False) + "\n")
            stats["docs"] += 1

    lines = [
        "# Inférence sur le corpus (Étape 4)",
        "",
        f"- Modèle : `{args.model}`",
        f"- Articles traités : **{stats['docs']}** "
        f"(articles d'entraînement exclus : {len(seen_ids) if not args.include_train else 0})",
        f"- Articles avec au moins une entité : **{docs_with_ents}** "
        f"({100 * docs_with_ents / max(1, stats['docs']):.0f} %)",
        f"- Mentions brutes détectées : {stats['ents_raw']} — "
        f"écartées comme bruit : {stats['ents_dropped_noise']}",
        "",
        "| Label | Entités (dédupliquées par article) | Valeurs canoniques distinctes |",
        "|-------|-----------------------------------|-------------------------------|",
    ]
    for label in LABELS:
        lines.append(f"| {label} | {per_label[label]} | {len(top[label])} |")

    for label in LABELS:
        lines += ["", f"## Top 20 — {label}", "", "| Entité | Articles |", "|--------|----------|"]
        for name, n in top[label].most_common(20):
            lines.append(f"| {name} | {n} |")

    lines += [
        "",
        "## Que constate-t-on ? (question posée par le cours)",
        "",
        "À compléter après lecture des sorties. Points à traiter obligatoirement :",
        "",
        "1. **Précision vs rappel** — le modèle est-il plus enclin à manquer des entités "
        "(rappel faible) ou à en inventer (précision faible) ? Comparer avec les scores de "
        "`report/metrics.md`.",
        "2. **Erreurs de frontière** — spans tronqués ou débordants "
        "(`Kalibr missiles` au lieu de `Kalibr`).",
        "3. **Confusions de labels** — MIL_UNIT vs MIL_ORG sur les gardes nationales, "
        "les flottes et les groupements.",
        "4. **Généralisation** — le modèle reconnaît-il des systèmes d'armes absents du jeu "
        "d'entraînement ? C'est le test réel du transfer learning.",
        "5. **Effet de la normalisation** — comparer le nombre de valeurs distinctes avant "
        "et après application de `config/aliases.json`.",
        "",
        "Procédure : `python src/s2c_review.py` sur un échantillon de sorties, "
        "catégoriser 20 erreurs, reporter les proportions dans le rapport final.",
    ]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"[s4] {stats['docs']} articles -> {args.out}")
    print(f"[s4] entités: {dict(per_label)}")
    print(f"[s4] rapport -> {REPORT}")


if __name__ == "__main__":
    main()
