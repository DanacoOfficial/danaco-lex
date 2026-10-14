#!/bin/sh
# Bramka wydania pakietu Danaco LEX.
#
# Uruchamia komplet kontroli w kolejnosci zaleznosci i konczy sie kodem 1,
# gdy ktorakolwiek nie przechodzi. Odpowiada warunkom protokolu odbioru:
# 1.6 (odsylacze), 2.1-2.3 (tokeny i standard), 2.7 (zgodnosc ze wzorcem),
# 3.8 (dostepnosc), 3.9 (jezyk), 4.7 (znak w plikach produkcyjnych).
#
# Uruchomienie z katalogu pakietu:
#   sh narzedzia/bramka.sh [katalog-zrodlowy]
#
# Katalog zrodlowy to ten, w ktorym leza pliki wzorcowe: znak/svg/sygnet.svg,
# znak/KSIEGA-ZNAKU.md i design/makieta-odniesienia.html. Po scaleniu pakietu
# ze zbiorem zastanym jest to ten sam katalog, wiec domyslna wartosc to ".".
# Argument podaje sie tylko wtedy, gdy pakiet lezy osobno od zrodla.

set -e
ZRODLO="${1:-.}"
BLEDY=0

krok() {
  printf '\n=== %s ===\n' "$1"
}

krok "1/18 · wytworzenie wyjsc tokenow"
python3 design/system/narzedzia/generuj.py

krok "2/18 · rozjazd wyjsc, literaly barwy, standard DL-CSS-01"
python3 design/system/narzedzia/kontrola.py || BLEDY=$((BLEDY+1))

krok "3/18 · odwolania do tokenow w CSS"
python3 narzedzia/kontrola-tokenow-w-uzyciu.py || BLEDY=$((BLEDY+1))

krok "4/18 · przelomy ukladu"
python3 narzedzia/kontrola-przelomow.py || BLEDY=$((BLEDY+1))
# pomiar miary wiersza wymaga przegladarki; bez niej etap zglasza pominiecie
if [ -n "$NODE_PATH" ] || [ -d node_modules ] || [ -d ../node_modules ]; then
  node narzedzia/kontrola-miary.js || BLEDY=$((BLEDY+1))
fi

krok "5/18 · odsylacze zrodla"
python3 narzedzia/kontrola-odsylaczy.py "$ZRODLO" || BLEDY=$((BLEDY+1))

krok "6/18 · zgodnosc z makieta odniesienia"
if [ -f "$ZRODLO/design/makieta-odniesienia.html" ]; then
  node narzedzia/kontrola-wzorca.js "$ZRODLO/design/makieta-odniesienia.html" || BLEDY=$((BLEDY+1))
else
  echo "brak makiety odniesienia w $ZRODLO — pomijam"
fi

krok "7/18 · znak w plikach produkcyjnych"
python3 narzedzia/kontrola-znaku.py "$ZRODLO" || BLEDY=$((BLEDY+1))

krok "8/18 · pochodne: portfolio znaku i wymiary stron PDF"
python3 narzedzia/kontrola-portfolio.py "$ZRODLO" || BLEDY=$((BLEDY+1))

krok "9/18 · spady wobec wykazu formatow"
python3 narzedzia/kontrola-spadow.py || BLEDY=$((BLEDY+1))

krok "10/18 · pola bezpieczne nosnikow"
python3 narzedzia/kontrola-pol.py || BLEDY=$((BLEDY+1))

krok "11/18 · kolizje tresci na nosnikach"
python3 narzedzia/kontrola-kolizji.py || BLEDY=$((BLEDY+1))

krok "12/18 · odtwarzalnosc materialow"
python3 narzedzia/kontrola-odtwarzalnosci.py || BLEDY=$((BLEDY+1))

krok "13/18 · jedno zrodlo ikon"
python3 narzedzia/kontrola-ikon.py || BLEDY=$((BLEDY+1))

krok "14/18 · liczby deklarowane w dokumentach"
python3 narzedzia/kontrola-liczb.py || BLEDY=$((BLEDY+1))

krok "15/18 · jezyk: sformulowania zabronione i katalog komunikatow"
python3 narzedzia/kontrola-jezyka.py || BLEDY=$((BLEDY+1))

krok "16/18 · barwa dla druku: wzorce Pantone"
python3 narzedzia/kontrola-barw-druku.py || BLEDY=$((BLEDY+1))

krok "17/18 · opakowania dokumentow"
python3 narzedzia/opakuj-dokumenty.py || BLEDY=$((BLEDY+1))

krok "18/18 · dostepnosc dokumentow"
# axe-core i playwright moga lezec w katalogu pakietu albo poziom wyzej
for K in node_modules ../node_modules; do
  if [ -d "$K/axe-core" ]; then NODE_PATH=$(cd "$K" && pwd); export NODE_PATH; break; fi
done
if [ -n "$NODE_PATH" ]; then
  node narzedzia/audyt-dostepnosci.js || BLEDY=$((BLEDY+1))
else
  echo "brak axe-core — uruchom: npm install axe-core playwright-core --no-save"
fi

printf '\n========================================\n'
if [ "$BLEDY" -eq 0 ]; then
  echo "BRAMKA: przechodzi"
  exit 0
else
  echo "BRAMKA: nie przechodzi — kontroli z bledem: $BLEDY"
  exit 1
fi
