"""Rozdz. 6 / E6 — dopisanie treści do orzeczeń już stojących w bazie, partiami.

Osobny bieg wobec `orzeczenia_wykaz.py --tylko-tresc`, który całość robi jedną
transakcją, bez odcięcia i bez rejestru wierszy. Tutaj:

* odcięcie na `max(nr)` z chwili startu — wierszy drugiego agenta bieg nie rusza,
* partia = jedna porcja treści, własna transakcja, wpis w dzienniku,
* rejestr `orzecznictwo.rejestr_tresci_bieg` z osobnym wierszem na orzeczenie,
* zapis wyłącznie wypełniający: `WHERE o.tresc IS NULL`,
* cofnięcie biegu po rejestrze (`--cofnij <bieg_id>`).

    python3 baza/ladowanie/orzeczenia_tresc_partiami.py --tryb wstaw
    python3 baza/ladowanie/orzeczenia_tresc_partiami.py --cofnij 58
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import orzeczenia_tresc as tresci  # noqa: E402
from orzeczenia_wspolne import (  # noqa: E402
    KORPUS, KORZEN, NOWY_MATERIAL, WYKAZ_V4, bieg_koniec, bieg_start,
    polaczenie, wczytaj_mape_id, wiersze_jsonl, wymagaj,
)

ETAP = "orzecznictwo-tresc"
SKRYPT = "baza/ladowanie/orzeczenia_tresc_partiami.py"
SCHEMAT, TABELA = "orzecznictwo", "orzeczenie"
REJESTR = "orzecznictwo.rejestr_tresci_bieg"
DZIENNIK = KORZEN / "dzienniki/orzeczenia-tresc-partiami.jsonl"

# Granica partii: tyle znaków treści zbieramy, zanim zamkniemy transakcję.
ZNAKOW_NA_PARTIE = 200_000_000
WIERSZY_NA_PARTIE = 120_000


def _pole(tekst: str) -> str:
    return (tekst.replace("\\", "\\\\").replace("\t", "\\t")
            .replace("\n", "\\n").replace("\r", "\\r"))


def wolne_gb() -> float:
    return shutil.disk_usage("/danaco").free / 2**30


def zapisz_dziennik(wpis: dict) -> None:
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    with open(DZIENNIK, "a", encoding="utf-8") as plik:
        plik.write(json.dumps(wpis, ensure_ascii=False) + "\n")


def zaloz_rejestr(polacz) -> None:
    with polacz.cursor() as kursor:
        kursor.execute(
            f"CREATE TABLE IF NOT EXISTS {REJESTR} ("
            " bieg_id bigint NOT NULL,"
            " nr bigint NOT NULL,"
            " znakow integer NOT NULL,"
            " zrodlo text NOT NULL,"
            " zapisano timestamptz NOT NULL DEFAULT now(),"
            " PRIMARY KEY (bieg_id, nr))")
    polacz.commit()


def wczytaj_pomin(sciezka: str) -> frozenset[int]:
    """Numery wyłączone decyzją Operatora — np. tłumaczenia ETPCz bez zgody."""
    if not sciezka:
        return frozenset()
    numery = set()
    with open(sciezka, encoding="utf-8") as plik:
        for wiersz in plik:
            wiersz = wiersz.strip()
            if not wiersz:
                continue
            if wiersz.startswith("{"):
                rekord = json.loads(wiersz)
                numer = rekord.get("danaco_id", rekord.get("nr"))
            else:
                numer = wiersz
            if numer is not None:
                numery.add(int(numer))
    print(f"wyłączonych decyzją: {len(numery)}", file=sys.stderr, flush=True)
    return frozenset(numery)


def klucze_wykazu() -> set[int]:
    """Numery z wykazu v4 — tylko one mają prawo dostać treść."""
    klucze = set()
    for rekord in wiersze_jsonl(WYKAZ_V4):
        klucze.add(rekord["danaco_id"])
    return klucze


# --- Strumień par (nr, treść) z każdego toru --------------------------------


def pary_korpus(klucze, mapa_id):
    for sciezka in sorted(KORPUS.glob("*/*.jsonl.zst")):
        zrodlo = f"korpus/{sciezka.parent.name}/{sciezka.name}"
        for klucz, tekst, _ in tresci.pary_z_korpusu(sciezka, mapa_id):
            if klucz is None or not tekst or klucz not in klucze:
                continue
            yield klucz, tekst, zrodlo


def pary_portal(wg_portal_id):
    for sciezka in sorted(NOWY_MATERIAL["portal-ms-indeks"].glob("*.jsonl")):
        for portal_id, tekst in tresci.pary_z_portalu(sciezka):
            nr = wg_portal_id.get(portal_id)
            if nr is None or not tekst:
                continue
            yield nr, tekst, f"portal-ms-tresc/{sciezka.name}"


def pary_sn(wg_id_zrodla):
    for sciezka in sorted(NOWY_MATERIAL["sn"].glob("*.jsonl")):
        for id_zrodla, tekst in tresci.pary_z_sn(sciezka):
            nr = wg_id_zrodla.get(str(id_zrodla))
            if nr is None or not tekst:
                continue
            yield nr, tekst, f"sn/{sciezka.name}"


def pary_plikowe(pliki):
    """TK, TSUE, ETPCz, KIO — jeden plik na orzeczenie."""
    for nr, plik in pliki:
        tekst, _ = tresci.tresc_z_pliku(plik)
        if tekst:
            yield nr, tekst, plik.split("/", 1)[0]


# --- Zapis partii -----------------------------------------------------------


def zawez_do_pustych(polacz, pliki: list) -> list:
    """Zostawia z toru plikowego tylko numery bez treści — czytanie i przesyłanie
    plików już wczytanych to sam koszt, bo UPDATE i tak ich nie ruszy."""
    numery = [nr for nr, _ in pliki]
    with polacz.cursor() as kursor:
        kursor.execute("CREATE TEMP TABLE kandydat (nr bigint PRIMARY KEY) "
                       "ON COMMIT DROP")
        with kursor.copy("COPY kandydat (nr) FROM STDIN") as kopia:
            for nr in numery:
                kopia.write(f"{nr}\n")
        kursor.execute(
            f"SELECT k.nr FROM kandydat k JOIN {SCHEMAT}.{TABELA} o ON o.nr = k.nr"
            f" WHERE o.tresc IS NULL")
        puste = {w[0] for w in kursor.fetchall()}
    polacz.commit()
    return [(nr, plik) for nr, plik in pliki if nr in puste]


def zapisz_partie(polacz, bieg_id: int, odciecie: int, sciezka: Path,
                  wierszy: int, znakow: int, tor: str, numer: int,
                  sucho: bool = False) -> dict:
    """Jedna partia = jedna transakcja: COPY do tabeli tymczasowej, wypełnienie
    pustych treści z odcięciem, wpis rejestru z osobnym wierszem na orzeczenie.

    Przy `sucho` partia jest tylko liczona — baza nie jest dotykana wcale."""
    if sucho:
        wpis = {
            "czas": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "bieg_id": bieg_id, "partia": numer, "tor": tor, "sucho": True,
            "wsad_wierszy": wierszy, "wsad_znakow": znakow,
            "wypelnionych": 0, "pominietych": 0,
            "wolne_gb": round(wolne_gb(), 1),
        }
        zapisz_dziennik(wpis)
        print(f"partia {numer} [{tor}] na sucho: wsad {wierszy} / {znakow} zn.",
              file=sys.stderr, flush=True)
        return wpis
    with polacz.cursor() as kursor:
        kursor.execute("CREATE TEMP TABLE wsad (nr bigint PRIMARY KEY, "
                       "tresc text NOT NULL, znakow integer NOT NULL, "
                       "zrodlo text NOT NULL) ON COMMIT DROP")
        with kursor.copy("COPY wsad (nr, tresc, znakow, zrodlo) FROM STDIN") as kopia:
            with open(sciezka, "rb") as plik:
                while (kawalek := plik.read(1 << 22)):
                    kopia.write(kawalek)
        kursor.execute(
            f"WITH zmiana AS ("
            f"  UPDATE {SCHEMAT}.{TABELA} o"
            f"     SET tresc = w.tresc, znakow_tresci = w.znakow"
            f"    FROM wsad w"
            f"   WHERE o.nr = w.nr AND o.nr <= %s AND o.tresc IS NULL"
            f"     AND w.znakow > 0"
            f"  RETURNING o.nr, o.znakow_tresci, w.zrodlo)"
            f" INSERT INTO {REJESTR} (bieg_id, nr, znakow, zrodlo)"
            f" SELECT %s, nr, znakow_tresci, zrodlo FROM zmiana"
            f" ON CONFLICT DO NOTHING", (odciecie, bieg_id))
        wpisanych = kursor.rowcount
    polacz.commit()
    wpis = {
        "czas": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "bieg_id": bieg_id, "partia": numer, "tor": tor,
        "wsad_wierszy": wierszy, "wsad_znakow": znakow,
        "wypelnionych": wpisanych, "pominietych": wierszy - wpisanych,
        "wolne_gb": round(wolne_gb(), 1),
    }
    zapisz_dziennik(wpis)
    print(f"partia {numer} [{tor}]: wsad {wierszy} / {znakow} zn., "
          f"wypełnionych {wpisanych}, wolne {wpis['wolne_gb']} GB",
          file=sys.stderr, flush=True)
    return wpis


def przepusc(polacz, strumien, bieg_id, odciecie, licznik, limit_partii=0,
             tor="korpus", sucho=False, pomin=frozenset()):
    """Dzieli strumień par na partie i zapisuje każdą osobno.

    `pomin` to numery wyłączone decyzją Operatora — nie wchodzą do żadnej partii."""
    katalog = Path(tempfile.mkdtemp(prefix="tresc-partia-"))
    plik = None
    wierszy = znakow = 0
    biezacy_tor = tor
    # Tor portalu niesie ten sam numer w kilku wpisach indeksu. Tabela wsadu
    # ma klucz główny na numerze, więc powtórkę odsiewamy tutaj — pierwsza
    # treść wygrywa, kolejne i tak trafiłyby na wypełnioną już kolumnę.
    w_partii: set[int] = set()
    try:
        for nr, tekst, zrodlo in strumien:
            if nr in pomin:
                licznik["pominietych_decyzja"] = licznik.get(
                    "pominietych_decyzja", 0) + 1
                continue
            if nr in w_partii:
                licznik["powtorek"] = licznik.get("powtorek", 0) + 1
                continue
            if plik is None:
                sciezka = katalog / "partia.copy"
                plik = open(sciezka, "w", encoding="utf-8", newline="")
                biezacy_tor = zrodlo
            w_partii.add(nr)
            plik.write(f"{nr}\t{_pole(tekst)}\t{len(tekst)}\t{_pole(zrodlo)}\n")
            wierszy += 1
            znakow += len(tekst)
            if znakow >= ZNAKOW_NA_PARTIE or wierszy >= WIERSZY_NA_PARTIE:
                plik.close()
                licznik["partii"] += 1
                wpis = zapisz_partie(polacz, bieg_id, odciecie, sciezka,
                                     wierszy, znakow, biezacy_tor,
                                     licznik["partii"], sucho)
                licznik["wypelnionych"] += wpis["wypelnionych"]
                licznik["znakow"] += znakow
                sciezka.unlink(missing_ok=True)
                plik = None
                wierszy = znakow = 0
                w_partii.clear()
                if wolne_gb() < 60:
                    raise RuntimeError(
                        f"Wolnego miejsca {wolne_gb():.0f} GB — bieg wstrzymany.")
                if limit_partii and licznik["partii"] >= limit_partii:
                    return
        if plik is not None:
            plik.close()
            licznik["partii"] += 1
            wpis = zapisz_partie(polacz, bieg_id, odciecie, sciezka, wierszy,
                                 znakow, biezacy_tor, licznik["partii"], sucho)
            licznik["wypelnionych"] += wpis["wypelnionych"]
            licznik["znakow"] += znakow
            sciezka.unlink(missing_ok=True)
    finally:
        if plik is not None and not plik.closed:
            plik.close()
        shutil.rmtree(katalog, ignore_errors=True)


# --- Cofnięcie --------------------------------------------------------------


def cofnij(polacz, bieg_id: int) -> int:
    with polacz.cursor() as kursor:
        kursor.execute(
            f"UPDATE {SCHEMAT}.{TABELA} o SET tresc = NULL, znakow_tresci = 0"
            f"  FROM {REJESTR} r WHERE r.bieg_id = %s AND o.nr = r.nr", (bieg_id,))
        cofnietych = kursor.rowcount
        kursor.execute(f"DELETE FROM {REJESTR} WHERE bieg_id = %s", (bieg_id,))
    polacz.commit()
    zapisz_dziennik({
        "czas": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "bieg_id": bieg_id, "operacja": "cofniecie", "cofnietych": cofnietych,
        "wolne_gb": round(wolne_gb(), 1)})
    print(f"cofnięto {cofnietych} wierszy biegu {bieg_id}", file=sys.stderr)
    return cofnietych


# --- Bieg -------------------------------------------------------------------


def main() -> None:
    arg = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    arg.add_argument("--tryb", choices=("na-sucho", "wstaw"), default="na-sucho")
    arg.add_argument("--dsn", default=None)
    arg.add_argument("--cofnij", type=int, default=0,
                     help="cofnij bieg o podanym identyfikatorze i zakończ")
    arg.add_argument("--partii", type=int, default=0,
                     help="zatrzymaj po N partiach (bieg próbny)")
    arg.add_argument("--tory", default="korpus,portal,sn,plikowe")
    arg.add_argument("--tylko-puste", action="store_true",
                     help="tor plikowy zawęź do wierszy, które nie mają jeszcze "
                          "treści — bez czytania plików już wczytanych")
    arg.add_argument("--pomin", default="",
                     help="plik z numerami wyłączonymi decyzją Operatora "
                          "(JSONL z polem danaco_id/nr albo sam numer w wierszu)")
    opcje = arg.parse_args()

    if opcje.cofnij:
        polacz = polaczenie(opcje.dsn)
        try:
            cofnij(polacz, opcje.cofnij)
        finally:
            polacz.close()
        return

    sucho = opcje.tryb == "na-sucho"
    pomin = wczytaj_pomin(opcje.pomin)
    wymagaj(WYKAZ_V4, KORPUS)
    polacz = polaczenie(opcje.dsn)
    if not sucho:
        zaloz_rejestr(polacz)
    with polacz.cursor() as kursor:
        kursor.execute(f"SELECT max(nr), count(*) FROM {SCHEMAT}.{TABELA}")
        odciecie, stan = kursor.fetchone()
    polacz.commit()
    print(f"odcięcie max(nr) = {odciecie}, wierszy w tabeli {stan}",
          file=sys.stderr, flush=True)

    tory = set(opcje.tory.split(","))
    klucze = klucze_wykazu()
    print(f"wykaz v4: {len(klucze)} numerów", file=sys.stderr, flush=True)

    wg_portal_id, wg_id_zrodla, pliki = {}, {}, []
    if {"portal", "sn", "plikowe"} & tory:
        for rekord in wiersze_jsonl(WYKAZ_V4):
            nr = rekord["danaco_id"]
            plik = rekord.get("plik") or ""
            if rekord.get("portal_id"):
                wg_portal_id[rekord["portal_id"]] = nr
            if rekord.get("id_zrodla") is not None and plik.startswith("sn/"):
                wg_id_zrodla[str(rekord["id_zrodla"])] = nr
            if plik.split("/", 1)[0] in ("tk-ipo", "tsue-cellar",
                                         "etpcz-hudoc", "kio-uzp"):
                pliki.append((nr, plik))
    if opcje.tylko_puste and pliki:
        pliki = zawez_do_pustych(polacz, pliki)
        print(f"tor plikowy zawężony do pustych: {len(pliki)}",
              file=sys.stderr, flush=True)

    mapa_id = wczytaj_mape_id() if "korpus" in tory else {}
    bieg_id = 0 if sucho else bieg_start(polacz, ETAP, SKRYPT)
    polacz.commit()
    print(f"bieg_id = {bieg_id}", file=sys.stderr, flush=True)
    licznik = {"partii": 0, "wypelnionych": 0, "znakow": 0}
    wynik = "ok"
    try:
        if "korpus" in tory:
            przepusc(polacz, pary_korpus(klucze, mapa_id), bieg_id, odciecie,
                     licznik, opcje.partii, "korpus", sucho, pomin)
        if "portal" in tory and not (opcje.partii and licznik["partii"] >= opcje.partii):
            przepusc(polacz, pary_portal(wg_portal_id), bieg_id, odciecie,
                     licznik, opcje.partii, "portal", sucho, pomin)
        if "sn" in tory and not (opcje.partii and licznik["partii"] >= opcje.partii):
            przepusc(polacz, pary_sn(wg_id_zrodla), bieg_id, odciecie,
                     licznik, opcje.partii, "sn", sucho, pomin)
        if "plikowe" in tory and not (opcje.partii and licznik["partii"] >= opcje.partii):
            przepusc(polacz, pary_plikowe(pliki), bieg_id, odciecie,
                     licznik, opcje.partii, "plikowe", sucho, pomin)
    except Exception:
        wynik = "blad"
        raise
    finally:
        if not sucho:
            bieg_koniec(polacz, bieg_id, wynik, len(klucze),
                        licznik["wypelnionych"], 0,
                        {"odciecie_nr": odciecie, "partii": licznik["partii"],
                         "znakow": licznik["znakow"], "tory": sorted(tory)})
            polacz.commit()
        polacz.close()
    print(json.dumps({"bieg_id": bieg_id, **licznik}, ensure_ascii=False))


if __name__ == "__main__":
    main()
