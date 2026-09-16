#!/usr/bin/env python3
"""N9 — wczytanie odzyskanych tekstów aktów do `akty.akt_tekst`.

Agent N9 zastosował mapę zastąpień i wyłuskał teksty z PDF-ów: 1 105 aktów
dostało zastępnik lepszy od tego, co było (zaślepki HTML, pliki bez warstwy
liter). Produkt leży w `zrodla/01-akty-prawne/wykaz/akty-tekst-v3/`, ale do
bazy nie został wczytany.

Wczytujemy wyłącznie tam, gdzie werdykt N9 to `zysk`, a nowy plik da się
przeczytać. Postać zostaje `tekst ogloszony`; pochodzenie z OCR zapisuje `sposob_wydobycia`, gdy tekst
pochodzi z warstwy OCR. Jeżeli akt ma już wiersz tej postaci, jest zastępowany
tylko gdy nowy tekst jest dłuższy — krótszy nie jest poprawą.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/08_teksty_n9.py [--na-sucho]
"""
from __future__ import annotations

import collections
import json
import os
import sys
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
MAPA = KORZEN / "zrodla/01-akty-prawne/wykaz/akty-tekst-v3/n9-zastosowanie-mapy.jsonl"
V3 = KORZEN / "zrodla/01-akty-prawne/wykaz/akty-tekst-v3/akty-tekst-v3.jsonl"
DSN = os.environ.get("LEX_DSN") or "postgresql://lex_budowa@127.0.0.1/lex"


def kandydaci() -> dict[str, tuple[Path, str]]:
    """ELI → (plik z tekstem, postać). Późniejsze źródło wygrywa z wcześniejszym."""
    wynik: dict[str, tuple[Path, str]] = {}
    for linia in MAPA.open(encoding="utf-8"):
        if not linia.strip():
            continue
        r = json.loads(linia)
        if r.get("werdykt") != "zysk" or not r.get("tekst_po"):
            continue
        metoda = r.get("metoda") or ""
        sposob = "ocr" if "ocr" in metoda.lower() else None
        wynik[r["eli"]] = (Path(r["tekst_po"]), sposob)
    for linia in V3.open(encoding="utf-8"):
        if not linia.strip():
            continue
        r = json.loads(linia)
        if r.get("zmieniony") and r.get("dobry_v3") and r.get("tekst_v3"):
            sposob = "ocr" if r.get("zrodlo_v3") == "mapa-ocr" else None
            wynik[r["eli"]] = (Path(r["tekst_v3"]), sposob)
    return wynik


def main() -> int:
    na_sucho = "--na-sucho" in sys.argv
    licz = collections.Counter()
    wiersze = []
    for eli, (plik, sposob) in kandydaci().items():
        licz["kandydatow"] += 1
        if not plik.exists():
            licz["brak-pliku"] += 1
            continue
        try:
            tekst = plik.read_text(encoding="utf-8", errors="replace")
        except OSError:
            licz["nieczytelny"] += 1
            continue
        if len(tekst.strip()) < 200:
            licz["za-krotki"] += 1
            continue
        licz["do-wczytania"] += 1
        wiersze.append((eli, sposob, tekst, len(tekst), str(plik)))
    print(json.dumps(dict(sorted(licz.items())), ensure_ascii=False), flush=True)
    if na_sucho or not wiersze:
        return 0

    polacz = psycopg.connect(DSN)
    with polacz.cursor() as k:
        k.execute("CREATE TEMP TABLE n9_wsad (eli text, sposob text, tekst text, "
                  "znakow int, plik text) ON COMMIT DROP")
        with k.copy("COPY n9_wsad (eli, sposob, tekst, znakow, plik) FROM STDIN") as kopia:
            for w in wiersze:
                kopia.write_row(w)
        k.execute("ANALYZE n9_wsad")
        k.execute("""
            SELECT count(*) FROM n9_wsad w
             WHERE NOT EXISTS (SELECT 1 FROM akty.akt a WHERE a.eli = w.eli)
        """)
        bez_aktu = k.fetchone()[0]
        # nowy tekst wchodzi, gdy aktu jeszcze nie ma w tej postaci
        k.execute("""
            -- `znakow` jest kolumną generowaną — nie podajemy jej.
            -- Klucz główny `akt_tekst` to sam `akt_id`: jeden akt ma jeden
            -- tekst, więc wstawiamy tylko tam, gdzie nie ma żadnego.
            INSERT INTO akty.akt_tekst (akt_id, postac, sposob_wydobycia, tekst,
                                        zrodlo_plik,
                                        odpowiada_stanowi_biezacemu, powod_oceny)
            SELECT a.id, 'tekst ogloszony', w.sposob, w.tekst, w.plik, false,
                   'n9-odzysk-tekstu'
              FROM n9_wsad w JOIN akty.akt a ON a.eli = w.eli
             WHERE NOT EXISTS (SELECT 1 FROM akty.akt_tekst t WHERE t.akt_id = a.id)
        """)
        wstawionych = k.rowcount
        # istniejący wiersz zastępujemy tylko tekstem dłuższym
        k.execute("""
            UPDATE akty.akt_tekst t
               SET tekst = w.tekst, postac = 'tekst ogloszony',
                   sposob_wydobycia = w.sposob, zrodlo_plik = w.plik,
                   powod_oceny = 'n9-odzysk-tekstu'
              FROM n9_wsad w JOIN akty.akt a ON a.eli = w.eli
             WHERE t.akt_id = a.id AND w.znakow > coalesce(t.znakow, 0)
        """)
        podmienionych = k.rowcount
    polacz.commit()
    with polacz.cursor() as k:
        k.execute("SELECT postac, count(*) FROM akty.akt_tekst GROUP BY 1 ORDER BY 1")
        rozklad = [{"postac": p, "ile": n} for p, n in k]
        k.execute("SELECT count(*) FROM akty.akt a WHERE NOT EXISTS "
                  "(SELECT 1 FROM akty.akt_tekst t WHERE t.akt_id = a.id)")
        bez_tekstu = k.fetchone()[0]
    dane = {"liczniki": dict(sorted(licz.items())), "wstawionych": wstawionych,
            "podmienionych": podmienionych, "eli_spoza_rejestru": bez_aktu,
            "aktow_bez_tekstu_po": bez_tekstu, "rozklad_postaci": rozklad}
    print(json.dumps(dane, ensure_ascii=False, indent=1), flush=True)
    (KORZEN / "dzienniki" / "METRYKA-teksty-n9.json").write_text(
        json.dumps(dane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
