"""WZORZEC POSTĘPOWANIA: ciężka kolumna dokładana do żywej tabeli bez blokady.

**To nie jest krok budowy i nie wolno tego uruchamiać, żeby odtworzyć tor
pełnotekstowy** — tor zdjęto 18.09.2026 decyzją Operatora (powód i liczby:
`dokumentacja/WYSZUKIWANIE-ZALOZENIA-OPERATORA.md`, rozdział „Tor pełnotekstowy
zdjęty"). Plik stoi tu wyłącznie jako zapis techniki, bo ta sama sytuacja wróci
przy kolumnach wektorowych i numerach DanacoLex.

Czego uczy — pomiar z 15.09.2026 na `akty.brzmienie`:

  `ALTER TABLE … ADD COLUMN … GENERATED STORED` trzymał `AccessExclusiveLock`
  przez **27 minut** (przepisanie sterty jednym wątkiem plus przebudowa indeksu
  po wyrażeniu). Usługa zapytań nie czytała brzmień, w kolejce stało osiem sesji.

Droga, która nie zamyka tabeli — i to jest sedno tego pliku:

  1. `DROP INDEX CONCURRENTLY` na starym indeksie po wyrażeniu;
  2. kolumna **zwykła**, nie generowana (`ADD COLUMN` bez `GENERATED` jest
     natychmiastowy — sama metryka, bez przepisania tabeli);
  3. wyzwalacz utrzymujący wartość dla nowych i zmienianych wierszy;
  4. wypełnienie **partiami**, w kilku połączeniach naraz (673 751 wierszy w ~3 min);
  5. `CREATE INDEX CONCURRENTLY` na końcu.

Usługa odpowiada przez cały czas. Poniżej działający kod tamtego biegu —
czytaj go jak wzorzec, nie jak zadanie do wykonania.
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
