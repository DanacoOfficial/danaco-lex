#!/bin/bash
# Bezpiecznik próby: zatrzymuje (nie usuwa) poda próby — wolumin z wynikami zostaje.
K=$(tr -d '\n' < /danaco/projekty/danaco-lex/bazy-danych/sekrety/produkcja/DANACO_RUNPOD_API_KEY)
curl -s -m 60 -X POST -H "Authorization: Bearer $K" -H "User-Agent: danaco-lex/1.0" \
  "https://rest.runpod.io/v1/pods/${1:?id poda}/stop"
echo " zatrzymano $(date -u +%FT%TZ)"
