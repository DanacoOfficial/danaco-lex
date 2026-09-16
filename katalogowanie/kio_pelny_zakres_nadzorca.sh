#!/bin/bash
# Pelny skan KIO: najpierw dolny nieskatalogowany zakres (1-10231, najwiekszy
# potencjal nowego materialu), potem waski bufor powyzej dotychczasowego
# maksimum (36021-36800) na wypadek najnowszych orzeczen spoza wykazu-scalony.
# Log zadania: dzienniki/AGENT-orzeczenia-pozyskanie-kio.log (dopisywany).
cd /danaco/projekty/danaco-lex
LOG=dzienniki/AGENT-orzeczenia-pozyskanie-kio.log
echo "$(date -u +%FT%TZ) nadzorca start: zakres nizszy 1-10231" >> "$LOG"
python3 katalogowanie/kio_pelny_zakres.py 1 10231 >> katalogowanie/kio_pelny_zakres_niski.out 2>&1
echo "$(date -u +%FT%TZ) zakres nizszy zakonczony, start bufora gornego 36021-36800" >> "$LOG"
python3 katalogowanie/kio_pelny_zakres.py 36021 36800 >> katalogowanie/kio_pelny_zakres_gorny.out 2>&1
echo "$(date -u +%FT%TZ) nadzorca zakonczony" >> "$LOG"
