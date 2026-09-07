#!/usr/bin/env bash
# Trzy prawdziwe biegi wyszukiwarki kontem testowym — material na strone /przyklady.
W=https://danaco-lex.pl; C=/tmp/lex-c-root.txt; OUT=/tmp/przyklady.json; echo "[" > $OUT; i=0
for P in "czy pracodawca może wypowiedzieć umowę o pracę na czas nieokreślony bez podania przyczyny" "kiedy klauzula w umowie z konsumentem jest niedozwolona i jakie są tego skutki" "komu przysługuje zachowek i jak liczy się jego wysokość"; do
  i=$((i+1)); [ $i -gt 1 ] && echo "," >> $OUT
  curl -s -b $C -m 300 -X POST $W/api/szukaj -H 'Content-Type: application/json' -H "Origin: $W" -d "$(python3 -c "import json,sys; print(json.dumps({'pytanie': sys.argv[1], 'zakres':'wszystko'}))" "$P")" | python3 -c "
import json,sys; d=json.load(sys.stdin); d['pytanie']=sys.argv[1]; print(json.dumps(d, ensure_ascii=False))" "$P" >> $OUT
done
echo "]" >> $OUT; python3 -c "
import json; d=json.load(open('/tmp/przyklady.json'))
for x in d: print(x['pytanie'][:60], '|', 'zdan', len(x.get('wynik',{}).get('odpowiedz',[])), 'zapytan', len(x.get('wynik',{}).get('zapytania',[])), 'blad' if 'blad' in x else 'ok')"
