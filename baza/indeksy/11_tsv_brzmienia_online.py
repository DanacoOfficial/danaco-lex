#!/usr/bin/env python3
"""Rozdz. 11 — kolumna `akty.brzmienie.tsv` bez zamykania tabeli dla usługi.

Pierwsze podejście (`ALTER TABLE … ADD COLUMN … GENERATED ALWAYS AS … STORED`)
trzymało `AccessExclusiveLock` przez 27 minut — przepisanie sterty jednym wątkiem,
a potem przebudowa indeksu GIN po wyrażeniu, znowu z rozbiorem Hunspell każdego
tekstu. Usługa zapytań nie czytała brzmień przez cały ten czas. Przerwane.

Tu ta sama kolumna, ale bez wyłącznego zamka dłuższego niż ułamek sekundy:

1. zdjęcie indeksu po wyrażeniu (`DROP INDEX CONCURRENTLY`) — inaczej każdy UPDATE
   liczyłby `to_tsvector` drugi raz, dla indeksu;
2. kolumna zwykła, bez wyrażenia — zmiana samego katalogu, natychmiastowa;
3. wyzwalacz utrzymujący kolumnę przy INSERT/UPDATE tekstu;
4. wypełnienie partiami po zakresach `id`, równolegle w kilku połączeniach —
   blokady tylko na wierszach, czytelnicy widzą starą wersję wiersza (MVCC);
5. `CREATE INDEX CONCURRENTLY` nad kolumną i `ANALYZE`.

Bieg jest wznawialny: partia bierze wyłącznie wiersze z `tsv IS NULL`.

    /danaco/programy/srodowiska/lex/bin/python3 baza/indeksy/11_tsv_brzmienia_online.py
"""
from __future__ import annotations

import concurrent.futures as cf
import json
import os
import sys
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
PARTIA = 5000
WATKI = int(sys.argv[1]) if len(sys.argv) > 1 else 8


def wykonaj(sql: str, autocommit: bool = True, lock_timeout: str | None = None) -> None:
    with psycopg.connect(DSN, autocommit=autocommit) as c:
        if lock_timeout:
            c.execute(f"SET lock_timeout = '{lock_timeout}'")
        c.execute("SET statement_timeout = 0")
        c.execute(sql)


def z_ponowieniem(sql: str, proby: int = 20) -> None:
    """Krótka zmiana katalogu: przy kolejce czytelników nie czekamy w nieskończoność
    (czekający ALTER blokowałby każdego następnego czytelnika), tylko ponawiamy."""
    for proba in range(proby):
        try:
            wykonaj(sql, lock_timeout="3s")
            return
        except psycopg.errors.LockNotAvailable:
            time.sleep(2 + proba)
    raise RuntimeError(f"nie dostałem zamka po {proby} próbach: {sql[:60]}")


def partia(zakres: tuple[int, int]) -> int:
    od, do = zakres
    with psycopg.connect(DSN, autocommit=True) as c:
        c.execute("SET statement_timeout = 0")
        wynik = c.execute(
            "UPDATE akty.brzmienie SET tsv = to_tsvector('polski', tekst) "
            "WHERE id >= %s AND id < %s AND tsv IS NULL", (od, do))
        return wynik.rowcount


def main() -> int:
    start = time.time()
    wykonaj("DROP INDEX CONCURRENTLY IF EXISTS akty.brzmienie_tsv")
    print("1. indeks po wyrażeniu zdjęty", flush=True)

    z_ponowieniem("ALTER TABLE akty.brzmienie ADD COLUMN IF NOT EXISTS tsv tsvector")
    print("2. kolumna tsv dodana", flush=True)

    wykonaj("""
        CREATE OR REPLACE FUNCTION akty.brzmienie_tsv_odswiez() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
          -- tsvector ma limit 1 048 575 B. Brzmienie z bardzo wieloma różnymi
          -- słowami (jednostka N6 z całym załącznikiem: 1 249 416 B) go przekracza;
          -- wtedy indeksujemy pierwsze 200 000 znaków, zamiast odrzucać wiersz.
          BEGIN
            NEW.tsv := to_tsvector('polski', NEW.tekst);
          EXCEPTION WHEN program_limit_exceeded THEN
            NEW.tsv := to_tsvector('polski', left(NEW.tekst, 200000));
          END;
          RETURN NEW;
        END $$;
    """)
    z_ponowieniem("""
        DROP TRIGGER IF EXISTS brzmienie_tsv_odswiez ON akty.brzmienie;
        CREATE TRIGGER brzmienie_tsv_odswiez
          BEFORE INSERT OR UPDATE OF tekst ON akty.brzmienie
          FOR EACH ROW EXECUTE FUNCTION akty.brzmienie_tsv_odswiez();
    """)
    print("3. wyzwalacz założony", flush=True)

    with psycopg.connect(DSN) as c:
        mn, mx = c.execute("SELECT min(id), max(id) FROM akty.brzmienie").fetchone()
    zakresy = [(i, i + PARTIA) for i in range(mn, mx + 1, PARTIA)]
    zrobione = 0
    with cf.ThreadPoolExecutor(max_workers=WATKI) as pula:
        for n, ile in enumerate(pula.map(partia, zakresy), 1):
            zrobione += ile
            if n % 10 == 0 or n == len(zakresy):
                print(json.dumps({"partii": n, "z": len(zakresy), "wierszy": zrobione,
                                  "sekund": round(time.time() - start)}), flush=True)
    print("4. wypełnione", flush=True)

    # CONCURRENTLY nie może stać w bloku transakcji, a kilka poleceń w jednym
    # `execute` psycopg wysyła jako jeden blok — stąd osobne połączenie i polecenia
    with psycopg.connect(DSN, autocommit=True) as c:
        c.execute("SET maintenance_work_mem = '2GB'")
        c.execute("SET statement_timeout = 0")
        c.execute("CREATE INDEX CONCURRENTLY IF NOT EXISTS brzmienie_tsv_kol "
                  "ON akty.brzmienie USING gin (tsv)")
    wykonaj("ANALYZE akty.brzmienie")
    with psycopg.connect(DSN) as c:
        puste = c.execute("SELECT count(*) FROM akty.brzmienie WHERE tsv IS NULL").fetchone()[0]
        rozmiar = c.execute("SELECT pg_size_pretty(pg_relation_size('akty.brzmienie_tsv_kol'))"
                            ).fetchone()[0]
    dane = {"wierszy_wypelnionych": zrobione, "pustych_po": puste,
            "indeks": "brzmienie_tsv_kol", "rozmiar_indeksu": rozmiar,
            "sekund": round(time.time() - start), "watkow": WATKI}
    print(json.dumps(dane, ensure_ascii=False), flush=True)
    (KORZEN / "dzienniki" / "METRYKA-tsv-brzmienia.json").write_text(
        json.dumps(dane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
