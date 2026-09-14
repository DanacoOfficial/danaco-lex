#!/usr/bin/env python3
"""Kolejka tez do przegladu recznego.

Zasada nadrzedna, rozstrzygnieta przez Operatora: BRAMKA NIE ODRZUCA. To, co
bramka wskaze, trafia do przegladu czlowieka — nigdy do kosza. Poprzednia bramka
odrzucala na sztywno i przez to wyrzucila 33 354 prawdziwe tezy, a przepuscila
wyciete fragmenty uzasadnienia.

Kryteria kierowania do przegladu:

  ponizej-150-znakow   Teza krotsza niz 150 znakow. Teza jest zdaniem
                       normatywnym; ponizej tej dlugosci zwykle jest urwana
                       albo jest etykieta, nie teza.

  bez-aktu-prawnego    Tresc tezy nie powoluje zadnego aktu ani przepisu.
                       Teza bez podstawy prawnej moze byc opisem stanu
                       faktycznego, a nie wykladnia.

  imiona-stron         Tresc niesie oznaczenia stron (inicjaly z kropkami,
                       "powodka", "pozwany" z oznaczeniem). Teza uogolnia, wiec
                       nie wymienia stron konkretnej sprawy — jesli wymienia,
                       jest przepisana z uzasadnienia.

  wielokropek          Tresc zawiera wielokropek. To niemal pewny slad ciecia
                       w polowie zdania, czyli urwanego cytatu.

Wynik: kolejka-tez-do-przegladu.jsonl — po wierszu na teze, z wykazem powodow.
Teza moze miec kilka powodow naraz; kolejnosc przegladu wyznacza ich liczba.
"""
import collections
import json
import os
import re
import sys

NAPRAWA = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa"
WEJSCIA = ["tezy-zebrane.jsonl", "tezy-przywrocone-po-zdjeciu-bramki.jsonl"]
WYJSCIE = os.path.join(NAPRAWA, "kolejka-tez-do-przegladu.jsonl")
PROG_DLUGOSCI = 150

# Powolanie przepisu: "art. 415", "§ 2", "ust. 3", skrot kodeksu, pozycja Dz.U.
RE_AKT = re.compile(
    r"art\.\s*\d|§\s*\d|ust\.\s*\d|\bk\.?[ckp]\.?[cpakw]?\.|\bKC\b|\bKPC\b|\bKK\b|\bKPK\b"
    r"|\bKPA\b|\bKSH\b|\bKRO\b|\bKKW\b|\bOP\b|Dz\.\s?U\.|ustaw[ayie]|rozporz[aą]dzeni",
    re.I)
# Inicjaly stron w postaci "A. K.", "D. S." — tak anonimizuje sady.
RE_INICJALY = re.compile(r"\b[A-ZŁŚŻŹĆŃÓĄĘ]\.\s?[A-ZŁŚŻŹĆŃÓĄĘ]\.")
# Oznaczenia stron z anonimizacja w nawiasie albo litera z kropka po roli.
RE_STRONA = re.compile(
    r"\b(pow[oó]d(?:ka)?|pozwan[ya]|oskar[żz]on[ya]|skar[żz][aą]c[ya]|wnioskodawc[ay]|"
    r"uczestnik|obwinion[ya])\b[^.]{0,20}\b[A-ZŁŚŻŹĆŃÓĄĘ]\.", re.I)
RE_WIELOKROPEK = re.compile(r"…|\.\.\.")


def powody(tresc):
    t = (tresc or "").strip()
    p = []
    if len(t) < PROG_DLUGOSCI:
        p.append("ponizej-150-znakow")
    if not RE_AKT.search(t):
        p.append("bez-aktu-prawnego")
    if RE_INICJALY.search(t) or RE_STRONA.search(t):
        p.append("imiona-stron")
    if RE_WIELOKROPEK.search(t):
        p.append("wielokropek")
    return p


def main():
    licz = collections.Counter()
    wg_pochodzenia = collections.defaultdict(collections.Counter)
    n = do_przegladu = 0
    rozklad_powodow = collections.Counter()
    with open(WYJSCIE, "w", encoding="utf-8") as w:
        for nazwa in WEJSCIA:
            sciezka = os.path.join(NAPRAWA, nazwa)
            if not os.path.exists(sciezka):
                continue
            for wiersz in open(sciezka, encoding="utf-8"):
                wiersz = wiersz.strip()
                if not wiersz:
                    continue
                d = json.loads(wiersz)
                n += 1
                p = powody(d.get("teza"))
                for x in p:
                    licz[x] += 1
                if p:
                    do_przegladu += 1
                    rozklad_powodow[len(p)] += 1
                    wg_pochodzenia[d.get("pochodzenie") or "?"]["do-przegladu"] += 1
                    w.write(json.dumps({
                        "danaco_id": d.get("danaco_id"),
                        "pochodzenie": d.get("pochodzenie"),
                        "pewnosc": d.get("pewnosc"),
                        "teza": d.get("teza"),
                        "powody_przegladu": p,
                        "wagi": len(p),
                    }, ensure_ascii=False) + "\n")
                else:
                    wg_pochodzenia[d.get("pochodzenie") or "?"]["czysta"] += 1
                if n % 250_000 == 0:
                    print(f"  ... {n:,}".replace(",", " ")); sys.stdout.flush()

    print(f"\ntez zbadanych:      {n:,}".replace(",", " "))
    print(f"do przegladu:       {do_przegladu:,}  ({do_przegladu*100//max(n,1)} %)".replace(",", " "))
    print(f"bez zastrzezen:     {n-do_przegladu:,}".replace(",", " "))
    print("\npowody (teza moze miec kilka naraz):")
    for k, v in licz.most_common():
        print(f"  {k:22s} {v:>9,}".replace(",", " "))
    print("\nile powodow na teze:")
    for k in sorted(rozklad_powodow):
        print(f"  {k} powod(y): {rozklad_powodow[k]:>9,}".replace(",", " "))
    print("\nwedlug pochodzenia:")
    for zr, c in sorted(wg_pochodzenia.items(), key=lambda x: -sum(x[1].values())):
        razem = sum(c.values())
        print(f"  {str(zr):22s} do przegladu {c['do-przegladu']:>8,} z {razem:>9,}"
              .replace(",", " "))
    json.dump({"tez": n, "do_przegladu": do_przegladu, "powody": dict(licz),
               "wedlug_pochodzenia": {k: dict(v) for k, v in wg_pochodzenia.items()}},
              open(os.path.join(NAPRAWA, "METRYKA-kolejka-tez.json"), "w"),
              ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
