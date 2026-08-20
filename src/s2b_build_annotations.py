"""Étape 2b — Résolution des offsets + validation."""

import json
import glob
import re
from collections import Counter

import spacy

SAMPLE = "data/annotations/sample.jsonl"
OUT = "data/annotations/annotations.json"
REJECTED = "data/annotations/rejected.json"

LABELS = ("WEAPON", "MIL_UNIT", "MIL_ORG")
WORDCHAR = re.compile(r"\w")


def is_boundary_ok(text, start, end):
    """True if the span is not glued to a word character.

    Prevents matching 'Tor' inside 'Territorial'.
    """
    before_ok = start == 0 or not WORDCHAR.match(text[start - 1])
    after_ok = end == len(text) or not WORDCHAR.match(text[end])
    return before_ok and after_ok


def find_spans(text, mention):
    """All occurrences of `mention`. Supports the 'surface@context' syntax."""
    if "@" in mention:
        surface, context = mention.split("@", 1)
        ctx_start = text.find(context)
        if ctx_start == -1:
            return []
        rel = context.find(surface)
        if rel == -1:
            return []
        s = ctx_start + rel
        e = s + len(surface)
        return [(s, e)] if is_boundary_ok(text, s, e) else []

    out = []
    pos = 0
    while True:
        i = text.find(mention, pos)
        if i == -1:
            break
        j = i + len(mention)
        if is_boundary_ok(text, i, j):
            out.append((i, j))
        pos = i + 1
    return out


def resolve_overlaps(spans):
    """Longest span wins; on equal length, leftmost wins."""
    spans = sorted(spans, key=lambda s: (-(s[1] - s[0]), s[0]))
    kept = []
    for s, e, lab in spans:
        overlaps = any(not (e <= ks or s >= ke) for ks, ke, _ in kept)
        if overlaps:
            continue
        kept.append((s, e, lab))
    return sorted(kept, key=lambda s: s[0])


def main():
    corpus = {}
    for path in sorted(glob.glob("data/annotations/sample*.jsonl")):
        for line in open(path, encoding="utf-8"):
            row = json.loads(line)
            corpus[row["id"]] = row

    records = []
    for f in sorted(glob.glob("data/annotations/mentions_batch*.json")):
        records += json.load(open(f, encoding="utf-8"))

    nlp = spacy.blank("en")

    annotations = []
    rejected = []
    stats = Counter()
    per_label = Counter()

    for rec in records:
        text = corpus[rec["id"]]["text"]
        doc = nlp(text)

        # 1. Find all raw spans
        raw_spans = []
        for label in LABELS:
            for mention in rec.get(label, []):
                found = find_spans(text, mention)
                if not found:
                    rejected.append({"id": rec["id"], "label": label,
                                     "mention": mention, "reason": "introuvable"})
                    stats["not_found"] += 1
                    continue
                for s, e in found:
                    raw_spans.append((s, e, label))

        stats["raw"] += len(raw_spans)

        # 2. Resolve overlaps
        resolved = resolve_overlaps(raw_spans)
        stats["after_overlap"] += len(resolved)

        # 3. Align on spaCy token boundaries
        entities = []
        for s, e, label in resolved:
            span = doc.char_span(s, e, label=label, alignment_mode="contract")
            if span is None or len(span) == 0:
                rejected.append({"id": rec["id"], "label": label,
                                 "surface": text[s:e], "reason": "non alignable"})
                stats["unaligned"] += 1
                continue
            entities.append([span.start_char, span.end_char, label])
            per_label[label] += 1

        annotations.append([text, {"entities": entities}])
        stats["final"] += len(entities)

    # 4. Integrity check: text[start:end] must not be empty
    integrity_errors = 0
    for text, ann in annotations:
        for s, e, label in ann["entities"]:
            if not text[s:e].strip():
                integrity_errors += 1

    json.dump(annotations, open(OUT, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    json.dump(rejected, open(REJECTED, "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    print(f"[s2b] {len(annotations)} docs, {stats['final']} entites -> {OUT}")
    print(f"[s2b] par label : {dict(per_label)}")
    print(f"[s2b] rejets : introuvables={stats['not_found']} "
          f"non-alignables={stats['unaligned']} "
          f"chevauchements={stats['raw'] - stats['after_overlap']}")
    print(f"[s2b] offsets invalides : {integrity_errors}")


if __name__ == "__main__":
    main()