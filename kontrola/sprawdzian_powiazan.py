#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Sprawdzian probki powiazan dopisanych biegiem powiazania-eli.

Dwa niezalezne sprawdziany na kazde powiazanie:
  1. odeslanie faktycznie stoi w rejestrze ELI po obu stronach (kategoria i kierunek),
  2. gdy eli_odnosnika rozni sie od ELI aktu docelowego, cel musi byc korzeniem
     lancucha wydan tego odnosnika (akty.akt.pozycje_lancucha).
Dodatkowo, gdy akt zmieniajacy ma tekst: czy tekst przywoluje adres publikacyjny celu.
"""
import json, random, re, sys
import psycopg

DSN = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
REJESTR = "/danaco/projekty/danaco-lex/ewidencja/poza-baza/kanaly/akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json"
PROBKA = int(sys.argv[1]) if len(sys.argv) > 1 else 200

rej = json.load(open(REJESTR, encoding="utf-8"))
con = psycopg.connect(DSN); cur = con.cursor()
cur.execute("""SELECT p.id, a.eli, b.eli, p.rola, p.eli_odnosnika
               FROM akty.powiazanie_aktu p
               JOIN akty.akt a ON a.id = p.akt_id
               JOIN akty.akt b ON b.id = p.akt_macierzysty_id
               WHERE p.zrodlo_odnosnika = 'eli-rejestr:references'""")
wiersze = cur.fetchall()
random.seed(20260916)
probka = random.sample(wiersze, min(PROBKA, len(wiersze)))

cur.execute("SELECT eli, pozycje_lancucha FROM akty.akt WHERE pozycje_lancucha <> '[]'::jsonb")
lanc = {}
for eli, l in cur.fetchall():
    korzen = next((i.get("eli") for i in l if i.get("rola") == "akt macierzysty"), eli)
    for i in l:
        if i.get("eli"):
            lanc.setdefault(i["eli"], korzen)
    lanc.setdefault(eli, korzen)

KAT = {"zmienia": ("Akty zmienione", "Akty zmieniające"),
       "tekst-jednolity": ("Tekst jednolity dla aktu", "Inf. o tekście jednolitym")}

bledy = []; tekst_potw = 0; tekst_sprawdzonych = 0
for pid, eli_a, eli_b, rola, eli_odn in probka:
    kat_wych, kat_przych = KAT[rola]
    ra = (rej.get(eli_a) or {}).get("references") or {}
    rb = (rej.get(eli_b) or {}).get("references") or {}
    w_rejestrze = (any(x.get("id") == eli_odn for x in ra.get(kat_wych, []))
                   or any(x.get("id") == eli_a for x in (rej.get(eli_odn) or {}).get("references", {}).get(kat_przych, [])))
    if not w_rejestrze:
        bledy.append((pid, eli_a, eli_b, rola, "odeslania nie ma w rejestrze")); continue
    if eli_odn != eli_b and lanc.get(eli_odn) != eli_b:
        bledy.append((pid, eli_a, eli_b, rola, f"cel nie jest korzeniem lancucha dla {eli_odn}")); continue
    if rola == "zmienia":
        cur.execute("SELECT tekst FROM akty.akt_tekst WHERE akt_id=(SELECT id FROM akty.akt WHERE eli=%s)", (eli_a,))
        r = cur.fetchone()
        if r and r[0]:
            tekst_sprawdzonych += 1
            t = re.sub(r"\s+", " ", r[0][:120000])
            # dopuszczamy dowolne wydanie z lancucha celu — akt zmieniajacy przywoluje
            # zwykle ostatni tekst jednolity, nie pozycje pierwotna
            wydania = {eli_odn, eli_b} | {e for e, k in lanc.items() if k == eli_b}
            if any(re.search(rf"poz\.?\s*{e.split('/')[2]}\b", t) for e in wydania):
                tekst_potw += 1

print(f"probka: {len(probka)}  bledow: {len(bledy)}")
for b in bledy[:20]:
    print("  ", b)
print(f"potwierdzenie w tresci aktu zmieniajacego: {tekst_potw}/{tekst_sprawdzonych}")
