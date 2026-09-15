#!/usr/bin/env python3
"""S4 poz. 5a — sprawdzenie i oznaczenie 318 aktów, których tekstem jest wyrok TK.

Zgłoszenie z `NAPRAWY-DANYCH-BACKLOG.md` poz. 5a brzmiało: filtr `akty_tekst.py`
nie zna orzeczeń TK o sufiksie `L`, więc 318 aktów ma w bazie za tekst wyrok
Trybunału — „do przeliczenia”.

Sprawdzenie na danych mówi co innego i dlatego nic nie kasujemy:

    typ pozycji rejestru   | ile
    Orzeczenie             | 244   Wyrok TK ogłoszony w Dz.U.
    Uchwała                |  58   Uchwała TK w sprawie wykładni
    Obwieszczenie          |  16   Obwieszczenie Prezesa TK o utracie mocy

To nie są ustawy z podmienionym tekstem. To pozycje Dziennika Ustaw, które
*same są* rozstrzygnięciami Trybunału — tytuł pozycji i jej tekst zgadzają się
co do jednego. Skasowanie tekstu zabrałoby aktowi jego własną treść.

Zostaje rzeczywisty problem: te pozycje leżą w rejestrze aktów i bez oznaczenia
udają akty normatywne. Dostają więc wpis w `wady`; etykiety wektorowe i tak ich
nie biorą (`typ` spoza zbioru normatywnego), a jednostek redakcyjnych mają pięć.

    /danaco/programy/srodowiska/lex/bin/python3 baza/naprawy/05_s4_teksty_tk.py [--na-sucho]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
KLASY = KORZEN / "zrodla/90-poza-baza/weryfikacja-S3-S5/S4-eli-t-klasyfikacja.jsonl"
DSN = os.environ.get("LEX_DSN") or "postgresql://lex_budowa@127.0.0.1/lex"
WADA = "pozycja-orzecznicza-w-rejestrze-aktow"


def pliki_tk() -> list[str]:
    wynik = []
    for linia in KLASY.open(encoding="utf-8"):
        if not linia.strip():
            continue
        r = json.loads(linia)
        if r.get("do_wydzielenia") and "TK" in str(r.get("klasa")) + str(r.get("organ")):
            wynik.append(str(KORZEN / r["plik"]))
    return wynik


def main() -> int:
    na_sucho = "--na-sucho" in sys.argv
    pliki = pliki_tk()
    polacz = psycopg.connect(DSN)
    with polacz.cursor() as k:
        k.execute("CREATE TEMP TABLE tk_pliki (plik text) ON COMMIT DROP")
        with k.copy("COPY tk_pliki (plik) FROM STDIN") as kopia:
            for p in pliki:
                kopia.write_row((p,))
        k.execute("""
            CREATE TEMP TABLE dotkniete ON COMMIT DROP AS
            SELECT DISTINCT t.akt_id, a.typ, a.eli
              FROM akty.akt_tekst t
              JOIN tk_pliki p ON t.zrodlo_plik = p.plik
              JOIN akty.akt a ON a.id = t.akt_id
        """)
        k.execute("SELECT typ, count(*) FROM dotkniete GROUP BY 1 ORDER BY 2 DESC")
        rozklad = [{"typ": t, "ile": n} for t, n in k]
        k.execute("SELECT count(*) FROM dotkniete")
        aktow = k.fetchone()[0]
        k.execute("SELECT count(*) FROM akty.jednostka j JOIN dotkniete d "
                  "ON d.akt_id = j.akt_id")
        jednostek = k.fetchone()[0]
        print(json.dumps({"plikow_tk_w_klasyfikacji": len(pliki), "aktow": aktow,
                          "jednostek_redakcyjnych": jednostek, "typy": rozklad},
                         ensure_ascii=False), flush=True)
        if na_sucho:
            polacz.rollback()
            return 0
        k.execute("""
            UPDATE akty.akt a
               SET wady = array_append(coalesce(a.wady, '{}'), %s)
              FROM dotkniete d
             WHERE a.id = d.akt_id
               AND NOT (%s = ANY (coalesce(a.wady, '{}')))
        """, (WADA, WADA))
        oznaczonych = k.rowcount
    polacz.commit()
    dane = {"plikow_tk_w_klasyfikacji": len(pliki), "aktow_dotknietych": aktow,
            "aktow_oznaczonych": oznaczonych, "jednostek_redakcyjnych": jednostek,
            "typy": rozklad, "tekstow_skasowanych": 0,
            "rozstrzygniecie": "tytuł pozycji zgadza się z treścią — tekst zostaje, "
                               "pozycja dostaje wadę jako orzecznicza w rejestrze aktów"}
    print(json.dumps(dane, ensure_ascii=False, indent=1), flush=True)
    (KORZEN / "dzienniki" / "METRYKA-s4-teksty-tk.json").write_text(
        json.dumps(dane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
