#!/usr/bin/env python3
"""Wczytanie aktów prawa miejscowego do schematu `prawo_miejscowe_budowa`.

Wejściem są teksty z `zrodla/teksty/DzUrzWoj/<wojewodztwo>/<rok>/` oraz wykazy
`zrodla_biblioteka/akty-prawne/lokalne/<wojewodztwo>/<rok>/_wykaz*.json`. Nagłówek rozbiera
`baza/segmentacja/lokalne_naglowek.py`, terytorium przypina `lokalne_terytorium.py`.

Zapisy są wyłącznie addytywne: każdy wiersz niesie `bieg`, cofnięcie to DELETE po biegu.
Partie po `--partia` aktów, każda w osobnej transakcji — bieg jest wznawialny.
"""
from __future__ import annotations

import argparse
import datetime
import json
import multiprocessing
import os
import re
import sys
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KORZEN / "baza" / "segmentacja"))
import lokalne_naglowek as ln
import lokalne_terytorium as lt

TEKSTY = KORZEN / "zrodla_biblioteka" / "teksty" / "DzUrzWoj"
WYKAZY = KORZEN / "zrodla_biblioteka" / "akty-prawne" / "lokalne"
DSN = os.environ.get("DANACO_LEX_DSN", "postgresql://lex_budowa@127.0.0.1:5432/lex")
SCHEMAT = "prawo_miejscowe_budowa"

# Nazwa katalogu (bez znaków diakrytycznych) -> nazwa województwa.
WOJEWODZTWA = {ln.bez_znakow(n): n for n in ln.WOJEWODZTWA.values()}

# Roczniki archiwalne (do 2011) numeruja pozycje w obrebie numeru dziennika:
# `DzUrzWoj-malopolskie_2009_154-01124.txt` to dziennik nr 154, pozycja 1124.
# Nowsze roczniki maja numeracje ciagla w roku i czlonu z numerem dziennika nie niosa.
R_PLIK = re.compile(
    r"^(?:DzUrzWoj|DUW)-(?P<woj>[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż0-9-]+)"
    r"_(?P<rok>\d{4})_(?:(?P<nr_dziennika>\d+)-)?(?P<poz>\d+)\.txt$")
R_TYTUL_NR = re.compile(r"\bNr\s+(\S+)", re.IGNORECASE)
R_TYTUL_SPRAWA = re.compile(r"\bw\s+sprawie\b\s*:?\s*(?P<p>.+)$", re.IGNORECASE | re.DOTALL)
R_TYTUL_ORGAN = re.compile(
    r"\b(Rady|Sejmiku|Zarządu|Wójta|Burmistrza|Prezydenta|Starosty|Wojewody|Marszałka)\s+"
    r"(?P<reszta>.+?)\s+z\s+dnia\b", re.IGNORECASE)

PROG_ZNAKOW = 200
# Ponad ten rozmiar tekst nie jest wczytywany — akt idzie do kolejki z powodem.
# Limit jest nasz, nie bazy: PostgreSQL przyjmuje w polu tekstowym do 1 GB.
# Chroni pamięć przy wielu procesach naraz, więc przy podnoszeniu go trzeba
# zejść z równoległością. Zmierzone 16.09.2026: 137 aktów prawa miejscowego
# przekracza 40 MB — to uchwały budżetowe z załącznikami tabelarycznymi,
# materiał prawdziwy, nie śmieć. Podnosi się zmienną DANACO_LIMIT_TEKSTU.
LIMIT_TEKSTU = int(os.environ.get("DANACO_LIMIT_TEKSTU", "40000000"))


def _pliki() -> list[Path]:
    wynik: list[Path] = []
    for kat_woj in sorted(TEKSTY.iterdir()):
        if not kat_woj.is_dir():
            continue
        for kat_rok in sorted(kat_woj.iterdir()):
            if kat_rok.is_dir():
                wynik.extend(sorted(kat_rok.glob("*.txt")))
    return wynik


def _adres(sciezka: Path) -> tuple[str, int, int] | None:
    """Trojka wojewodztwo-rok-pozycja wyprowadzona z nazwy pliku i sciezki."""
    t = R_PLIK.match(sciezka.name)
    if not t:
        return None
    woj = WOJEWODZTWA.get(sciezka.parent.parent.name)
    if not woj:
        return None
    return (woj, int(t.group("rok")), int(t.group("poz")))


def _wykazy() -> dict[tuple[str, int, int], dict]:
    """Metadane z wykazów pobierania, kluczowane trójką województwo-rok-pozycja."""
    wynik: dict[tuple[str, int, int], dict] = {}
    if not WYKAZY.is_dir():
        return wynik
    for kat_woj in sorted(WYKAZY.iterdir()):
        if not kat_woj.is_dir():
            continue
        woj = WOJEWODZTWA.get(kat_woj.name)
        if not woj:
            continue
        for plik in sorted(kat_woj.glob("*/_wykaz*.json")):
            try:
                dane = json.loads(plik.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for poz in dane.get("items", []) if isinstance(dane, dict) else dane:
                rok, numer = poz.get("year"), poz.get("pos")
                if rok and numer:
                    wynik[(woj, int(rok), int(numer))] = poz
    return wynik


def _rozbierz(sciezka_txt: str) -> dict | None:
    """Rozbiór nagłówka jednego pliku. Wykonywany w procesie roboczym."""
    sciezka = Path(sciezka_txt)
    trafienie = R_PLIK.match(sciezka.name)
    if not trafienie:
        return {"plik": sciezka_txt, "odrzut": "nazwa pliku niezgodna z wzorcem DzUrzWoj"}
    rozmiar = sciezka.stat().st_size
    woj = WOJEWODZTWA.get(sciezka.parent.parent.name)
    if not woj:
        return {"plik": sciezka_txt, "odrzut": "nieznane województwo w ścieżce"}
    if rozmiar < PROG_ZNAKOW:
        return {"plik": sciezka_txt, "odrzut": "plik pusty albo za krótki"}
    if rozmiar > LIMIT_TEKSTU:
        return {"plik": sciezka_txt, "odrzut": f"tekst ponad limit ({rozmiar} bajtów)"}
    naglowek = ln.rozbierz_plik(sciezka_txt)
    rekord = naglowek.jako_slownik()
    rekord["plik"] = sciezka_txt
    rekord["rozmiar"] = rozmiar
    rekord["wojewodztwo_sciezki"] = woj
    rekord["rok_sciezki"] = int(trafienie.group("rok"))
    rekord["pozycja_sciezki"] = int(trafienie.group("poz"))
    rekord["nr_dziennika_sciezki"] = trafienie.group("nr_dziennika")
    return _bez_nul(rekord)


def _uzupelnij(rekord: dict, wykaz: dict | None) -> None:
    """Braki nagłówka uzupełnia wykaz pobierania; nic nie jest nadpisywane."""
    if not wykaz:
        return
    tytul = (wykaz.get("title") or "").strip()
    if not rekord.get("data_ogloszenia") and wykaz.get("announcementDate"):
        rekord["data_ogloszenia"] = wykaz["announcementDate"][:10]
    if not rekord.get("data_podjecia") and wykaz.get("promulgation"):
        rekord["data_podjecia"] = wykaz["promulgation"][:10]
    if not rekord.get("typ_surowy") and wykaz.get("type"):
        rekord["typ_surowy"] = wykaz["type"]
    # Wykaz wydawcy podaje rodzaj aktu słowem („Uchwała", „Zarządzenie",
    # „Porozumienie"), a kolumna `typ` trzyma postać znormalizowaną. Dotąd
    # uzupełniany był wyłącznie `typ_surowy`, więc 229 607 aktów miało rodzaj
    # zapisany u wydawcy i puste pole własne — filtr „rodzaj aktu" w kaskadzie
    # ich nie widział. Normalizujemy tą samą tablicą, której używa rozbiór
    # nagłówka, więc nazwy są jedne dla całej gałęzi.
    if not rekord.get("typ") and rekord.get("typ_surowy"):
        znormalizowany, _ = ln._rozpoznaj_typ(rekord["typ_surowy"])
        if znormalizowany:
            rekord["typ"] = znormalizowany
    if not rekord.get("numer_aktu") and tytul:
        t = R_TYTUL_NR.search(tytul)
        if t:
            rekord["numer_aktu"] = t.group(1).rstrip(".,")
    if not rekord.get("przedmiot") and tytul:
        t = R_TYTUL_SPRAWA.search(tytul)
        if t:
            rekord["przedmiot"] = re.sub(r"\s+", " ", t.group("p")).strip(" .:,")
    if not rekord.get("organ") and tytul:
        t = R_TYTUL_ORGAN.search(tytul)
        if t:
            rekord["organ"] = re.sub(r"\s+", " ", t.group(0)[: t.end("reszta") - t.start()]).strip()


def _bez_nul(wartosc):
    """Usuwa bajt NUL z kazdego napisu w rekordzie — PostgreSQL go w polu text nie przyjmie.

    Skany z OCR-u rocznikow archiwalnych przynosza NUL nie tylko w tresci, ale i w
    polach naglowka (organ, przedmiot, podstawy prawne).
    """
    if isinstance(wartosc, str):
        return wartosc.replace("\x00", "")
    if isinstance(wartosc, dict):
        return {k: _bez_nul(v) for k, v in wartosc.items()}
    if isinstance(wartosc, list):
        return [_bez_nul(v) for v in wartosc]
    return wartosc


def _data(wartosc) -> str | None:
    """Data z naglowka bywa niemozliwa (31 czerwca) - taka idzie do bazy jako pusta."""
    if not wartosc:
        return None
    try:
        datetime.date.fromisoformat(str(wartosc)[:10])
    except ValueError:
        return None
    return str(wartosc)[:10]


def _rodzaj_organu(organ: str) -> str | None:
    o = organ.upper()
    for wzorzec, rodzaj in (
        (r"^RAD[YA]\s+POWIATU", "rada-powiatu"),
        (r"^RAD[YA]", "rada-gminy"),
        (r"^SEJMIK", "sejmik-wojewodztwa"),
        (r"^ZARZĄD[U]?\s+POWIATU", "zarzad-powiatu"),
        (r"^ZARZĄD[U]?\s+WOJEWÓDZTWA", "zarzad-wojewodztwa"),
        (r"^ZARZĄD", "zarzad"),
        (r"^WÓJT", "wojt"),
        (r"^BURMISTRZ", "burmistrz"),
        (r"^PREZYDENT", "prezydent-miasta"),
        (r"^STAROST", "starosta"),
        (r"^WOJEWOD", "wojewoda"),
        (r"^MARSZAŁ", "marszalek-wojewodztwa"),
        (r"^KOMISARZ", "komisarz-wyborczy"),
        (r"^REGIONALNEJ?\s+IZB", "regionalna-izba-obrachunkowa"),
        (r"^DYREKTOR", "dyrektor"),
        (r"^PREZES", "prezes"),
    ):
        if re.match(wzorzec, o):
            return rodzaj
    return None


def wczytaj_teryt(polaczenie: psycopg.Connection, drzewo: lt.DrzewoTerytorialne,
                  bieg: str) -> int:
    """Drzewo TERC do `jednostka_terytorialna`. Wiersze już wczytane są pomijane."""
    with polaczenie.cursor() as kur:
        kur.execute(f"SELECT teryt FROM {SCHEMAT}.jednostka_terytorialna")
        istnieje = {w[0] for w in kur.fetchall()}
        kolejnosc = {"wojewodztwo": 0, "powiat": 1, "gmina": 2}
        nowe = [j for j in drzewo.jednostki.values() if j.teryt not in istnieje]
        nowe.sort(key=lambda j: (kolejnosc[j.poziom], j.teryt))
        for j in nowe:
            kur.execute(
                f"INSERT INTO {SCHEMAT}.jednostka_terytorialna "
                "(teryt, poziom, nazwa, rodzaj_kod, rodzaj, woj, pow, gmi, rodzic_teryt, bieg) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (j.teryt, j.poziom, j.nazwa, j.rodzaj_kod, j.rodzaj, j.woj, j.pow, j.gmi,
                 j.rodzic_teryt, bieg))
    polaczenie.commit()
    return len(nowe)


class Ladowarka:
    def __init__(self, polaczenie: psycopg.Connection, bieg: str,
                 drzewo: lt.DrzewoTerytorialne, wykazy: dict):
        self.pol = polaczenie
        self.bieg = bieg
        self.drzewo = drzewo
        self.wykazy = wykazy
        self.organy: dict[str, int] = {}
        self.teryt: set[str] = set()
        self.liczniki = {
            "akty": 0, "tekst": 0, "podstawy": 0, "kolejka": 0, "odrzucone": 0,
            "przypiete": 0, "naglowek_kompletny": 0, "organy": 0,
        }
        self.wg_wojewodztwa: dict[str, int] = {}
        self.wg_roku: dict[str, int] = {}
        self.powody_odrzutu: dict[str, int] = {}
        self.powody_kolejki: dict[str, int] = {}
        with self.pol.cursor() as kur:
            kur.execute(f"SELECT teryt FROM {SCHEMAT}.jednostka_terytorialna")
            self.teryt = {w[0] for w in kur.fetchall()}
            # Organy z wszystkich biegow - nowy bieg korzysta z juz zapisanych, nie dubluje ich.
            kur.execute(f"SELECT nazwa_klucz, id FROM {SCHEMAT}.organ ORDER BY id DESC")
            self.organy = dict(kur.fetchall())

    def _organ_id(self, kur, organ: str, przypiecie) -> int:
        klucz = ln.bez_znakow(re.sub(r"\s+", " ", organ)).strip(" .,")
        znany = self.organy.get(klucz)
        if znany is not None:
            return znany
        teryt = przypiecie.teryt if przypiecie.teryt in self.teryt else None
        kur.execute(
            f"INSERT INTO {SCHEMAT}.organ (nazwa_urzedowa, nazwa_klucz, rodzaj, "
            "jednostka_teryt, poziom, bieg) VALUES (%s,%s,%s,%s,%s,%s) RETURNING id",
            (organ[:500], klucz, _rodzaj_organu(organ), teryt,
             przypiecie.poziom if teryt else None, self.bieg))
        nowy = kur.fetchone()[0]
        self.organy[klucz] = nowy
        self.liczniki["organy"] += 1
        return nowy

    def partia(self, rekordy: list[dict]) -> None:
        with self.pol.cursor() as kur:
            for r in rekordy:
                if r is None:
                    continue
                if r.get("odrzut"):
                    self._odrzut(kur, r)
                    continue
                self._akt(kur, r)
        self.pol.commit()

    def _odrzut(self, kur, r: dict) -> None:
        self.liczniki["odrzucone"] += 1
        powod = r["odrzut"]
        self.powody_odrzutu[powod] = self.powody_odrzutu.get(powod, 0) + 1
        kur.execute(
            f"INSERT INTO {SCHEMAT}.kolejka_reczna (plik_zrodlowy, obszar, powod, bieg) "
            "VALUES (%s,'tekst',%s,%s)", (r["plik"], powod, self.bieg))
        self.liczniki["kolejka"] += 1

    def _akt(self, kur, r: dict) -> None:
        woj = r["wojewodztwo_sciezki"]
        rok, poz = r["rok_sciezki"], r["pozycja_sciezki"]
        _uzupelnij(r, self.wykazy.get((woj, rok, poz)))
        # Wykaz pobierania tez bywa z NUL-em — czyscimy powtornie po uzupelnieniu brakow.
        r = _bez_nul(r)
        if not r.get("publikator") and r.get("nr_dziennika_sciezki"):
            r["publikator"] = f"Nr {int(r['nr_dziennika_sciezki'])}"
        r["data_ogloszenia"] = _data(r.get("data_ogloszenia"))
        r["data_podjecia"] = _data(r.get("data_podjecia"))
        przypiecie = self.drzewo.przypnij(r.get("organ"), woj)
        organ_id = None
        if r.get("organ"):
            organ_id = self._organ_id(kur, r["organ"], przypiecie)
        teryt = przypiecie.teryt if przypiecie.teryt in self.teryt else None
        klucz = f"{ln.bez_znakow(woj)}-{rok}-{poz}"
        kur.execute(
            f"INSERT INTO {SCHEMAT}.akt_miejscowy "
            "(klucz, wojewodztwo, rok, pozycja, publikator, data_ogloszenia, typ, typ_surowy,"
            " numer_aktu, organ_id, organ_surowy, data_podjecia, przedmiot, jednostka_teryt,"
            " poziom_obowiazywania, naglowek_kompletny, plik_zrodlowy, nr, bieg) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,"
            "nextval('wspolne.danacolex_nr_seq'),%s) "
            # Klucz jednoznaczny nie może obejmować znacznika biegu: ten sam akt
            # wczytany drugim biegiem wchodził wtedy po raz drugi i dostawał
            # wiersz bez numeru DanacoLex (adres trwały w rejestrze był już
            # zajęty). Tak powstało 2 614 dubli 16.09 i kolejne 601 w nocy
            # 17.09. Adres pozycji jest jednoznaczny sam z siebie i on
            # rozstrzyga — pilnuje tego `akt_miejscowy_adres_jednoznaczny`.
            "ON CONFLICT (wojewodztwo, rok, pozycja) DO NOTHING RETURNING id",
            (klucz, woj, rok, poz, r.get("publikator"), r.get("data_ogloszenia"),
             r.get("typ"), r.get("typ_surowy"), (r.get("numer_aktu") or None),
             organ_id, r.get("organ"), r.get("data_podjecia"), r.get("przedmiot"),
             teryt, przypiecie.poziom if teryt else None, bool(r.get("kompletny")),
             r["plik"], self.bieg))
        wiersz = kur.fetchone()
        if wiersz is None:
            return
        akt_id = wiersz[0]
        self.liczniki["akty"] += 1
        self.wg_wojewodztwa[woj] = self.wg_wojewodztwa.get(woj, 0) + 1
        self.wg_roku[str(rok)] = self.wg_roku.get(str(rok), 0) + 1
        if r.get("kompletny"):
            self.liczniki["naglowek_kompletny"] += 1
        if teryt:
            self.liczniki["przypiete"] += 1
        else:
            powod = przypiecie.powod_kolejki or "terytorium nierozstrzygnięte"
            haslo = powod.split(":")[0]
            self.powody_kolejki[haslo] = self.powody_kolejki.get(haslo, 0) + 1
            kur.execute(
                f"INSERT INTO {SCHEMAT}.kolejka_reczna "
                "(klucz, plik_zrodlowy, obszar, powod, szczegoly, bieg) "
                "VALUES (%s,%s,'terytorium',%s,%s,%s)",
                (klucz, r["plik"], powod,
                 json.dumps({"organ": r.get("organ")}, ensure_ascii=False), self.bieg))
            self.liczniki["kolejka"] += 1

        tekst = Path(r["plik"]).read_text(encoding="utf-8", errors="replace")
        # PostgreSQL odrzuca bajt NUL w polu text; wyciag z PDF potrafi go przyniesc.
        tekst = tekst.replace("\x00", "")
        if tekst.strip():
            kur.execute(
                f"INSERT INTO {SCHEMAT}.tekst_aktu "
                "(akt_id, tekst, liczba_znakow, zrodlo, bieg) VALUES (%s,%s,%s,%s,%s)",
                (akt_id, tekst, len(tekst), "pdftotext -layout", self.bieg))
            self.liczniki["tekst"] += 1

        for kolejnosc, p in enumerate(r.get("podstawy_prawne") or []):
            adres = (p.get("adresy") or [{}])[0]
            kur.execute(
                f"INSERT INTO {SCHEMAT}.podstawa_prawna "
                "(akt_id, rodzaj, wydawca, tytul, data_aktu, adres_surowy, dziennik,"
                " dzu_rok, dzu_pozycja, kolejnosc, bieg) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (akt_id, "ustawa" if p.get("rodzaj") == "ustawa" else "rozporzadzenie",
                 p.get("wydawca"), (p.get("tytul") or None), _data(p.get("data_aktu")),
                 p.get("adres_surowy"), adres.get("dziennik"), adres.get("rok"),
                 adres.get("pozycja"), kolejnosc, self.bieg))
            self.liczniki["podstawy"] += 1


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bieg", default="prawo-miejscowe-2026-09-16")
    p.add_argument("--partia", type=int, default=2000)
    p.add_argument("--procesy", type=int, default=12)
    p.add_argument("--limit", type=int, default=0, help="tylko tyle plików (próba)")
    p.add_argument("--metryka", default=str(KORZEN / "dzienniki" / "prawo-miejscowe-wczytanie.json"))
    a = p.parse_args(argv)

    poczatek = time.time()
    pliki = _pliki()
    if a.limit:
        pliki = pliki[: a.limit]
    wykazy = _wykazy()
    drzewo = lt.DrzewoTerytorialne(lt.domyslny_terc())

    with psycopg.connect(DSN) as pol:
        pol.execute("SET lock_timeout = '10s'")
        pol.execute("SET statement_timeout = '600s'")
        nowe_teryt = wczytaj_teryt(pol, drzewo, a.bieg)
        with pol.cursor() as kur:
            kur.execute(
                f"SELECT wojewodztwo, rok, pozycja FROM {SCHEMAT}.akt_miejscowy")
            zrobione = {(w[0], w[1], w[2]) for w in kur.fetchall()}
            # Pomijamy tylko zywe odrzuty ladowarki. Wpisy zamkniete (`rozstrzygniete`)
            # oraz wpisy segmentacji dotycza aktow juz wczytanych i blokowac nie moga.
            kur.execute(
                f"SELECT plik_zrodlowy FROM {SCHEMAT}.kolejka_reczna "
                "WHERE obszar = 'tekst' AND stan = 'otwarte' AND powod NOT LIKE 'segmentacja%%'")
            odrzucone = {w[0] for w in kur.fetchall()}
        do_zrobienia = [str(x) for x in pliki
                        if str(x) not in odrzucone and _adres(x) not in zrobione]
        print(f"plików {len(pliki)}, do zrobienia {len(do_zrobienia)}, "
              f"nowych jednostek TERC {nowe_teryt}", flush=True)

        ladowarka = Ladowarka(pol, a.bieg, drzewo, wykazy)
        bufor: list[dict] = []
        zrobiono = 0
        with multiprocessing.Pool(a.procesy) as pula:
            for rekord in pula.imap(_rozbierz, do_zrobienia, chunksize=64):
                bufor.append(rekord)
                if len(bufor) >= a.partia:
                    ladowarka.partia(bufor)
                    zrobiono += len(bufor)
                    bufor = []
                    print(f"{zrobiono}/{len(do_zrobienia)} akty={ladowarka.liczniki['akty']} "
                          f"czas={time.time() - poczatek:.0f}s", flush=True)
        if bufor:
            ladowarka.partia(bufor)
            zrobiono += len(bufor)

        metryka = {
            "bieg": a.bieg,
            "plikow": len(pliki),
            "przerobiono": zrobiono,
            "jednostki_terc_nowe": nowe_teryt,
            "liczniki": ladowarka.liczniki,
            "wg_wojewodztwa": dict(sorted(ladowarka.wg_wojewodztwa.items())),
            "wg_roku": dict(sorted(ladowarka.wg_roku.items())),
            "powody_odrzutu": ladowarka.powody_odrzutu,
            "powody_kolejki": ladowarka.powody_kolejki,
            "sekund": round(time.time() - poczatek, 1),
        }
        Path(a.metryka).parent.mkdir(parents=True, exist_ok=True)
        Path(a.metryka).write_text(json.dumps(metryka, ensure_ascii=False, indent=2) + "\n",
                                   encoding="utf-8")
        print(json.dumps(metryka, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
