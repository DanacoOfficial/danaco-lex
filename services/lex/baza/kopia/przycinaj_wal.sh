#!/usr/bin/env bash
# Ciągłe przycinanie archiwum WAL podczas dużych zapisów do bazy lex.
#
# Od 18.09.2026 robimy kopię FIZYCZNĄ klastra (pg_basebackup), więc archiwum WAL
# jest ścieżką odzysku: pozwala odtworzyć bazę do dowolnej minuty po kopii.
# Dlatego punkt odcięcia bierze się z pliku PUNKT-ODCIECIA, który zapisuje
# `baza/kopia/kopia_zapasowa.sh` — trzymamy WSZYSTKO od segmentu bieżącego
# w chwili ostatniej kopii fizycznej.
#
# Gdy tego pliku nie ma (żadnej kopii fizycznej jeszcze nie zrobiono), wracamy
# do dawnego zachowania: okno ostatnich ZOSTAW segmentów, żeby archiwum nie
# zapełniło dysku. Kasuje pg_archivecleanup — usuwa wyłącznie segmenty starsze
# od punktu odcięcia, pomija pliki .history i .backup, nie dotyka żywego pg_wal.
#
# Podczas wczytania treści orzeczeń (57 GB) i dokładania nowych orzeczeń WAL
# przyrasta o dziesiątki gigabajtów; bez tego archiwum zapełniłoby dysk.
#
#   ZOSTAW=16 INTERWAL=120 baza/kopia/przycinaj_wal.sh
set -uo pipefail
. /danaco-server/danaco-services/postgresql/app/srodowisko.sh 2>/dev/null || true
A=/danaco-server/danaco-projects/danaco-lex/environments/production/databases/wal-archive
ZOSTAW=${ZOSTAW:-16}
INTERWAL=${INTERWAL:-120}
while true; do
  if [ -s "$A/PUNKT-ODCIECIA" ]; then
    # Jest kopia fizyczna — nie wolno ruszyć niczego od jej segmentu wzwyż.
    CUT=$(head -n1 "$A/PUNKT-ODCIECIA" | tr -dc 'A-F0-9')
  else
    CUT=$(ls "$A" 2>/dev/null | grep -E '^[0-9A-F]{24}$' | sort | tail -n "$ZOSTAW" | head -1)
  fi
  [ -n "$CUT" ] && pg_archivecleanup "$A" "$CUT" >/dev/null 2>&1
  sleep "$INTERWAL"
done
