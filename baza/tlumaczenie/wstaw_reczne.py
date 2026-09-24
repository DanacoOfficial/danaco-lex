#!/usr/bin/env python3
"""Wstawia do biblioteki przekłady wykonane bez podów — przez model Claude w sesji roboczej.

Przekład leży w `tlumaczenia/reczne/<ścieżka w bibliotece>.pl.txt` (sam tekst polski treści).
Plik biblioteki dostaje tę samą postać co przy przekładzie z podów (`wstaw_tlumaczenia.py`):
metryczka bez zmian plus `Język oryginału:` i `Tłumaczenie:`, pod `Treść:` przekład, pod
`Treść oryginalna (<język>):` oryginał bez zmian. Przed wstawieniem ten sam sprawdzian
liczb i długości; plik, który go nie przejdzie, zostaje i idzie do wykazu z powodem.
Plik sprzed wstawienia schodzi do katalogu zdjętych (zasada 7 opisu biblioteki).

    python-lex baza/tlumaczenie/wstaw_reczne.py [--wykonaj]
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pody
import przygotuj_paczki as pp
import wstaw_tlumaczenia as wt

RECZNE = pody.KATALOG / "reczne"
MODEL = "Claude Opus 5.5 (Anthropic)"
NAZWY = {"en": "angielski", "fr": "francuski", "de": "niemiecki", "uk": "ukraiński", "ru": "rosyjski",
         "az": "azerski", "ro": "rumuński", "hy": "ormiański", "ka": "gruziński"}


def jezyk(tresc: str) -> str:
    probka = tresc[:20000]
    litery = sum(c.isalpha() for c in probka) or 1
    if len(re.findall(r"[Ѐ-ӿ]", probka)) > 0.3 * litery:
        uk = sum(probka.count(z) for z in "іїєґІЇЄҐ")
        ru = sum(probka.count(z) for z in "ыэёъЫЭЁЪ")
        return "uk" if uk >= ru else "ru"
    for kod, wzor in (("hy", r"[԰-֏]"), ("ka", r"[Ⴀ-ჿ]")):
        if len(re.findall(wzor, probka)) > 0.3 * litery:
            return kod
    if len(re.findall(r"[əğışƏĞİŞ]", probka)) > 0.01 * litery:
        return "az"
    if len(re.findall(r"[ășțĂȘȚ]", probka)) > 0.01 * litery:
        return "ro"
    licz = pp.jezyki(probka)
    return max(("en", "fr", "de"), key=lambda j: licz[j])


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--zastap", type=Path, help="wykaz ścieżek, których wadliwy przekład z podów zastępuje się ręcznym")
    a.add_argument("--poprawka", action="store_true",
                   help="przy --zastap: przekład z podów tylko poprawiony, więc zostaje jego dawny opis "
                        "„Tłumaczenie:” z dopiskiem o poprawkach")
    arg = a.parse_args()
    do_zastapienia = set()
    if arg.zastap:
        do_zastapienia = {w.split("\t")[0] for w in arg.zastap.read_text(encoding="utf-8").splitlines() if w.strip()}
    dzis = datetime.now(ZoneInfo("Europe/Warsaw"))
    wt.ZDJETE.mkdir(parents=True, exist_ok=True)
    wstawione, odrzucone, pominiete = 0, [], 0
    with open(wt.ZDJETE / "MANIFEST.tsv", "a", encoding="utf-8") as manifest:
        for plik_pl in sorted(RECZNE.rglob("*.pl.txt")):
            wzgl = str(plik_pl.relative_to(RECZNE))[:-len(".pl.txt")] + ".txt"
            sciezka = pp.BIBLIOTEKA / wzgl
            if not sciezka.is_file():
                odrzucone.append(f"{wzgl}\tbrak-pliku")
                continue
            tekst = sciezka.read_text(encoding="utf-8")
            zastapienie = f"\n{wt.ZNACZNIK_ORYGINALU} (" in tekst
            if zastapienie and wzgl not in do_zastapienia:
                pominiete += 1
                continue
            dawny_opis = None
            if zastapienie:
                # Opis przekładu sprzed pierwszej poprawki: z kopii zdjętej, gdy plik już raz poprawiano.
                for zrodlo in (wt.ZDJETE / "zastapione-przeklady" / wzgl, sciezka):
                    if zrodlo.is_file():
                        m = re.search(r"^Tłumaczenie: (.*)$", zrodlo.read_text(encoding="utf-8"), flags=re.MULTILINE)
                        if m and MODEL not in m.group(1):
                            dawny_opis = m.group(1)
                            break
                # Przekład z podów był wadliwy (np. ucięty): oryginał zostaje, polska treść idzie na nowo.
                i = tekst.find(f"\n{wt.ZNACZNIK_ORYGINALU} (")
                k = tekst.find("):\n", i)
                tresc = tekst[k + 3:].rstrip()
                tekst = tekst[:tekst.find("\nTreść:")]
                tekst = re.sub(r"^(Język oryginału|Tłumaczenie): .*\n?", "", tekst, flags=re.MULTILINE) + "\nTreść:"
            else:
                _, tresc = pp.tresc_i_metryczka(sciezka)
                tresc = tresc.rstrip()
            przeklad = wt.oczysc(plik_pl.read_text(encoding="utf-8"))
            kod = jezyk(tresc)
            # Treść w dwóch językach (np. streszczenie czeskie i azerskie): nazwę podaje plik obok.
            opis_jezyka = plik_pl.with_name(plik_pl.name[:-len(".pl.txt")] + ".jezyk")
            if opis_jezyka.is_file():
                kod = "inny"
            wady = [w for w in wt.sprawdz_fragment(tresc, przeklad, kod if kod in ("en", "fr", "de") else "en",
                                                   False) if not w.startswith(("akapity", "formula"))]
            if kod not in ("en", "fr", "de"):
                wady = [w for w in wady if not w.startswith(("za-", "nieprzetlumaczone"))]
            if wady:
                odrzucone.append(f"{wzgl}\t{' '.join(wady)}")
                continue
            nazwa = opis_jezyka.read_text(encoding="utf-8").strip() if kod == "inny" else NAZWY.get(kod, kod)
            glowa = tekst[:tekst.find("\nTreść:")]
            koniec = glowa.find("\n\n")
            koniec = len(glowa) if koniec < 0 else koniec
            naglowek = f"Język oryginału: {nazwa}\nTłumaczenie: nieurzędowe ({MODEL}, {dzis:%d.%m.%Y})"
            if zastapienie and arg.poprawka and dawny_opis:
                naglowek = f"Język oryginału: {nazwa}\nTłumaczenie: {dawny_opis}; poprawki: {MODEL}, {dzis:%d.%m.%Y}"
            nowy = (glowa[:koniec] + "\n" + naglowek + glowa[koniec:] + f"\nTreść:\n{przeklad}"
                    + f"\n\n{wt.ZNACZNIK_ORYGINALU} ({nazwa}):\n{tresc}\n")
            if not arg.wykonaj:
                wstawione += 1
                continue
            cel = wt.ZDJETE / ("zastapione-przeklady" if zastapienie else "") / wzgl
            cel.parent.mkdir(parents=True, exist_ok=True)
            tymczasowy = wt.ZDJETE.parent / f".reczne-{os.getpid()}.tmp"
            tymczasowy.write_text(nowy, encoding="utf-8")
            if not cel.exists():
                os.link(sciezka, cel)
            os.replace(tymczasowy, sciezka)
            rodzaj_wpisu = "tlumaczenie-reczne-zastapienie" if zastapienie else "tlumaczenie-reczne"
            if zastapienie and arg.poprawka and dawny_opis:
                rodzaj_wpisu = "tlumaczenie-poprawka"
            manifest.write(f"{rodzaj_wpisu}\t{wzgl}\t{cel}\t{wzgl}\tprzekład {kod}->pl ({MODEL})\n")
            wstawione += 1
    (pody.KATALOG / "RECZNE-ODRZUCONE.tsv").write_text("\n".join(odrzucone) + "\n", encoding="utf-8")
    print(f"wstawione {wstawione}, odrzucone {len(odrzucone)}, już wstawione {pominiete}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
