"""Étape 2c — Relecture humaine des annotations."""

import json
import random
from collections import Counter

ANN = "data/annotations/annotations.json"

COLOR = {
    "WEAPON": "\033[41m\033[97m",    # fond rouge
    "MIL_UNIT": "\033[44m\033[97m",  # fond bleu
    "MIL_ORG": "\033[42m\033[30m",   # fond vert
}
RESET = "\033[0m"


def render(text, entities):
    """Reconstruit le texte avec les entités surlignées."""
    out, cur = [], 0
    for s, e, label in sorted(entities, key=lambda x: x[0]):
        out.append(text[cur:s])
        out.append(f"{COLOR[label]}{text[s:e]}{RESET}[{label}]")
        cur = e
    out.append(text[cur:])
    return "".join(out)


def main():
    import sys
    data = json.load(open(ANN, encoding="utf-8"))

    # Mode statistiques : toutes les formes de surface par label
    if "--stats" in sys.argv:
        per_label = {k: Counter() for k in COLOR}
        for text, ann in data:
            for s, e, label in ann["entities"]:
                per_label[label][text[s:e]] += 1
        for label, c in per_label.items():
            print(f"\n=== {label} — {sum(c.values())} entites, {len(c)} formes distinctes ===")
            for surface, n in c.most_common():
                print(f"  {n:4d}  {surface}")
        return

    # Mode relecture : n articles au hasard, entités surlignées
    n = 10
    if "--n" in sys.argv:
        n = int(sys.argv[sys.argv.index("--n") + 1])

    for text, ann in random.Random(0).sample(data, min(n, len(data))):
        print("=" * 100)
        print(render(text, ann["entities"]))
        print()


if __name__ == "__main__":
    main()