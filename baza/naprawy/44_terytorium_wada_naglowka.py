#!/usr/bin/env python3
"""Domkniecie kolejki `terytorium` po wadzie wydobycia naglowka.

Cztery grupy otwarte po biegu `terytorium-odmiana-2026-09-16` (66 453 pozycje)
opisane byly jako wada wydobycia naglowka. Pomiar wskazal jedna przyczyne,
ktorej nie bylo wsrod podejrzewanych — ani zywa pagina po OCR, ani czytanie
w poprzek lamow, ani naglowek na poprzedniej stronie:

**Kotwica bloku tytulowego trafia w cytat `Dz. U. ... poz. 1591`.** Wyrazenie
`\\bPoz\\.\\s*(\\d+)` w `lokalne_naglowek` nie rozroznia wielkosci liter i bierze
trafienie pierwsze. Gdy tekst aktu nie niesie zywej paginy dziennika, pierwsze
`poz.` wypada w podstawie prawnej — zwykle w ustawie o samorzadzie gminnym,
`Dz. U. z 2001 r. Nr 142, poz. 1591`. Blok tytulowy zostaje wtedy PRZED kotwica,
a rozbior czyta srodek akapitu z podstawami prawnymi.

Udzial zmierzony na probkach losowych po 600 pozycji: 62,8 % grupy „brak nazwy
organu w naglowku", 39,8 % grupy „naglowek nie jest nazwa organu", 7,0 % grupy
„napis nie pasuje do wzorca".

## Co ten bieg robi

1. **Kotwica sprawdzona numerem pozycji** (`terytorium_kotwica_naglowka`).
   Numer pozycji znany jest z adresu aktu, wiec kotwice da sie sprawdzic zamiast
   zgadywac. Organ pochodzi wtedy z naglowka — tak jak u aktow, ktore przeszly
   za pierwszym razem.
2. **Powiat rozstrzyga gmine niejednoznaczna** (`terytorium_powiat_rozstrzyga`).
   Nazwa odczytana poprawnie, tylko niejednoznaczna (Czarna, Spytkowice, Rogowo).
   Przyjmowane jest wskazanie pasujace do DOKLADNIE JEDNEGO kandydata.

## Czego ten bieg NIE robi — zmierzone i odrzucone

**Odczytu nazwy organu z korpusu.** Nazwa organu stoi w tresci aktu — w zwrocie
wiazacym („Rada Gminy X uchwala, co nastepuje") i w podpisie. Na probce 600
pozycji grupy „brak nazwy organu" korpus wskazywal jedna jednostke zgodnie
w **61,7 %** pozycji. Przeglad reczny 16 aktow, ktore ta droga DOKLADA:
**okolo 10 poprawnych na 16**, czyli precyzja ~0,63 wobec progu 0,98.

Dwa ksztalty porazki, oba nieusuwalne sprawdzianem zgodnosci wzmianek:

* **pozorna jednomyslnosc.** Odsiew po wojewodztwie publikatora milczaco gubi
  wzmianke spoza wojewodztwa. Porozumienie powiatu plonskiego ze wschowskim
  wskazywalo sam Plonsk, bo Wschowa lezy w lubuskim.
* **plik niosacy cala strone dziennika.** Przy kilku pozycjach na stronie
  (`Poz. 570, 571, 572`) wzmianki mieszaja sie miedzy sasiednimi aktami.

Po zawezeniu (wszystkie wzmianki musza sie przypiac, co najmniej trzy, bez stron
zbiorczych i aktow dwustronnych) zysk spadl do **3,7 %** i **0,2 %** — ponizej
progu, przy ktorym zmiana wchodzi. Droga zostaje odrzucona, a jej rozpoznanie
sluzy juz tylko do zawezenia powodu w kolejce.

Zapis addytywny. Slad biegu `terytorium-odmiana-2026-09-16` w `szczegoly.bieg_v2`
i `powod_przed` nie jest nadpisywany — ten bieg doklada wlasne klucze `bieg_v3`,
`powod_przed_v3`, `droga_v3`. Cofniecie: dwa UPDATE po znaczniku, nic do skasowania.

    python-lex baza/naprawy/44_terytorium_wada_naglowka.py --na-sucho
    python-lex baza/naprawy/44_terytorium_wada_naglowka.py --wykonaj
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

import psycopg

KORZEN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KORZEN, "czyszczenie"))
sys.path.insert(0, os.path.join(KORZEN, "segmentacja"))

import lokalne_terytorium as lt
import terytorium_kotwica_naglowka as tkn
import terytorium_nazwy_odmiana as tno
import terytorium_powiat_rozstrzyga as tpr
from lokalne_naglowek import bez_znakow

DSN = os.environ.get("DANACO_LEX_DSN", "postgresql://lex_budowa@127.0.0.1:5432/lex")
BIEG = "terytorium-kotwica-2026-09-16"
PARTIA = 2000
REJESTR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "rejestr-cofniecia", f"COFNIECIE-{BIEG}.json")

GRUPY_NAGLOWKA = (
    "brak nazwy organu w nagłówku",
    "nagłówek nie jest nazwą organu",
    "napis nie pasuje do żadnego wzorca",
)
GRUPA_KILKA_GMIN = "nazwa jednostki wskazuje kilka gmin"

# Znamiona aktu wydanego przez organ bez wlasnej jednostki w podziale terytorialnym.
WZ_OBCY_ORGAN = re.compile(
    r"(?i)Prezes\w*\s+Urzędu\s+Regulacji|Rozstrzygnięci\w*\s+nadzorcz|"
    r"Regionaln\w*\s+Izb\w*\s+Obrachunkow|Kolegium\s+Regionalnej\s+Izby|"
    r"W\s+IMIENIU\s+RZECZYPOSPOLITEJ|Sąd\w*\s+Administracyjn|Komisarz\w*\s+Wyborcz")
# Plik niosacy cala strone dziennika z kilkoma pozycjami.
WZ_STRONA_ZBIORCZA = re.compile(r"Poz\.\s*\d+\s*,\s*\d+")
# Akt dwoch stron: jedno terytorium w nim nie istnieje.
WZ_AKT_DWUSTRONNY = re.compile(r"(?im)^\s*(?:POROZUMIENIE|ANEKS|UMOWA)\b")

POWOD_ZAWEZONY = {
    "akt-dwustronny": "akt dwóch organów (porozumienie, aneks) — jedno terytorium nie istnieje",
    "strona-zbiorcza": "plik niesie całą stronę dziennika z kilkoma pozycjami — wada rozcięcia stron",
    "obcy-organ": "podejrzenie organu spoza samorządu — nazwa organu poza nagłówkiem",
    "powiat-nie-wskazany": "nazwa wskazuje kilka gmin, powiatu nie ma w treści aktu",
    "powiat-wskazuje-kilku": "nazwa wskazuje kilka gmin, treść aktu wymienia kilka powiatów",
    "bez-kandydatow": "nazwa wskazuje kilka gmin, powód sprzed biegu nie wymienia kandydatów",
}

WYBOR = """
SELECT k.id, k.powod, a.id, a.wojewodztwo, a.pozycja, a.organ_surowy,
       a.bez_terytorium_powod, t.tekst
  FROM prawo_miejscowe_budowa.kolejka_reczna k
  JOIN prawo_miejscowe_budowa.akt_miejscowy a ON a.klucz = k.klucz
  JOIN prawo_miejscowe_budowa.tekst_aktu t ON t.akt_id = a.id
 WHERE k.obszar = 'terytorium' AND k.stan = 'otwarte' AND k.id > %s
 ORDER BY k.id
 LIMIT %s
"""

ZAMKNIJ = """
UPDATE prawo_miejscowe_budowa.kolejka_reczna
   SET stan = 'rozstrzygniete', powod = %s,
       szczegoly = coalesce(szczegoly, '{}'::jsonb) || %s::jsonb
 WHERE id = %s AND stan = 'otwarte'
"""
ZAWEZ = """
UPDATE prawo_miejscowe_budowa.kolejka_reczna
   SET powod = %s, szczegoly = coalesce(szczegoly, '{}'::jsonb) || %s::jsonb
 WHERE id = %s AND stan = 'otwarte'
"""
PRZYPNIJ = """
UPDATE prawo_miejscowe_budowa.akt_miejscowy
   SET organ_id = %s, jednostka_teryt = %s, poziom_obowiazywania = %s,
       organ_surowy = coalesce(organ_surowy, %s), bez_terytorium_powod = NULL
 WHERE id = %s
"""
ORGAN = """
INSERT INTO prawo_miejscowe_budowa.organ
       (nazwa_urzedowa, nazwa_klucz, rodzaj, jednostka_teryt, poziom, bieg)
VALUES (%s, %s, %s, %s, %s, %s)
ON CONFLICT (nazwa_klucz, bieg) DO UPDATE SET nazwa_urzedowa = EXCLUDED.nazwa_urzedowa
RETURNING id
"""


def log(m: str) -> None:
    print(time.strftime("%H:%M:%S"), m, flush=True)


class Bieg:
    """Rozstrzyganie pozycji kolejki i zapis wyniku partiami."""

    def __init__(self, polaczenie, drzewo, odmiana, na_sucho: bool):
        self.pol = polaczenie
        self.drzewo = drzewo
        self.odmiana = odmiana
        self.na_sucho = na_sucho
        self.organy: dict[str, int] = {}
        self.licz: dict[str, int] = {}

    def _plus(self, klucz: str) -> None:
        self.licz[klucz] = self.licz.get(klucz, 0) + 1

    def _organ_id(self, kur, nazwa: str, rodzaj: str | None, p) -> int:
        klucz = bez_znakow(nazwa)[:200]
        if klucz in self.organy:
            return self.organy[klucz]
        kur.execute(ORGAN, (nazwa[:300], klucz, rodzaj,
                            p.teryt if p else None, p.poziom if p else None, BIEG))
        self.organy[klucz] = kur.fetchone()[0]
        return self.organy[klucz]

    def _naglowek(self, tekst: str, woj: str, pozycja):
        """Organ z bloku tytulowego odszukanego od kotwicy sprawdzonej numerem."""
        n = tkn.rozbierz(tekst[:30000], pozycja)
        if not n.organ:
            return None, None
        rodzaj = tno.rodzaj_organu(n.organ)
        if rodzaj == "naglowek-nie-jest-organem":
            return None, None
        if rodzaj:
            return n.organ, rodzaj
        wynik = tno.przypnij(self.drzewo, self.odmiana, n.organ,
                             woj or n.wojewodztwo or "")
        if isinstance(wynik, str) or not getattr(wynik, "przypiety", False):
            return n.organ, None
        return n.organ, wynik

    def _zawezenie(self, tekst: str) -> str | None:
        if WZ_AKT_DWUSTRONNY.search(tekst[:4000]):
            return "akt-dwustronny"
        if WZ_STRONA_ZBIORCZA.search(tekst[:3000]):
            return "strona-zbiorcza"
        if WZ_OBCY_ORGAN.search(tekst[:6000]):
            return "obcy-organ"
        return None

    def partia(self, wiersze: list[tuple]) -> None:
        with self.pol.cursor() as kur:
            for kid, powod, akt_id, woj, pozycja, organ_stary, bez_powod, tekst in wiersze:
                if powod.startswith(GRUPA_KILKA_GMIN):
                    self._kilka_gmin(kur, kid, powod, akt_id, organ_stary, tekst)
                elif powod.startswith(GRUPY_NAGLOWKA):
                    self._naglowek_grupa(kur, kid, powod, akt_id, woj, pozycja,
                                         organ_stary, bez_powod, tekst)
                else:
                    self._plus("pominiete-nie-moja-grupa")
        if self.na_sucho:
            # Wycofanie partii uniewaznia nadane identyfikatory organow,
            # wiec podreczny wykaz musi zniknac razem z nimi.
            self.pol.rollback()
            self.organy.clear()
        else:
            self.pol.commit()

    def _slad(self, powod: str, droga: str, dodatki: dict | None = None) -> str:
        slad = {"bieg_v3": BIEG, "powod_przed_v3": powod, "droga_v3": droga}
        slad.update(dodatki or {})
        return json.dumps(slad, ensure_ascii=False)

    def _naglowek_grupa(self, kur, kid, powod, akt_id, woj, pozycja,
                        organ_stary, bez_powod, tekst) -> None:
        organ, wynik = self._naglowek(tekst, woj, pozycja)
        if isinstance(wynik, str):
            nowy = f"organ spoza samorządu terytorialnego: {wynik}"
            kur.execute(ZAMKNIJ, (nowy, self._slad(powod, "kotwica-naglowka",
                                                   {"organ_v3": organ}), kid))
            self._plus("zamkniete-rodzajem-organu")
            return
        if wynik is not None:
            oid = self._organ_id(kur, organ, None, wynik)
            kur.execute(PRZYPNIJ, (oid, wynik.teryt, wynik.poziom, organ, akt_id))
            kur.execute(ZAMKNIJ, ("jednostka przypięta z nagłówka odszukanego kotwicą numeru pozycji",
                                  self._slad(powod, "kotwica-naglowka",
                                             {"organ_v3": organ, "teryt_v3": wynik.teryt,
                                              "bez_terytorium_powod_v3": bez_powod}), kid))
            self._plus(f"przypiete-{wynik.poziom}")
            return
        zawezenie = self._zawezenie(tekst)
        if zawezenie is None:
            # Kotwica nie odzyskala organu i nic pewnego o akcie nie wiadomo.
            # Powod zostaje bez zmiany — zawezeniem nie jest powtorzenie tego samego.
            kur.execute(ZAWEZ, (powod, self._slad(powod, "kotwica-bez-organu"), kid))
            self._plus("otwarte-kotwica-bez-organu")
            return
        kur.execute(ZAWEZ, (POWOD_ZAWEZONY[zawezenie],
                            self._slad(powod, f"zawezenie-{zawezenie}"), kid))
        self._plus(f"zawezone-{zawezenie}")

    def _kilka_gmin(self, kur, kid, powod, akt_id, organ_stary, tekst) -> None:
        with self.pol.cursor() as pom:
            pom.execute("SELECT szczegoly->>'powod_przed', szczegoly->>'organ' "
                        "FROM prawo_miejscowe_budowa.kolejka_reczna WHERE id = %s", (kid,))
            przed, organ = pom.fetchone()
        teryty = tpr.kandydaci(przed)
        if len(teryty) < 2:
            kur.execute(ZAWEZ, (POWOD_ZAWEZONY["bez-kandydatow"],
                                self._slad(powod, "zawezenie-bez-kandydatow"), kid))
            self._plus("zawezone-bez-kandydatow")
            return
        j, skad = tpr.rozstrzygnij(self.drzewo, teryty, organ or "", tekst)
        if j is None:
            klucz = "powiat-wskazuje-kilku" if "kilku" in skad else "powiat-nie-wskazany"
            kur.execute(ZAWEZ, (POWOD_ZAWEZONY[klucz],
                                self._slad(powod, f"zawezenie-{skad}"), kid))
            self._plus(f"zawezone-{klucz}")
            return
        p = lt.Przypiecie("gmina", j.teryt, j.nazwa, None, j.rodzic_teryt)
        oid = self._organ_id(kur, organ or j.nazwa, None, p)
        kur.execute(PRZYPNIJ, (oid, j.teryt, "gmina", organ, akt_id))
        kur.execute(ZAMKNIJ, ("gmina rozstrzygnięta powiatem wskazanym w treści aktu",
                              self._slad(powod, skad, {"teryt_v3": j.teryt}), kid))
        self._plus("przypiete-gmina-powiatem")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--na-sucho", action="store_true", help="policz, nic nie zapisuj")
    ap.add_argument("--wykonaj", action="store_true", help="zapisz wynik")
    ap.add_argument("--limit", type=int, default=0, help="zatrzymaj po tylu pozycjach")
    a = ap.parse_args()
    if a.na_sucho == a.wykonaj:
        ap.error("wybierz --na-sucho albo --wykonaj")

    start = time.time()
    log(f"rejestr TERC: {os.path.basename(lt.domyslny_terc())}")
    drzewo = lt.DrzewoTerytorialne(lt.domyslny_terc())
    odmiana = tno.Odmiana(drzewo)

    with psycopg.connect(DSN) as pol:
        bieg = Bieg(pol, drzewo, odmiana, a.na_sucho)
        ostatni, przerobione = 0, 0
        while True:
            with pol.cursor() as kur:
                kur.execute(WYBOR, (ostatni, PARTIA))
                wiersze = kur.fetchall()
            if not wiersze:
                break
            ostatni = wiersze[-1][0]
            bieg.partia(wiersze)
            przerobione += len(wiersze)
            if przerobione % 10000 == 0:
                log(f"{przerobione} pozycji")
            if a.limit and przerobione >= a.limit:
                break

        metryka = {"bieg": BIEG, "pozycji": przerobione, "na_sucho": a.na_sucho,
                   "sekund": round(time.time() - start, 1),
                   "liczniki": dict(sorted(bieg.licz.items(), key=lambda p: -p[1])),
                   "cofniecie": (
                       "UPDATE prawo_miejscowe_budowa.kolejka_reczna SET stan='otwarte', "
                       f"powod = szczegoly->>'powod_przed_v3' WHERE szczegoly->>'bieg_v3' = '{BIEG}'; "
                       "UPDATE prawo_miejscowe_budowa.akt_miejscowy SET organ_id=NULL, "
                       "jednostka_teryt=NULL, poziom_obowiazywania=NULL WHERE organ_id IN "
                       f"(SELECT id FROM prawo_miejscowe_budowa.organ WHERE bieg='{BIEG}')")}
        print(json.dumps(metryka, ensure_ascii=False, indent=2))

        if a.wykonaj:
            with pol.cursor() as kur:
                kur.execute(
                    "INSERT INTO wspolne.dziennik_biegow"
                    " (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)"
                    " VALUES (%s,%s,to_timestamp(%s),now(),%s,%s,%s,%s,'ok')",
                    ("terytorium-prawo-miejscowe", "baza/naprawy/44_terytorium_wada_naglowka.py",
                     start, przerobione,
                     sum(v for k, v in bieg.licz.items() if k.startswith(("przypiete", "zamkniete"))),
                     sum(v for k, v in bieg.licz.items() if k.startswith("zawezone")),
                     json.dumps(metryka, ensure_ascii=False)))
            pol.commit()
            os.makedirs(os.path.dirname(REJESTR), exist_ok=True)
            with open(REJESTR, "w", encoding="utf-8") as f:
                json.dump(metryka, f, ensure_ascii=False, indent=2)
            log(f"rejestr cofniecia: {REJESTR}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
