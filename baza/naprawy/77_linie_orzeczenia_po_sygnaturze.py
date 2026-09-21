#!/usr/bin/env python3
"""Powiązania linii redakcyjnych z orzeczeniami — po sygnaturze, nie po numerze starej bazy.

CO SIĘ STAŁO
`pismiennictwo.linia_orzeczenie.orzeczenie_nr` dla 1 115 linii redakcyjnych (8 878 powiązań) wskazywał orzeczenia
o innych sygnaturach — zgodnych 0 z 8 878. Numer przy orzeczeniu w linii („numer 737288") pochodzi ze starej bazy
i przez mapę identyfikatorów trafiał w cudze orzeczenia.

REGUŁA
Klucz: sygnatura z linii i sygnatura orzeczenia po usunięciu znaków innych niż litery i cyfry, wersalikami
(„IV CSK 71/09" = „IVCSK7109"). Tylko orzeczenia bez dubletu. Jeden kandydat — przypięcie. Kilku kandydatów
tego samego sądu (organ) i tej samej daty — to jeden wyrok w kilku dokumentach: bierzemy dokument główny
(nie „uzasadnienie"), najmniejszy numer. Kilku różnych — rozstrzyga data orzeczenia wymieniona w omówieniu
linii tuż przy sygnaturze („wyrok … z dnia 5 czerwca 2013 r., I ACa 418/08"); gdy i ona nie wskazuje jednego —
niejednoznaczne, numer zdjęty (NULL), bo lepiej „nieznany" niż cudzy (takie powiązanie nie wraca do tabeli, bo numer orzeczenia jest częścią klucza; zostaje
w pliku `.txt` linii i w rejestrze). Jedyny kandydat, którego data przeczy
dacie podanej w omówieniu przy tej sygnaturze, też nie jest przypinany (to zwykle ta sama sygnatura innego sądu). Brak kandydata — NULL. Rejestry: `naprawy.linia_orzeczenie_stare_20260919` (pełne stare wiersze) i `naprawy.linia_orzeczenie_nr_20260919`
(decyzja dla każdej pozycji). Cofnięcie: usunąć wiersze linii redakcyjnych i wstawić je z tabeli starych.

    python-lex baza/naprawy/77_linie_orzeczenia_po_sygnaturze.py --na-sucho
    python-lex baza/naprawy/77_linie_orzeczenia_po_sygnaturze.py --wykonaj
"""
from __future__ import annotations

import argparse
import datetime
import os
import re
from collections import Counter, defaultdict

import psycopg

DSN = os.environ.get("DANACO_LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
REJESTR = "naprawy.linia_orzeczenie_nr_20260919"
STARE = "naprawy.linia_orzeczenie_stare_20260919"
MIESIACE = {m: i for i, m in enumerate(("stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca",
                                         "sierpnia", "września", "października", "listopada", "grudnia"), 1)}
RX_DATA = re.compile(r"(\d{1,2})\s*(?:\.\s*(\d{1,2})\s*\.|\s+(" + "|".join(MIESIACE) + r"))\s*(\d{4})")
RX_DATA_ISO = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")


def daty_przy_sygnaturze(tresc: str, syg: str) -> set[datetime.date]:
    """Daty stojące w omówieniu linii do 160 znaków przed sygnaturą albo 40 po niej."""
    wzor = r"\s*".join(re.escape(ch) for ch in re.sub(r"\s+", "", syg))
    daty = set()
    for m in re.finditer(wzor, tresc):
        okno = tresc[max(0, m.start() - 160):m.end() + 40]
        for d, mm, slownie, r in RX_DATA.findall(okno):
            try:
                daty.add(datetime.date(int(r), int(mm) if mm else MIESIACE[slownie], int(d)))
            except ValueError:
                continue
        for r, mm, d in RX_DATA_ISO.findall(okno):
            try:
                daty.add(datetime.date(int(r), int(mm), int(d)))
            except ValueError:
                continue
    return daty


KLUCZ = r"upper(regexp_replace({}, '[^0-9A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]', '', 'g'))"


def main() -> int:
    a = argparse.ArgumentParser()
    g = a.add_mutually_exclusive_group(required=True)
    g.add_argument("--na-sucho", action="store_true")
    g.add_argument("--wykonaj", action="store_true")
    w = a.parse_args()
    with psycopg.connect(DSN) as c:
        c.execute(f"""CREATE TEMP TABLE powiazanie AS
                      SELECT lo.linia_id, lo.pozycja, lo.sygnatura, lo.orzeczenie_nr, {KLUCZ.format('lo.sygnatura')} AS klucz
                      FROM pismiennictwo.linia_orzeczenie lo JOIN pismiennictwo.linia l ON l.id = lo.linia_id
                      WHERE l.rodzaj = 'zrodlowa'""")
        c.execute("CREATE INDEX ON powiazanie (klucz)")
        kandydaci = defaultdict(list)
        for klucz, nr, organ, rodzaj, data in c.execute(f"""
                SELECT k.klucz, o.nr, o.organ, o.rodzaj, o.data_orzeczenia
                FROM (SELECT DISTINCT klucz FROM powiazanie) k
                JOIN orzecznictwo.orzeczenie o ON {KLUCZ.format('o.sygnatura')} = k.klucz
                WHERE o.duplikat_do IS NULL"""):
            kandydaci[klucz].append((nr, organ, rodzaj, data))
        powiazania = c.execute("SELECT linia_id, pozycja, sygnatura, orzeczenie_nr, klucz FROM powiazanie").fetchall()
        tresci = dict(c.execute("SELECT id, tresc FROM pismiennictwo.linia WHERE rodzaj = 'zrodlowa'").fetchall())
        wynik, liczby = [], Counter()
        for linia_id, pozycja, syg, stary, klucz in powiazania:
            k = kandydaci.get(klucz, [])
            if len(k) == 1:
                nowy, sposob = k[0][0], "jednoznaczne"
            elif k and len({(o, d) for _, o, _, d in k}) == 1:
                glowne = [x for x in k if (x[2] or "") != "uzasadnienie"] or k
                nowy, sposob = min(x[0] for x in glowne), "jeden-wyrok-kilka-dokumentow"
            elif k:
                daty = daty_przy_sygnaturze(tresci.get(linia_id) or "", syg)
                wg_daty = [x for x in k if x[3] in daty]
                if len({(o, d) for _, o, _, d in wg_daty}) == 1:
                    glowne = [x for x in wg_daty if (x[2] or "") != "uzasadnienie"] or wg_daty
                    nowy, sposob = min(x[0] for x in glowne), "po-dacie-z-omowienia"
                else:
                    nowy, sposob = None, "niejednoznaczne"
            else:
                nowy, sposob = None, "brak-w-bazie"
            if nowy and sposob in ("jednoznaczne", "jeden-wyrok-kilka-dokumentow"):
                daty = daty_przy_sygnaturze(tresci.get(linia_id) or "", syg)
                data_kandydata = next(x[3] for x in k if x[0] == nowy)
                if daty and data_kandydata not in daty:
                    nowy, sposob = None, "sprzeczna-data-w-omowieniu"
            liczby[sposob] += 1
            wynik.append((linia_id, pozycja, syg, stary, nowy, sposob))
        for s, n in liczby.most_common():
            print(f"{s:32s} {n:>6}")
        print(f"zgodnych ze starym numerem: {sum(1 for x in wynik if x[3] == x[4])}")
        if not w.wykonaj:
            return 0
        c.execute(f"""CREATE TABLE {STARE} AS SELECT lo.* FROM pismiennictwo.linia_orzeczenie lo
                      JOIN pismiennictwo.linia l ON l.id = lo.linia_id WHERE l.rodzaj = 'zrodlowa'""")
        c.execute(f"""CREATE TABLE IF NOT EXISTS {REJESTR} (linia_id bigint, pozycja integer, sygnatura text,
                      stary_nr bigint, nowy_nr bigint, sposob text, zapisano timestamptz NOT NULL DEFAULT now(),
                      PRIMARY KEY (linia_id, pozycja))""")
        with c.cursor().copy(f"COPY {REJESTR} (linia_id, pozycja, sygnatura, stary_nr, nowy_nr, sposob) FROM STDIN") as k:
            for wiersz in wynik:
                k.write_row(wiersz)
        usunieto = c.execute("""DELETE FROM pismiennictwo.linia_orzeczenie lo USING pismiennictwo.linia l
                                WHERE l.id = lo.linia_id AND l.rodzaj = 'zrodlowa'""").rowcount
        n = c.execute(f"""INSERT INTO pismiennictwo.linia_orzeczenie
                            (linia_id, orzeczenie_nr, pozycja, sygnatura, lex_nr, sposob, przeslanka, do_rankingu, miernik)
                          SELECT DISTINCT ON (s.linia_id, r.nowy_nr) s.linia_id, r.nowy_nr, s.pozycja, s.sygnatura, s.lex_nr,
                                 s.sposob, s.przeslanka, s.do_rankingu, s.miernik
                          FROM {STARE} s JOIN {REJESTR} r ON r.linia_id = s.linia_id AND r.pozycja = s.pozycja
                          WHERE r.nowy_nr IS NOT NULL ORDER BY s.linia_id, r.nowy_nr, s.pozycja""").rowcount
        print(f"stare powiązania do rejestru i z tabeli: {usunieto}; wstawione poprawne: {n}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
