#!/bin/bash
# Zadanie 1: 141 aktow Dz.U./M.P. bez tekstu - proba pobrania u wydawcy.
set -u
BAZA=/danaco/projekty/danaco-lex
WYKAZ=$BAZA/kontrola/akty-krajowe-bez-tekstu-u-wydawcy.tsv
POBR=$BAZA/zrodla/01-akty-prawne/eli-dociag-20260917
TEKST=$BAZA/zrodla/01-akty-prawne/eli-O-tekst
WYNIK=$BAZA/kontrola/dociag-20260917/wynik-zadanie1.tsv
API=https://api.sejm.gov.pl/eli/acts

mkdir -p "$POBR"
: > "$WYNIK"

tail -n +2 "$WYKAZ" | cut -f1 | while IFS= read -r eli; do
  [ -z "$eli" ] && continue
  pub=${eli%%/*}; reszta=${eli#*/}; rok=${reszta%%/*}; poz=${reszta##*/}
  case "$pub" in DU) lit=D;; MP) lit=M;; *) continue;; esac
  poz4=$(printf '%04d' "$poz")
  cel="$TEKST/$pub/$rok/$lit$rok$poz4.txt"
  mkdir -p "$(dirname "$cel")"
  if [ -s "$cel" ]; then printf '%s\tjuz-jest\t%s\n' "$eli" "$cel" >> "$WYNIK"; continue; fi

  baza_pliku="$POBR/${pub}_${rok}_${poz}"
  got=""

  # 1. text.pdf (z wznawianiem)
  for _ in 1 2 3; do
    curl -sS -L -C - --max-time 900 --retry 3 --retry-delay 5 \
      -o "$baza_pliku.pdf" "$API/$pub/$rok/$poz/text.pdf" && break
  done
  if [ -s "$baza_pliku.pdf" ] && head -c 5 "$baza_pliku.pdf" | grep -q '%PDF'; then
    got=pdf
  else
    # plik nie jest PDF-em (np. XML) - zachowaj do obejrzenia
    if [ -s "$baza_pliku.pdf" ]; then mv "$baza_pliku.pdf" "$baza_pliku.text-pdf.raw"; fi
  fi

  # 2. text.html
  if [ -z "$got" ]; then
    curl -sS -L --max-time 300 -o "$baza_pliku.html" "$API/$pub/$rok/$poz/text.html"
    if [ -s "$baza_pliku.html" ] && grep -qi '<' "$baza_pliku.html"; then got=html; else rm -f "$baza_pliku.html"; fi
  fi

  # 3. text (goly)
  if [ -z "$got" ]; then
    curl -sS -L --max-time 300 -o "$baza_pliku.text" "$API/$pub/$rok/$poz/text"
    if [ -s "$baza_pliku.text" ]; then
      if head -c 5 "$baza_pliku.text" | grep -q '%PDF'; then mv "$baza_pliku.text" "$baza_pliku.pdf"; got=pdf
      else got=text; fi
    else rm -f "$baza_pliku.text"; fi
  fi

  if [ -z "$got" ]; then printf '%s\tbrak-u-wydawcy\t-\n' "$eli" >> "$WYNIK"; continue; fi

  # wyciag tekstu
  case "$got" in
    pdf)  pdftotext -layout -enc UTF-8 "$baza_pliku.pdf" "$cel" 2>/dev/null ;;
    html) pandoc -f html -t plain --wrap=none "$baza_pliku.html" -o "$cel" 2>/dev/null ;;
    text) cp "$baza_pliku.text" "$cel" ;;
  esac

  if [ -s "$cel" ] && [ "$(tr -d '[:space:]' < "$cel" | wc -c)" -ge 200 ]; then
    printf '%s\tpobrano-%s\t%s\n' "$eli" "$got" "$cel" >> "$WYNIK"
    # PDF, z ktorego wyciagnieto tekst - skasuj
    [ "$got" = pdf ] && /danaco/programy/bin/rm -f "$baza_pliku.pdf"
  else
    rm -f "$cel"
    printf '%s\tpobrano-%s-bez-tekstu\t%s\n' "$eli" "$got" "$baza_pliku.$got" >> "$WYNIK"
  fi
done
echo "KONIEC $(date -Is)"
