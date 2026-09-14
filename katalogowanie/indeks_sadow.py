#!/usr/bin/env python3
"""Indeks orzeczen wedlug konkretnego sadu, nie tylko rodzaju organu.

Wyciag dzieli orzeczenia na dwanascie rodzajow organu. To za malo na drzewo
repozytorium: uzytkownik ma wejsc w Sad Okregowy w Bialymstoku, a nie w worek
z ponad stu szescdziesiecioma tysiacami orzeczen sadow okregowych.

Skrypt laczy znormalizowana nazwe sadu z kazdego orzeczenia z drzewem
sadownictwa z bazy instytucji i pokazuje, ile orzeczen da sie przypiac do
konkretnej jednostki, a ile zostaje bez dopasowania.
"""
import collections
import json
import os
import re
import subprocess
import sys

WYCIAG = "/danaco/projekty/danaco-lex/zrodla/wyciag"


def normalizuj(nazwa):
    """Sprowadza nazwe sadu do postaci porownywalnej: bez ogonkow, bez interpunkcji."""
    if not nazwa:
        return ""
    t = str(nazwa).lower()
    for a, b in zip("ąćęłńóśźż", "acelnoszz"):
        t = t.replace(a, b)
    t = re.sub(r"[^a-z0-9 ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def main():
    sady = [json.loads(l) for l in
            open(os.path.join(WYCIAG, "taksonomia", "sady.jsonl"), encoding="utf-8")
            if l.strip()]
    wg_nazwy = {normalizuj(s["nazwa"]): s for s in sady}
    print(f"sadow w taksonomii: {len(sady)}")

    kat = os.path.join(WYCIAG, "powiazania")
    pliki = sorted(p for p in os.listdir(kat) if p.startswith("orzeczenia_sad_norm"))
    licz = collections.Counter()
    n = 0
    for p in pliki:
        for l in subprocess.run(["zstd", "-d", "-c", os.path.join(kat, p)],
                                capture_output=True, text=True).stdout.split("\n"):
            if not l.strip():
                continue
            d = json.loads(l)
            licz[d.get("sad_norm") or "_brak"] += 1
            n += 1
        print(f"  wczytano {n:,}".replace(",", " ")); sys.stdout.flush()

    dopasowane = niedopasowane = 0
    wynik = []
    braki = collections.Counter()
    for nazwa, ile in licz.items():
        s = wg_nazwy.get(normalizuj(nazwa))
        if s:
            dopasowane += ile
            wynik.append({"sad_norm": nazwa, "jednostka_id": s["id"],
                          "nazwa_urzedowa": s["nazwa"], "szczebel": s["szczebel"],
                          "miejscowosc": s["miejscowosc"], "orzeczen": ile})
        else:
            niedopasowane += ile
            braki[nazwa] = ile
            wynik.append({"sad_norm": nazwa, "jednostka_id": None,
                          "nazwa_urzedowa": None, "szczebel": None,
                          "miejscowosc": None, "orzeczen": ile})

    wynik.sort(key=lambda x: -x["orzeczen"])
    with open(os.path.join(WYCIAG, "indeks-sadow.jsonl"), "w", encoding="utf-8") as f:
        for w in wynik:
            f.write(json.dumps(w, ensure_ascii=False) + "\n")

    print(f"\nroznych nazw sadow w orzeczeniach: {len(licz):,}".replace(",", " "))
    print(f"orzeczen razem:        {n:,}".replace(",", " "))
    print(f"przypiete do jednostki: {dopasowane:,} ({dopasowane*100//n} %)".replace(",", " "))
    print(f"bez dopasowania:        {niedopasowane:,} ({niedopasowane*100//n} %)".replace(",", " "))
    print("\n12 najliczniejszych nazw bez dopasowania:")
    for nazwa, ile in braki.most_common(12):
        print(f"  {str(nazwa)[:56]:58s} {ile:>9,}".replace(",", " "))

    json.dump({"nazw_sadow": len(licz), "orzeczen": n, "przypiete": dopasowane,
               "bez_dopasowania": niedopasowane,
               "najliczniejsze_braki": dict(braki.most_common(40))},
              open(os.path.join(WYCIAG, "METRYKA-indeks-sadow.json"), "w"),
              ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
