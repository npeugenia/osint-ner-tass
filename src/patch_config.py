#!/usr/bin/env python3
"""
Patch la config spaCy pour faire du transfer learning depuis en_core_web_sm.

Le cours indique d'ajouter dans config.cfg :

    [components.ner]
    source = "en_core_web_sm"

Mais `spacy init config` a déjà rempli [components.ner] avec `factory`, `model`
et plusieurs sous-sections. spaCy refuse le mélange : soit on décrit comment
CONSTRUIRE le composant, soit on dit d'où le PRENDRE, jamais les deux.
D'où l'erreur « ner -> source unexpected argument ».

Ce script supprime donc les sections générées pour `tok2vec` et `ner`, puis les
remplace par un simple `source`. On source les DEUX composants et pas seulement
`ner` : le NER de en_core_web_sm contient un « listener » branché sur le tok2vec
de ce même modèle. Sourcer `ner` seul le laisserait écouter un tok2vec neuf aux
dimensions différentes.

Usage:
    python src/patch_config.py config/config.cfg
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SOURCE_MODEL = "en_core_web_sm"
DROP_PREFIXES = ("components.tok2vec", "components.ner")

SECTION = re.compile(r"^\[([^\]]+)\]\s*$")


def patch(text: str, source_model: str = SOURCE_MODEL) -> str:
    out: list[str] = []
    current: str | None = None
    dropped: set[str] = set()

    for line in text.splitlines():
        m = SECTION.match(line)
        if m:
            current = m.group(1)
        if current and any(
            current == p or current.startswith(p + ".") for p in DROP_PREFIXES
        ):
            dropped.add(current)
            continue
        out.append(line)

    while out and not out[-1].strip():
        out.pop()

    out += [
        "",
        "[components.tok2vec]",
        f'source = "{source_model}"',
        "",
        "[components.ner]",
        f'source = "{source_model}"',
        "",
    ]
    print(f"[patch] sections supprimées : {len(dropped)}")
    for s in sorted(dropped):
        print(f"          - [{s}]")
    return "\n".join(out)


def main() -> None:
    path = Path(sys.argv[1] if len(sys.argv) > 1 else "config/config.cfg")
    text = path.read_text(encoding="utf-8")

    backup = path.with_suffix(path.suffix + ".bak")
    backup.write_text(text, encoding="utf-8")

    path.write_text(patch(text), encoding="utf-8")
    print(f"[patch] sauvegarde  -> {backup}")
    print(f"[patch] config      -> {path}")


if __name__ == "__main__":
    main()
