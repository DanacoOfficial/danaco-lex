#!/usr/bin/env bash
# Ciągłe przycinanie archiwum WAL podczas dużych zapisów do bazy lex.
#
# Model odtwarzania to pg_dump (logiczny), więc archiwum WAL NIE jest ścieżką
# odzysku — trzymamy tylko okno najnowszych segmentów, resztę kasuje
# pg_archivecleanup (bezpiecznie: usuwa wyłącznie segmenty starsze od punktu
# odcięcia, pomija pliki .history i .backup, nie dotyka żywego pg_wal).
#
# Podczas wczytania treści orzeczeń (57 GB) i dokładania nowych orzeczeń WAL
# przyrasta o dziesiątki gigabajtów; bez tego archiwum zapełniłoby dysk.
#
#   ZOSTAW=16 INTERWAL=120 produkcja/silniki/przycinaj_wal.sh
set -uo pipefail
. /danaco/programy/postgresql-18/srodowisko.sh 2>/dev/null || true
A=/danaco/projekty/danaco-lex/bazy-danych/wal-archiwum
ZOSTAW=${ZOSTAW:-16}
INTERWAL=${INTERWAL:-120}
while true; do
  CUT=$(ls "$A" 2>/dev/null | grep -E '^[0-9A-F]{24}$' | sort | tail -n "$ZOSTAW" | head -1)
  [ -n "$CUT" ] && pg_archivecleanup "$A" "$CUT" >/dev/null 2>&1
  sleep "$INTERWAL"
done
