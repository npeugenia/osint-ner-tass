"""Étape 2a — Échantillonnage stratifié pour annotation."""

import json
import random
from collections import Counter, defaultdict

IN = "data/interim/corpus.jsonl"
OUT = "data/annotations/sample.jsonl"

N = 120
SEED = 42
MIN_CHARS = 400
MAX_CHARS = 2000


def main():
    with open(IN, encoding="utf-8") as f:
        corpus = [json.loads(line) for line in f]

    # 1. Garder les articles dans la fourchette de longueur
    eligible = [a for a in corpus if MIN_CHARS <= a["n_chars"] <= MAX_CHARS]

    # 2. Regrouper par année
    by_year = defaultdict(list)
    for a in eligible:
        by_year[a["year"]].append(a)

    # 3. Tirer un quota proportionnel dans chaque année
    rng = random.Random(SEED)
    total = len(eligible)
    sample = []
    for year in sorted(by_year):
        pool = by_year[year]
        quota = max(1, round(N * len(pool) / total))
        sample.extend(rng.sample(pool, min(quota, len(pool))))

    sample.sort(key=lambda a: a["date"])

    # 4. Écrire
    with open(OUT, "w", encoding="utf-8") as f:
        for a in sample:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")

    print(f"[s2a] eligibles : {len(eligible)} / {len(corpus)}")
    print(f"[s2a] echantillon : {len(sample)} -> {OUT}")
    print(f"[s2a] par annee : {dict(sorted(Counter(a['year'] for a in sample).items()))}")
    print(f"[s2a] volume total : {sum(a['n_chars'] for a in sample)} caracteres")


if __name__ == "__main__":
    main()