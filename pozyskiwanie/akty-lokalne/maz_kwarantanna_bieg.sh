#!/bin/bash
# Petla wznawiajaca dociag kwarantanny mazowieckiego. Przed kazdym przejsciem
# odswieza z bazy wykaz pozycji, ktore maja juz tekst — katalog przekazania
# oproznia potok sprzatania, wiec sam nie wystarcza za slad pracy.
#
# Przejscie konczy sie takze wtedy, gdy czesc pozycji odpadla: serwis pod
# obciazeniem oddaje zamiast PDF-u krotka strone bledu, a trzy biegi
# mazowieckiego pracuja rownolegle. Takie pozycje wracaja w nastepnym przejsciu.
# Petla stoi dopiero, gdy nie ma juz czego brac albo gdy przejscie nic nie wnioslo.
cd /danaco/projekty/danaco-lex || exit 1
GOTOWE=dzienniki/maz-kwarantanna-gotowe.txt
WSZYSTKIE=$(grep -c . zrodla/kwarantanna/maz-braki.txt)

odswiez() {
  /danaco/programy/srodowiska/lex/bin/python - <<'PY' > "$GOTOWE".tmp 2>/dev/null && mv "$GOTOWE".tmp "$GOTOWE"
import psycopg
braki=[l.split() for l in open('zrodla/kwarantanna/maz-braki.txt') if l.split()]
lata=sorted({int(r) for r,_ in braki})
with psycopg.connect('dbname=lex user=lex_budowa host=127.0.0.1') as c:
    r=c.execute("""select a.rok,a.pozycja from prawo_miejscowe_budowa.akt_miejscowy a
                   join prawo_miejscowe_budowa.tekst_aktu t on t.akt_id=a.id
                   where a.wojewodztwo='mazowieckie' and a.rok=any(%s) and t.liczba_znakow>200""",(lata,)).fetchall()
ma={(x[0],x[1]) for x in r}
for rok,poz in braki:
    if (int(rok),int(poz)) in ma: print(f"{rok} {poz}")
PY
}

poprzednio=-1
for przejscie in $(seq 1 12); do
  odswiez
  gotowe=$(grep -c . "$GOTOWE" 2>/dev/null || echo 0)
  zostaje=$((WSZYSTKIE - gotowe))
  echo "$(date -Is) przejscie $przejscie: gotowych $gotowe, zostaje $zostaje"
  [ "$zostaje" -le 0 ] && { echo "$(date -Is) nie ma czego brac, koniec"; exit 0; }
  if [ "$gotowe" -le "$poprzednio" ]; then
    echo "$(date -Is) przejscie nic nie wnioslo, koniec; zostaje $zostaje"
    exit 0
  fi
  poprzednio=$gotowe
  KART=3 node pozyskiwanie/akty-lokalne/maz_kwarantanna_v2.js
  echo "$(date -Is) przerwa 180 s przed kolejnym przejsciem"
  sleep 180
done
