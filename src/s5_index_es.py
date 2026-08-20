#!/usr/bin/env python3
"""
Étape 5 — Création de l'index Elasticsearch + ingestion en masse.

Entrées : data/enriched/articles_enriched.jsonl
          config/es_mapping.json
Sortie  : index Elasticsearch prêt pour Kibana

Connexion via variables d'environnement (fichier .env, jamais commité) :
    ES_CLOUD_ID=...            # Elastic Cloud
    ES_API_KEY=...
  ou
    ES_URL=http://localhost:9200
    ES_USER=elastic
    ES_PASSWORD=...

L'`_id` du document est l'id TASS : l'ingestion est **idempotente**, on peut la
relancer sans créer de doublons.

Usage:
    python src/s5_index_es.py --recreate
    python src/s5_index_es.py --index tass-osint --dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENRICHED = ROOT / "data" / "enriched" / "articles_enriched.jsonl"
MAPPING = ROOT / "config" / "es_mapping.json"

SOURCE = "TASS"
SOURCE_BIAS = "state-owned-russian-media"


def load_env() -> None:
    env = ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def connect():
    from elasticsearch import Elasticsearch

    cloud_id = os.getenv("ES_CLOUD_ID")
    api_key = os.getenv("ES_API_KEY")
    url = os.getenv("ES_URL")

    verify = os.getenv("ES_VERIFY", "true") == "true"

    # 1) Elastic Cloud via Cloud ID + API key
    if cloud_id and api_key:
        return Elasticsearch(cloud_id=cloud_id, api_key=api_key, request_timeout=60)

    # 2) Endpoint URL + API key (interface Elastic Cloud récente)
    if url and api_key:
        return Elasticsearch(url, api_key=api_key, request_timeout=60,
                             verify_certs=verify)

    # 3) Endpoint URL + login / mot de passe (cluster local ou self-hosted)
    if url:
        user, pwd = os.getenv("ES_USER"), os.getenv("ES_PASSWORD")
        auth = (user, pwd) if user and pwd else None
        return Elasticsearch(url, basic_auth=auth, request_timeout=60,
                             verify_certs=verify)

    sys.exit(
        "Aucune connexion configurée dans .env. Renseignez au choix :\n"
        "  ES_CLOUD_ID + ES_API_KEY\n"
        "  ES_URL      + ES_API_KEY\n"
        "  ES_URL      + ES_USER + ES_PASSWORD"
    )


def to_document(row: dict) -> dict:
    ents = row.get("entities", {})
    all_ents = sorted({e for v in ents.values() for e in v})
    nested = [
        {"label": r["label"], "canonical": r["canonical"], "text": r["text"],
         "start": r["start"], "end": r["end"]}
        for r in row.get("entities_raw", [])
    ]
    return {
        "id": row["id"],
        "date": row["date"],
        "year": row["year"],
        "month": row["month"],
        "url": row["url"],
        "title": row["title"],
        "lead": row["lead"],
        "text": row["text"],
        "tags": row.get("tags", []),
        "entity_count": row.get("entity_count", 0),
        "entities": {
            "weapon": ents.get("weapon", []),
            "mil_unit": ents.get("mil_unit", []),
            "mil_org": ents.get("mil_org", []),
        },
        "entities_all": all_ents,
        "entities_nested": nested,
        "source": SOURCE,
        "source_bias": SOURCE_BIAS,
    }


def actions(path: Path, index: str):
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            row = json.loads(line)
            yield {"_index": index, "_id": str(row["id"]),
                   "_source": to_document(row)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", default=os.getenv("ES_INDEX", "tass-osint"))
    ap.add_argument("--input", type=Path, default=ENRICHED)
    ap.add_argument("--recreate", action="store_true",
                    help="Supprime et recrée l'index avant ingestion")
    ap.add_argument("--chunk-size", type=int, default=500)
    ap.add_argument("--dry-run", action="store_true",
                    help="Valide les documents sans se connecter à Elasticsearch")
    args = ap.parse_args()

    load_env()
    mapping = json.loads(MAPPING.read_text(encoding="utf-8"))

    if args.dry_run:
        n = 0
        fields = set(mapping["mappings"]["properties"])
        for act in actions(args.input, args.index):
            unknown = set(act["_source"]) - fields
            if unknown:
                sys.exit(f"Champ absent du mapping (dynamic=strict) : {unknown}")
            n += 1
        print(f"[s5][dry-run] {n} documents valides contre le mapping.")
        return

    from elasticsearch import helpers

    es = connect()
    info = es.info()
    print(f"[s5] connecté à {info['version']['number']} ({info.get('cluster_name')})")

    if args.recreate and es.indices.exists(index=args.index):
        es.indices.delete(index=args.index)
        print(f"[s5] index '{args.index}' supprimé")

    if not es.indices.exists(index=args.index):
        es.indices.create(index=args.index, **mapping)
        print(f"[s5] index '{args.index}' créé avec mapping explicite")

    ok, errors = helpers.bulk(
        es, actions(args.input, args.index),
        chunk_size=args.chunk_size, raise_on_error=False, stats_only=False,
    )
    es.indices.refresh(index=args.index)
    count = es.count(index=args.index)["count"]

    print(f"[s5] indexés: {ok} — erreurs: {len(errors)}")
    for err in errors[:5]:
        print("   ", err)
    print(f"[s5] documents dans '{args.index}': {count}")


if __name__ == "__main__":
    main()
