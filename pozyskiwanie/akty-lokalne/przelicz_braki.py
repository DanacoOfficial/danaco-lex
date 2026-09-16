"""Przeliczenie strony skladu: deklaracje z wykazow, stan z katalogow tu i teraz.

Deklaracja to liczba ROZNYCH adresow publikacyjnych w wykazie rocznym, nie liczba
jego wierszy. Wykaz potrafi wymienic ten sam adres dwa razy (opolskie 2009 - 28 razy)
oraz nosic wiersze z pozycja 0 (slaskie 2026 - 25 wierszy). Liczenie wierszy
pokazywalo wtedy brak, ktorego nie ma, bo jednemu adresowi odpowiada jeden plik.
"""
import json
from collections import defaultdict
from pathlib import Path

K = Path('/danaco/projekty/danaco-lex')
S = K / 'zrodla/00-tekst-jednolity/DzUrzWoj'
W = K / 'zrodla/01-akty-prawne/lokalne'


def klucz(i):
    vol = i.get('volume') or 0
    return f"{i['pos']:05d}" if not vol else f"{vol}-{i['pos']:05d}"


dekl = defaultdict(int)
for f in (K / 'kontrola/prawo-miejscowe-braki-przeliczone.tsv', K / 'dzienniki/prawo-miejscowe-braki.tsv'):
    if not f.exists():
        continue
    for w in f.read_text().splitlines()[1:]:
        c = w.split('\t')
        if len(c) < 5 or not c[1].isdigit():
            continue
        if int(c[2]) > 0:
            dekl[(c[0], c[1])] = max(dekl[(c[0], c[1])], int(c[2]))

wiersze = []
for (woj, rok), d in dekl.items():
    wykaz = W / woj / rok / '_wykaz.json'
    uwaga = 'przeliczone-skladem'
    if wykaz.exists():
        items = json.loads(wykaz.read_text()).get('items') or []
        adresy = {klucz(i) for i in items}
        if len(adresy) != d:
            uwaga = f'wykaz-{len(items)}-wierszy-{len(adresy)}-adresow'
        d = len(adresy)
    kat = S / woj / rok
    mam = sum(1 for _ in kat.glob('*.txt')) if kat.is_dir() else 0
    if d - mam > 0:
        wiersze.append((woj, rok, d, mam, d - mam, uwaga))

wiersze.sort(key=lambda x: -x[4])
out = K / 'dzienniki/prawo-miejscowe-braki-swieze.tsv'
with out.open('w') as f:
    f.write("wojewodztwo\trok\tdeklarowane\tw_skladzie\tbrak\tuwaga\n")
    for w in wiersze:
        f.write("\t".join(map(str, w)) + "\n")
print("rocznikow z brakiem:", len(wiersze), "brakuje:", sum(w[4] for w in wiersze))
for w in wiersze[:12]:
    print(f"  {w[0]:20} {w[1]} brak {w[4]:6d} z {w[2]:6d}")
