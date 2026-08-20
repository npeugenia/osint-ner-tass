"""Étape 1 — Extraction et nettoyage du corpus TASS."""

import json
import re
import hashlib
from datetime import datetime, timezone
from collections import Counter

RAW = "data/raw/data_set.json"
OUT = "data/interim/corpus.jsonl"

MIN_CHARS = 200
YEAR_MIN = 2022
SECTION = "defense"

# Substitutions caractère par caractère
TRANS = str.maketrans({
    "\xa0": " ",
    "\u2019": "'",
    "\u2018": "'",
    "\u201c": '"',
    "\u201d": '"',
})


def clean_text(raw):
    """Nettoyage minimal et déterministe."""
    if not raw:
        return ""
    t = raw.translate(TRANS)
    t = re.sub(r"[ \t]+", " ", t)
    return t.strip()


def to_iso(ts):
    """Timestamp Unix -> '2022-01-01T15:29:55Z'. None si invalide."""
    try:
        ts = int(ts)
    except (TypeError, ValueError):
        return None
    return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat().replace("+00:00", "Z")


def section_of(link):
    """'/defense/2035207' -> 'defense'."""
    if not link:
        return "unknown"
    parts = [p for p in link.split("/") if p]
    return parts[0] if parts else "unknown"
    


def main():
    with open(RAW, encoding="utf-8") as f:
        articles = json.load(f)

    stats = Counter()
    seen_hashes = set()
    kept = []

    for art in articles:
        stats["total"] += 1

        # TODO 1 : filtrer sur la rubrique
        section = section_of(art.get("link"))
        if section != SECTION:
            stats["drop_section"] += 1
            continue    

        # TODO 2 : convertir la date
        iso = to_iso(art.get("date"))
        if iso is None:
            stats["drop_bad_date"] += 1
            continue
        year = int(iso[:4])
        if year < YEAR_MIN:
            stats["drop_year"] += 1
            continue

        # TODO 3 : nettoyer le texte
        text = clean_text(art.get("text") or "")
        if len(text) < MIN_CHARS:
            stats["drop_short"] += 1
            continue

        # TODO 4 : dédupliquer
        h = hashlib.sha1(text.encode("utf-8")).hexdigest()
        if h in seen_hashes:
            stats["drop_dup"] += 1
            continue
        seen_hashes.add(h)

        # TODO 5 : construire la ligne et l'ajouter à kept
        kept.append({
            "id": art["id"],
            "date": iso,
            "year": year,
            "month": iso[:7],
            "title": clean_text(art.get("title") or ""),
            "url": "https://tass.com" + art["link"],
            "tags": art.get("tags") or [],
            "text": text,
            "n_chars": len(text),
        })
        

    kept.sort(key=lambda a: a["date"])

    with open(OUT, "w", encoding="utf-8") as f:
        for row in kept:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"[s1] {len(kept)} articles -> {OUT}")
    print(f"[s1] rejets : {dict(stats)}")


if __name__ == "__main__":
    main()