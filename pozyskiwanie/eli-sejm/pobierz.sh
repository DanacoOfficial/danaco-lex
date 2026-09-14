#!/bin/bash
# Pobieranie tresci aktow z rejestru ELI Sejmu.
#
# Ustalenia z pomiaru, ktore ten skrypt respektuje:
#  - serwer nie zglasza limitu tempa i nie odrzucil zadnego z 1000 zadan przy P=128,
#    ale zwraca sporadyczne HTTP 500 i pliki zerowej dlugosci bez sygnalu bledu,
#    wiec kazde pobranie ma ponowienia i kontrole rozmiaru po fakcie;
#  - zapora serwera potrafi oddac strone z wyzwaniem JavaScript z kodem 200
#    i rozmiarem ponizej 10 kB — taka odpowiedz jest tu odrzucana;
#  - kompresja HTTP nie dziala, wiec objetosc to objetosc.
#
# Uzycie: pobierz.sh <wykaz-adresow> <katalog-docelowy> [rownoleglosc]
set -uo pipefail

WYKAZ="${1:?podaj wykaz adresow}"
CEL="${2:?podaj katalog docelowy}"
P="${3:-32}"
MIN_BAJTOW=${MIN_BAJTOW:-900}

mkdir -p "$CEL"
LOG="$CEL/.pobieranie.log"
BLEDY="$CEL/.bledy.txt"
: > "$BLEDY"

pobierz_jeden() {
  local url="$1"
  # Sciezka docelowa odtwarza uklad rejestru: <publikator>/<rok>/<plik>
  local ogon="${url#*/eli/acts/}"
  local publ rok plik
  publ="${ogon%%/*}"; ogon="${ogon#*/}"
  rok="${ogon%%/*}";  ogon="${ogon#*/}"
  plik="${url##*/}"
  [ "$plik" = "text.html" ] && plik="${ogon%%/*}.html"
  local kat="$CEL/$publ/$rok"
  local cel="$kat/$plik"
  [ -s "$cel" ] && return 0
  mkdir -p "$kat"
  if ! curl -sS -f -L --retry 4 --retry-all-errors --retry-delay 2 \
        --max-time 180 --connect-timeout 20 \
        -A 'DanacoLEX/2.0 (kontakt: dnaharnowicz@danaco-group.pl)' \
        -o "$cel" "$url"; then
    printf 'POBRANIE\t%s\n' "$url" >> "$BLEDY"; rm -f "$cel"; return 1
  fi
  local rozmiar
  rozmiar=$(stat -c %s "$cel" 2>/dev/null || echo 0)
  if [ "$rozmiar" -lt "$MIN_BAJTOW" ]; then
    # Zaslepka, pusta odpowiedz albo strona zapory — nie jest trescia aktu.
    if grep -qs 'support ID\|Please enable JavaScript' "$cel"; then
      printf 'ZAPORA\t%s\n' "$url" >> "$BLEDY"
    else
      printf 'ZA_MALY\t%s\t%s\n' "$rozmiar" "$url" >> "$BLEDY"
    fi
    rm -f "$cel"; return 1
  fi
  return 0
}
export -f pobierz_jeden
export CEL BLEDY MIN_BAJTOW

echo "start: $(date -Is)  wykaz: $(wc -l < "$WYKAZ") adresow  rownoleglosc: $P" | tee -a "$LOG"
xargs -a "$WYKAZ" -d '\n' -n 1 -P "$P" bash -c 'pobierz_jeden "$0"' >/dev/null 2>&1
echo "koniec: $(date -Is)" | tee -a "$LOG"
echo "plikow: $(find "$CEL" -type f ! -name '.*' | wc -l)  objetosc: $(du -sh "$CEL" | cut -f1)" | tee -a "$LOG"
echo "bledow: $(wc -l < "$BLEDY")" | tee -a "$LOG"
[ -s "$BLEDY" ] && cut -f1 "$BLEDY" | sort | uniq -c | sort -rn | head | tee -a "$LOG"
exit 0
