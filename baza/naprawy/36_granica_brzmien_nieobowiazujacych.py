"""Domkniecie gornej granicy brzmien aktow nieobowiazujacych.

Data zamkniecia pochodzi wylacznie od wydawcy: wlasna data uchylenia aktu,
data nastepnego urzedowego tekstu jednolitego tego samego aktu macierzystego
albo data uchylenia aktu macierzystego. Plan stoi w
naprawy.plan_granica_20260916, poprzednie zakresy ida do
naprawy.granica_brzmien_20260916. Bieg jest wznawialny po partii.
"""

import os
import sys
import time

import psycopg

BIEG = "granica-brzmien-20260916"
PARTIA = 20000


def dsn() -> str:
    d = os.environ.get("DANACO_LEX_DSN")
    if not d:
        sys.exit("brak DANACO_LEX_DSN")
    return d


def zakres(cur) -> tuple[int, int]:
    cur.execute(
        """
        select min(b.id), max(b.id)
        from akty.brzmienie b
        join akty.jednostka j on j.id = b.jednostka_id
        join naprawy.plan_granica_20260916 p on p.akt_id = j.akt_id
        where upper_inf(b.obowiazuje)
        """
    )
    return cur.fetchone()


def main() -> None:
    with psycopg.connect(dsn()) as spis:
        with spis.cursor() as cur:
            lo, hi = zakres(cur)
            if lo is None:
                print("nic do roboty")
                return
            cur.execute("select coalesce(max(partia), -1) from naprawy.granica_postep_20260916")
            ostatnia = cur.fetchone()[0]
        spis.commit()

    partie = []
    i = lo
    nr = 0
    while i <= hi:
        partie.append((nr, i, min(i + PARTIA - 1, hi)))
        i += PARTIA
        nr += 1

    ruszono = 0
    start = time.time()
    with psycopg.connect(dsn()) as spis:
        for nr, od, do in partie:
            if nr <= ostatnia:
                continue
            with spis.cursor() as cur:
                cur.execute(
                    """
                    with kand as (
                      select b.id, b.obowiazuje, p.data_zamkniecia, p.zrodlo_daty, j.akt_id
                      from akty.brzmienie b
                      join akty.jednostka j on j.id = b.jednostka_id
                      join naprawy.plan_granica_20260916 p on p.akt_id = j.akt_id
                      where b.id between %s and %s
                        and upper_inf(b.obowiazuje)
                        and (lower(b.obowiazuje) is null
                             or lower(b.obowiazuje) < p.data_zamkniecia)
                      for update of b
                    ),
                    zmiana as (
                      update akty.brzmienie b
                         set obowiazuje = daterange(lower(k.obowiazuje), k.data_zamkniecia, '[)')
                        from kand k
                       where b.id = k.id
                      returning b.id, k.obowiazuje as przed, b.obowiazuje as po,
                                k.akt_id, k.zrodlo_daty
                    )
                    insert into naprawy.granica_brzmien_20260916
                      (brzmienie_id, akt_id, obowiazuje_przed, obowiazuje_po, zrodlo_daty, bieg)
                    select id, akt_id, przed, po, zrodlo_daty, %s from zmiana
                    on conflict (brzmienie_id) do nothing
                    """,
                    (od, do, BIEG),
                )
                n = cur.rowcount
                cur.execute(
                    "insert into naprawy.granica_postep_20260916 (partia, id_od, id_do, ruszono)"
                    " values (%s, %s, %s, %s) on conflict (partia) do nothing",
                    (nr, od, do, n),
                )
            spis.commit()
            ruszono += n
            if nr % 10 == 0:
                print(f"partia {nr}/{len(partie)} ruszono {ruszono} czas {time.time()-start:.0f}s", flush=True)
    print(f"koniec: ruszono {ruszono} brzmien w {time.time()-start:.0f}s")


if __name__ == "__main__":
    main()
