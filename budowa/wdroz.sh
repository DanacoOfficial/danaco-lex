#!/usr/bin/env bash
# danaco-lex.pl — wdrozenie zbudowanej witryny jako nowego wydania.
# Uzycie: sudo bash wdroz.sh <nazwa-wydania>   (po `npm run build` w katalogu zrodel)
# Wydanie = .next/standalone + .next/static + public; dowiazanie current; restart uslugi;
# kontrola dostarczonego CSS na klasy warstwy komponentow (sam "Compiled" nic nie dowodzi).
# Sciezki po przeprowadzce katalogow (10.2026): wydania w /danaco-server/danaco-projects/danaco-lex-pl/releases,
# usluga danaco-lex-witryna startuje z releases/current (dowiazanie wzgledne).
set -euo pipefail
NAZWA="${1:?podaj nazwe wydania}"
PROJEKT=/danaco-server/danaco-projects/danaco-lex-pl
W=$PROJEKT/repositories/witryna/budowa/witryna
WYDANIA=$PROJEKT/releases
WYDANIE="$(date +%Y-%m-%d)-$NAZWA"
R="$WYDANIA/$WYDANIE"
test -f "$W/.next/standalone/server.js" || { echo "brak buildu standalone w $W"; exit 1; }
POPRZEDNIE=$(readlink "$WYDANIA/current" || true)
[ "$(readlink "$WYDANIA/current" || true)" != "$WYDANIE" ] || { echo "wydanie $WYDANIE jest biezace — podaj inna nazwe"; exit 1; }
rm -rf "$R"; mkdir -p "$R"
cp -a "$W/.next/standalone/." "$R/"
mkdir -p "$R/.next/static"; cp -a "$W/.next/static/." "$R/.next/static/"
cp -a "$W/public" "$R/public"
# Wlasnosc jak pozostale wydania; usluga (danaco-lex, grupa danaco-projekty) tylko czyta.
chown -R admin:danaco-projekty "$R"
# Next.js dzieli CSS na kilka plikow — kontrola obejmuje wszystkie.
C=$(find "$R/.next/static" -name '*.css' | tr '\n' ' ')
for k in lx-pojemnik hero__tytul btn-hero naglowek; do
  n=$(cat $C | grep -o "\.$k" | wc -l); [ "$n" -gt 0 ] || { echo "BRAK klasy .$k w dostarczonym CSS — wdrozenie przerwane"; exit 2; }
done
echo "CSS: $(du -ch $C | tail -1 | cut -f1), klasy warstwy komponentow obecne"
przelacz() { ln -sfn "$1" "$WYDANIA/current"; }
przelacz "$WYDANIE"
systemctl restart danaco-lex-witryna; sleep 6
systemctl is-active danaco-lex-witryna >/dev/null || { echo "usluga nie wstala — powrot do $POPRZEDNIE"; przelacz "$POPRZEDNIE"; systemctl restart danaco-lex-witryna; exit 3; }
KOD=$(curl -sS -o /dev/null -w '%{http_code}' https://danaco-lex.pl/)
[ "$KOD" = "200" ] || { echo "strona glowna $KOD — powrot do $POPRZEDNIE"; przelacz "$POPRZEDNIE"; systemctl restart danaco-lex-witryna; exit 4; }
echo "wdrozone: $R (poprzednie: $POPRZEDNIE)"
# Porzadek: zostaja 2 ostatnie wydania (biezace + jedno do wycofania); rm przenosi do kosza.
find "$WYDANIA" -mindepth 1 -maxdepth 1 -type d -printf '%T@ %p\n' | sort -rn | tail -n +3 | cut -d' ' -f2- \
  | while read -r stare; do [ "$(basename "$stare")" = "$(readlink "$WYDANIA/current")" ] || rm -rf "$stare"; done
