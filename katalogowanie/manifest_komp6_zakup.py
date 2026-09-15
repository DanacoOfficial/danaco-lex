#!/usr/bin/env python3
"""Dopisuje zakupione komentarze (komentarze-zakup-2026.jsonl.zst) do komponentu 6 manifestu.

Uruchamiany po zakończeniu segmentacji. Czyta METRYKA-komentarze-zakup-2026.json, liczy wiersze
nowego pliku strumieniowo, ustawia kanoniczny_plik jako sumę obu plików (" + "), liczba_rekordow =
stara baza + zakup, stan = "kompletny" (jeśli metryka nie zgłasza nieprzeparsowanych ksiąg) albo
"dopływa". Aktualizuje MANIFEST-BAZY.json i .md, potem uruchamia buduj_baze.py --policz.
Nic nie kasuje w zrodla/.
"""
import json
import subprocess
import sys

J = "zrodla/wyciag/MANIFEST-BAZY.json"
M = "dokumentacja/MANIFEST-BAZY.md"
# Ścieżki w drzewie źródeł (decyzja 36); stare ścieżki w wyciag/pismiennictwo/ to dowiązania.
STARY = "zrodla/06-komentarze/jednostki/komentarze.0001.jsonl.zst"
NOWY = "zrodla/06-komentarze/jednostki/komentarze-zakup-2026.jsonl.zst"
METRYKA = "zrodla/06-komentarze/jednostki/METRYKA-komentarze-zakup-2026.json"
LINIE = "zrodla/05-linie-orzecznicze/jednostki/linie.0001.jsonl.zst"


def policz_zst(sciezka):
    proc = subprocess.Popen(["zstd", "-dc", sciezka], stdout=subprocess.PIPE)
    n = sum(1 for b in proc.stdout if b.strip())
    proc.wait()
    return n


def main():
    nowych = policz_zst(NOWY)
    starych = policz_zst(STARY)
    metryka = json.load(open(METRYKA, encoding="utf-8")) if len(sys.argv) < 2 else json.load(open(sys.argv[1]))
    nieprzeparsowane = metryka.get("nieprzeparsowane") or metryka.get("bledy") or []
    stan = "kompletny" if not nieprzeparsowane else "dopływa"
    razem = starych + nowych
    d = json.load(open(J, encoding="utf-8"))
    for k in d.get("komponenty", []):
        if k.get("id") == 6:
            k["kanoniczny_plik"] = f"{STARY} + {NOWY}"
            k["liczba_rekordow"] = razem
            k["stan"] = stan
            k.setdefault("czesci", {})["zakup_2026"] = {
                "plik": NOWY, "rekordow": nowych, "metryka": METRYKA,
                "publikacji": metryka.get("publikacji"), "nieprzeparsowane": nieprzeparsowane,
            }
            k["uwagi"] = (k.get("uwagi", "") + f" Segmentacja zakupionych ksiąg wykonana: +{nowych} jednostek "
                          f"(komentarze-zakup-2026), razem {razem}.").strip()
    json.dump(d, open(J, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    wiersze = open(M, encoding="utf-8").read().split("\n")
    for i, l in enumerate(wiersze):
        if l.startswith("| 6 |"):
            kom = l.split("|")
            # kolumny: '', nr, nazwa, plik, liczba, naprawy, stan, uwagi, ''
            if len(kom) >= 8:
                kom[3] = f" `{STARY}` + `{NOWY}` "
                kom[4] = f" {razem:,} ".replace(",", " ")
                kom[6] = f" {stan} "
                kom[7] = kom[7].rstrip() + f" Zakup 2026: +{nowych:,} jednostek posegmentowanych per artykuł. ".replace(",", " ")
                wiersze[i] = "|".join(kom)
    open(M, "w", encoding="utf-8").write("\n".join(wiersze))
    print(json.dumps({"stare": starych, "nowe": nowych, "razem": razem, "stan": stan}, ensure_ascii=False))
    r = subprocess.run([sys.executable, "katalogowanie/buduj_baze.py", "--policz"], capture_output=True, text=True)
    print(r.stdout, r.stderr, "policz rc", r.returncode)


if __name__ == "__main__":
    main()
