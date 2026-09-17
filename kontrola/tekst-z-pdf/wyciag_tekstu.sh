#!/bin/bash
# Wyciąga tekst z PDF-ów w drzewie zrodla/01-akty-prawne, które nie mają obok .txt.
# Kolejność: pdftotext -layout -> OCR (pdftoppm+tesseract) -> naprawa qpdf -> ponowna próba.
# Bieg jest wznawialny: przy każdym obrocie pomija PDF-y, które mają już niepusty .txt.
set -u

KORZEN=/danaco/projekty/danaco-lex/zrodla/01-akty-prawne
DZIEN=/danaco/projekty/danaco-lex/dzienniki
ROBOCZY=/danaco/projekty/danaco-lex/kontrola/tekst-z-pdf/robocze
EWID_SKAS="$DZIEN/tekst-z-pdf-skasowane.tsv"
EWID_NIEUD="$DZIEN/tekst-z-pdf-nieudane.tsv"
PROG_ZNAKOW=200          # poniżej tylu znaków uznajemy PDF za skan
RM=/danaco/programy/bin/rm
TIKA=/danaco/programy/tika/tika-app-4.0.0.jar
OBROTY=${OBROTY:-40}
PRZERWA=${PRZERWA:-120}

mkdir -p "$ROBOCZY"
[ -f "$EWID_SKAS" ] || printf 'czas\tplik\trozmiar_b\tzrodlo_tekstu\tznakow\n' > "$EWID_SKAS"
[ -f "$EWID_NIEUD" ] || printf 'czas\tplik\tpowod\n' > "$EWID_NIEUD"

log() { printf '%s %s\n' "$(date -Is)" "$*"; }

# Katalogi wyłączone z pracy (cudze biegi produkujące pliki).
pomijany() {
  case "$1" in
    */lokalne/mazowieckie/*) return 0 ;;
  esac
  return 1
}

# Katalogi, w których wolno wyciągać tekst, ale nie wolno kasować PDF-a
# (inny bieg nadal dokłada i przerabia tam pliki).
kasowanie_wzbronione() {
  case "$1" in
    */eli-dociag-20260917/*) return 0 ;;
  esac
  return 1
}

znaki() { tr -cd '[:alnum:]' < "$1" 2>/dev/null | wc -c; }

# Ucina ogon z bajtów zerowych, którym serwer dopchał urwane pobranie,
# a potem odtwarza tablicę odsyłaczy. Oryginał zostaje w koszu.
napraw_pliku() {
  local pdf="$1"
  python3 - "$pdf" <<'PY' || return 1
import sys
s = open(sys.argv[1], 'rb').read()
o = s.rstrip(b'\x00')
if len(o) == len(s) or not o:
    sys.exit(1)
open(sys.argv[1], 'wb').write(o)
PY
  qpdf --replace-input --qdf "$pdf" >/dev/null 2>&1
  [ -f "$pdf.~qpdf-orig" ] && "$RM" -- "$pdf.~qpdf-orig" >/dev/null 2>&1
  pdfinfo "$pdf" 2>/dev/null | grep -q '^Pages:'
}

ocr_pliku() {
  local pdf="$1" txt="$2"
  local stron dpi
  stron=$(pdfinfo "$pdf" 2>/dev/null | awk '/^Pages:/{print $2}')
  [ -z "$stron" ] && return 1
  if [ "$stron" -gt 400 ]; then
    grep -qF "	$pdf	" "$EWID_NIEUD" && return 1
    printf '%s\t%s\tza duzy do OCR na procesorze: %s stron\n' \
      "$(date -Is)" "$pdf" "$stron" >> "$EWID_NIEUD"
    return 1
  fi
  dpi=300; [ "$stron" -gt 150 ] && dpi=200
  local kat; kat=$(mktemp -d "$ROBOCZY/ocr.XXXXXX") || return 1
  if ! pdftoppm -r "$dpi" -png "$pdf" "$kat/s" 2>/dev/null; then
    rm -rf "$kat"; return 1
  fi
  local ile; ile=$(find "$kat" -name 's-*.png' | wc -l)
  [ "$ile" -eq 0 ] && { rm -rf "$kat"; return 1; }
  find "$kat" -name 's-*.png' -print0 \
    | xargs -0 -P 6 -I{} tesseract {} {} -l pol --psm 6 txt 2>/dev/null
  : > "$txt"
  local s
  while IFS= read -r s; do cat "$s" >> "$txt"; printf '\n' >> "$txt"; done \
    < <(find "$kat" -name 's-*.txt' | sort)
  rm -rf "$kat"
  [ -s "$txt" ]
}

# Ostatnia deska: Tika czyta plik po zawartości, nie po rozszerzeniu.
# Ratuje pliki, które są .pdf tylko z nazwy (np. dokumenty Worda).
tika_pliku() {
  local plik="$1" txt="$2"
  java -jar "$TIKA" --text "$plik" > "$txt" 2>/dev/null
  [ -s "$txt" ]
}

przerob() {
  local pdf="$1"
  local txt="${pdf%.pdf}.txt"
  [ -s "$txt" ] && return 0
  pomijany "$pdf" && return 0
  # pomiń podkładki zerowej długości — cudzy bieg dopiero je wypełnia
  [ -s "$pdf" ] || return 0
  # pomiń pliki dopiero co zapisane przez cudzy bieg
  [ -n "$(find "$pdf" -mmin -2 2>/dev/null)" ] && return 0

  local zrodlo="" n=0
  pdftotext -layout "$pdf" "$txt" 2>/dev/null
  [ -f "$txt" ] && n=$(znaki "$txt")
  if [ "${n:-0}" -ge "$PROG_ZNAKOW" ]; then
    zrodlo=pdftotext
  else
    rm -f "$txt"
    if ocr_pliku "$pdf" "$txt"; then n=$(znaki "$txt"); else n=0; fi
    if [ "${n:-0}" -ge "$PROG_ZNAKOW" ]; then
      zrodlo=ocr
    else
      rm -f "$txt"
      if napraw_pliku "$pdf"; then
        pdftotext -layout "$pdf" "$txt" 2>/dev/null
        [ -f "$txt" ] && n=$(znaki "$txt") || n=0
        if [ "${n:-0}" -ge "$PROG_ZNAKOW" ]; then
          zrodlo=naprawa-pdftotext
        else
          rm -f "$txt"
          if ocr_pliku "$pdf" "$txt"; then n=$(znaki "$txt"); else n=0; fi
          [ "${n:-0}" -ge "$PROG_ZNAKOW" ] && zrodlo=naprawa-ocr
        fi
      fi
    fi
  fi

  if [ -z "$zrodlo" ]; then
    rm -f "$txt"
    if tika_pliku "$pdf" "$txt"; then n=$(znaki "$txt"); else n=0; fi
    [ "${n:-0}" -ge "$PROG_ZNAKOW" ] && zrodlo=tika
  fi

  if [ -z "$zrodlo" ]; then
    rm -f "$txt"
    grep -qF "	$pdf	" "$EWID_NIEUD" && return 1
    printf '%s\t%s\tbez tekstu: pdftotext, OCR, naprawa i Tika bez wyniku\n' \
      "$(date -Is)" "$pdf" >> "$EWID_NIEUD"
    log "NIEUDANY $pdf"
    return 1
  fi

  log "TEKST $zrodlo ${n}zn $pdf"
  if kasowanie_wzbronione "$pdf"; then
    return 0
  fi
  local rozm; rozm=$(stat -c %s "$pdf" 2>/dev/null || echo 0)
  if "$RM" -- "$pdf" 2>/dev/null; then
    printf '%s\t%s\t%s\t%s\t%s\n' "$(date -Is)" "$pdf" "$rozm" "$zrodlo" "$n" >> "$EWID_SKAS"
    log "SKASOWANY $pdf"
  fi
  return 0
}

obrot=0
while [ "$obrot" -lt "$OBROTY" ]; do
  obrot=$((obrot + 1))
  zrobione=0
  log "--- obrót $obrot ---"
  while IFS= read -r pdf; do
    przerob "$pdf" && zrobione=$((zrobione + 1))
  done < <(find "$KORZEN" -name '*.pdf' -not -path '*/lokalne/mazowieckie/*' | sort)
  pozostalo=$(find "$KORZEN" -name '*.pdf' -not -path '*/lokalne/mazowieckie/*' \
    -exec bash -c '[ -s "${1%.pdf}.txt" ] || echo x' _ {} \; | wc -l)
  log "obrót $obrot zamknięty, PDF-ów bez tekstu: $pozostalo"
  [ "$obrot" -lt "$OBROTY" ] && sleep "$PRZERWA"
done
log "bieg zakończony"
