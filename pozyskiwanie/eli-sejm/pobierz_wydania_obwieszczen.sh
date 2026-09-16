#!/usr/bin/env bash
# Pobranie tresci aktow z listy ELI (po jednym na wiersz, np. DU/2023/1886).
# Do repozytorium wchodzi wylacznie tekst. Postac HTML jest pierwsza, bo zachowuje
# podzial na artykuly. PDF sluzy tylko za droge zapasowa i jest kasowany po wyciagu.
set -u
LISTA="${1:?lista ELI}"
DZIENNIK="${2:-/tmp/pobranie-wydan.log}"
KOREN="/danaco/projekty/danaco-lex"
HTMLD="$KOREN/zrodla/01-akty-prawne/eli-html-wydania"
API="https://api.sejm.gov.pl/eli/acts"

pobierz_jeden() {
  local eli="$1" pub rok poz html pdf kod
  IFS=/ read -r pub rok poz <<< "$eli"
  html="$HTMLD/$pub/$rok/$poz.html"
  mkdir -p "$(dirname "$html")"
  if [ -s "$html" ] && [ "$(stat -c%s "$html")" -ge 1000 ]; then return 0; fi
  kod=$(curl -s --max-time 90 --retry 2 --retry-delay 2 -o "$html.tmp" -w '%{http_code}' "$API/$eli/text.html")
  if [ "$kod" = "200" ] && [ "$(stat -c%s "$html.tmp")" -gt 1000 ]; then
    mv "$html.tmp" "$html"; return 0
  fi
  rm -f "$html.tmp"
  echo -e "$eli\thtml\t$kod" >> "$DZIENNIK"
  # droga zapasowa: PDF wylacznie po to, zeby wyciagnac z niego tekst
  pdf="$(mktemp -t "eli-XXXXXX.pdf")"
  kod=$(curl -s --max-time 120 --retry 2 --retry-delay 2 -o "$pdf" -w '%{http_code}' "$API/$eli/text.pdf")
  if [ "$kod" = "200" ] && [ "$(stat -c%s "$pdf")" -gt 2000 ]; then
    # Skrot w skladzie: Dziennik Ustaw urzedowo "Dz.U." -> DzU. ELI zostaje bez zmian.
    local skrot="${pub/#DU/DzU}"
    local cel="$KOREN/zrodla/00-tekst-jednolity/$skrot/$rok/${skrot}_${rok}_${poz}.txt"
    mkdir -p "$(dirname "$cel")"
    if [ ! -s "$cel" ]; then
      pdftotext -q "$pdf" "$pdf.txt" && [ "$(stat -c%s "$pdf.txt")" -gt 500 ] && cp -n "$pdf.txt" "$cel"
    fi
    rm -f "$pdf.txt"
  else
    echo -e "$eli\tpdf\t$kod" >> "$DZIENNIK"
  fi
  rm -f "$pdf"
}
export -f pobierz_jeden
export HTMLD DZIENNIK API KOREN
: > "$DZIENNIK"
xargs -a "$LISTA" -P 12 -I{} bash -c 'pobierz_jeden "$@"' _ {}
echo "gotowe; niepowodzenia w $DZIENNIK"
