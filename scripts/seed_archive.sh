#!/usr/bin/env bash
# Phase-2 Seed-Lauf: Topic-Pipeline gegen die Live-pallas.db.
# Laeuft auf dem Olymp-HOST, ruft jeden Schritt via docker exec im Container.
set -euo pipefail

DB=/data/pallas.db
RUN() { docker exec -e PYTHONPATH=/app pallas python3 -m "backend.ml.archive_analysis.$1" "${@:2}"; }

echo "=== SEED START $(date -Is) ==="
echo "--- 4.5 topic_extract ---"; RUN topic_extract --db "$DB"
echo "--- 4.6 topic_embed ---";   RUN topic_embed --db "$DB"
echo "--- 4 cluster_topics DIAGNOSE (k=0, kein Commit) ---"; RUN cluster_topics --db "$DB"

# CHECKPOINT: Diagnose pruefen (groesster ~71, ~7-11 Singletons, Sil ~+0.12 @k=100).
# Stimmt das Bild -> diese drei Zeilen einkommentieren und Script erneut starten
# (extract/embed sind dann No-Ops dank Resume, danach Commit + Label + Bruecken):
# RUN cluster_topics --db "$DB" --k 100
# RUN cluster_label --db "$DB"
# RUN bridge_docs --db "$DB" --top 30

echo "=== SEED (extract+embed+diagnose) DONE $(date -Is) ==="
