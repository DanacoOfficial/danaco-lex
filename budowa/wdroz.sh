#!/usr/bin/env bash
# danaco-lex.pl — wdrozenie zbudowanej witryny jako nowego wydania.
# Uzycie: sudo bash wdroz.sh <nazwa-wydania>   (po `npm run build` w katalogu zrodel)
# Wydanie = .next/standalone + .next/static + public; dowiazanie current; restart uslugi;
# kontrola dostarczonego CSS na klasy warstwy komponentow (sam "Compiled" nic nie dowodzi).
set -euo pipefail
NAZWA="${1:?podaj nazwe wydania}"
W=/srv/danaco/danaco-lex-pl/budowa/witryna
R="/srv/danaco/danaco-lex-pl/serwis/releases/$(date +%Y-%m-%d)-$NAZWA"
test -f "$W/.next/standalone/server.js" || { echo "brak buildu standalone w $W"; exit 1; }
POPRZEDNIE=$(readlink -f /srv/danaco/danaco-lex-pl/serwis/current || true)
rm -rf "$R"; mkdir -p "$R"
cp -a "$W/.next/standalone/." "$R/"
mkdir -p "$R/.next/static"; cp -a "$W/.next/static/." "$R/.next/static/"
cp -a "$W/public" "$R/public"
chown -R danaco-lex:danaco-lex "$R"
C=$(find "$R/.next/static" -name '*.css' | head -1)
for k in lx-pojemnik hero__tytul btn-hero naglowek; do
  n=$(grep -o "\.$k" "$C" | wc -l); [ "$n" -gt 0 ] || { echo "BRAK klasy .$k w dostarczonym CSS — wdrozenie przerwane"; exit 2; }
done
echo "CSS: $(du -h "$C" | cut -f1), klasy warstwy komponentow obecne"
ln -sfn "$R" /srv/danaco/danaco-lex-pl/serwis/current
systemctl restart danaco-lex-witryna; sleep 6
systemctl is-active danaco-lex-witryna >/dev/null || { echo "usluga nie wstala — powrot do $POPRZEDNIE"; ln -sfn "$POPRZEDNIE" /srv/danaco/danaco-lex-pl/serwis/current; systemctl restart danaco-lex-witryna; exit 3; }
KOD=$(curl -sS -o /dev/null -w '%{http_code}' https://danaco-lex.pl/)
[ "$KOD" = "200" ] || { echo "strona glowna $KOD — powrot do $POPRZEDNIE"; ln -sfn "$POPRZEDNIE" /srv/danaco/danaco-lex-pl/serwis/current; systemctl restart danaco-lex-witryna; exit 4; }
echo "wdrozone: $R (poprzednie: $POPRZEDNIE)"
# Porzadek: zostaja 2 ostatnie wydania (biezace + jedno do wycofania).
ls -1dt /srv/danaco/danaco-lex-pl/serwis/releases/*/ | tail -n +3 | xargs -r rm -rf
