#!/usr/bin/env python3
"""Pobranie aktów z dzienników resortowych prowadzonych na portalu gov.pl.

Część resortów nie stoi na Legislatorze — wykaz aktów jest tam „rejestrem"
portalu gov.pl. Wszystkie te publikatory mają jeden szkielet, więc obsługuje je
jeden pobieracz:

  1. strona rejestru niesie identyfikator `registerVue-<pageId>`,
  2. `https://www.gov.pl/api/data/registers/search?pageId=<pageId>` oddaje
     wszystkie rekordy z metryką (rok, pozycja, typ, tytuł, daty, status),
  3. rekord wskazuje `pageUrl` — stronę aktu, pod którą wisi załącznik PDF,
  4. PDF ma warstwę tekstową, więc wyciąg robi `pdftotext`, bez OCR.

PDF jest plikiem roboczym: po wyciągnięciu tekstu znika. W składzie zostaje
wyłącznie `.txt`, nazwany adresem publikacyjnym wydawcy.

Użycie:
    pobierz_govpl.py                      # wszystkie publikatory z rejestru
    pobierz_govpl.py --publikatory ms,mf
"""

from __future__ import annotations

import argparse
import json
import re
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pobierz import (  # noqa: E402
    GALEZIE,
    PROG_ZNAKOW,
    WYKAZY,
    pobierz,
    sciezka_aktu,
    sciezka_roznicy,
    zapisz_roznice,
)

REJESTR = Path(__file__).resolve().parent / "publikatory_govpl.tsv"
DZIENNIK = Path(__file__).resolve().parents[2] / "dzienniki" / "dzienniki-resortowe-govpl.log"
API_REJESTRU = "https://www.gov.pl/api/data/registers/search?pageId={}"
PORTAL = "https://www.gov.pl"
WATKI = 16
LIMIT_CZASU_PDF = 180


def czytaj_rejestr() -> list[dict]:
    publikatory = []
    for wiersz in REJESTR.read_text(encoding="utf-8").splitlines():
        if not wiersz.strip() or wiersz.startswith("#"):
            continue
        grupa, skrot, katalog, strona, adres, nazwa = wiersz.split("\t")
        publikatory.append(
            {
                "grupa": grupa,
                "skrot": skrot,
                "katalog": katalog,
                "pageId": strona,
                "adres": adres,
                "nazwa": nazwa,
            }
        )
    return publikatory


def rekordy(strona: str) -> list[dict]:
    dane = json.loads(pobierz(API_REJESTRU.format(strona)).decode("utf-8", errors="replace"))
    return dane if isinstance(dane, list) else []


def wartosc_listy(surowa: str) -> str:
    """Pola słownikowe rejestru przychodzą jako JSON w tekście: [{"id":…,"value":…}]."""
    surowa = (surowa or "").strip()
    if not surowa.startswith("["):
        return surowa
    try:
        return ", ".join(str(w.get("value", "")) for w in json.loads(surowa))
    except (ValueError, AttributeError):
        return surowa


def pole(rekord: dict, *nazwy: str) -> str:
    """Wartość kolumny rejestru. Dopasowanie luźne, bo każdy wydawca nazywa
    kolumny po swojemu: „Pozycja" i „Poz.", „Status aktu" z dodatkową spacją."""
    szukane = [n.strip().lower().rstrip(".") for n in nazwy]
    klucze = {k: k.strip().lower().rstrip(".") for k in rekord}
    for nazwa in szukane:
        for surowy, znormalizowany in klucze.items():
            if znormalizowany == nazwa:
                return wartosc_listy(str(rekord[surowy] or ""))
    for nazwa in szukane:
        for surowy, znormalizowany in klucze.items():
            if znormalizowany.startswith(nazwa) or nazwa.startswith(znormalizowany):
                return wartosc_listy(str(rekord[surowy] or ""))
    return ""


def adres_zalacznika(strona_aktu: str) -> str | None:
    """Pierwszy załącznik strony aktu — tam leży ogłoszony tekst."""
    if not strona_aktu.startswith("http"):
        strona_aktu = PORTAL + strona_aktu
    tresc = pobierz(strona_aktu).decode("utf-8", errors="replace")
    trafienie = re.search(r'href="(/attachment/[0-9a-f-]+)"', tresc)
    return PORTAL + trafienie.group(1) if trafienie else None


def tekst_z_pdf(surowy: bytes) -> str:
    with tempfile.TemporaryDirectory() as katalog:
        plik = Path(katalog) / "akt.pdf"
        plik.write_bytes(surowy)
        wynik = subprocess.run(
            ["pdftotext", "-layout", str(plik), "-"],
            capture_output=True,
            timeout=LIMIT_CZASU_PDF,
        )
    return wynik.stdout.decode("utf-8", errors="replace").strip()


def rok_i_pozycja(rekord: dict) -> tuple[int, int] | None:
    rok, pozycja = pole(rekord, "Rok"), pole(rekord, "Pozycja", "Poz")
    cyfry_roku = re.search(r"\d{4}", rok)
    cyfry_pozycji = re.search(r"\d+", pozycja)
    if not cyfry_roku or not cyfry_pozycji:
        return None
    return int(cyfry_roku.group()), int(cyfry_pozycji.group())


def jeden_akt(galaz: str, katalog: str, skrot: str, rekord: dict) -> tuple[str, int]:
    adres = rok_i_pozycja(rekord)
    if adres is None:
        return "bez_adresu", 0
    rok, pozycja = adres
    cel = sciezka_aktu(galaz, katalog, skrot, rok, str(pozycja))
    if cel.exists() and cel.stat().st_size > PROG_ZNAKOW:
        return "byl", cel.stat().st_size
    strona = pole(rekord, "pageUrl")
    if not strona:
        return "bez_strony", 0
    zalacznik = adres_zalacznika(strona)
    if not zalacznik:
        return "bez_zalacznika", 0
    tekst = tekst_z_pdf(pobierz(zalacznik))
    if len(tekst) < PROG_ZNAKOW:
        return "pusty", len(tekst)
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst + "\n", encoding="utf-8")
    return "nowy", len(tekst)


def zapisz_wykaz(katalog: str, rok: int, pozycje: list[dict]) -> None:
    cel = WYKAZY / katalog / f"{rok}.tsv"
    cel.parent.mkdir(parents=True, exist_ok=True)
    wiersze = ["eli\trok\tpoz\ttyp\tstatus\tadres_publikacyjny\togloszenie\ttytul"]
    for rekord in sorted(pozycje, key=lambda r: rok_i_pozycja(r)[1]):
        _, pozycja = rok_i_pozycja(rekord)
        wiersze.append(
            "\t".join(
                pola.replace("\t", " ").replace("\n", " ")
                for pola in (
                    "",
                    str(rok),
                    str(pozycja),
                    pole(rekord, "Typ"),
                    pole(rekord, "Status aktu", "Status aktu "),
                    "",
                    pole(rekord, "Data ogłoszenia"),
                    pole(rekord, "Tytuł aktu"),
                )
            )
        )
    tymczasowy = cel.with_suffix(".tsv.tmp")
    tymczasowy.write_text("\n".join(wiersze) + "\n", encoding="utf-8")
    os.replace(tymczasowy, cel)


def roznica(wybrane: set[str] | None, data: str) -> None:
    """Porownanie rejestru gov.pl z zawartoscia dysku; dopisuje do tego samego pliku."""
    cel = sciezka_roznicy(data)
    for publikator in czytaj_rejestr():
        skrot = publikator["skrot"]
        if wybrane and skrot not in wybrane:
            continue
        galaz, katalog = GALEZIE[publikator["grupa"]], publikator["katalog"]
        try:
            wszystkie = rekordy(publikator["pageId"])
        except Exception as blad:
            print(f"{skrot} BLAD rejestru: {blad}", flush=True)
            continue
        po_latach: dict[int, list[dict]] = {}
        for rekord in wszystkie:
            adres = rok_i_pozycja(rekord)
            if adres:
                po_latach.setdefault(adres[0], []).append(rekord)
        wiersze: list[tuple[str, str, str, int, str]] = []
        deklarowane = 0
        for rok in sorted(po_latach):
            zapisz_wykaz(katalog, rok, po_latach[rok])
            for rekord in po_latach[rok]:
                deklarowane += 1
                poz = str(rok_i_pozycja(rekord)[1])
                sciezka = sciezka_aktu(galaz, katalog, skrot, rok, poz)
                if not (sciezka.exists() and sciezka.stat().st_size > PROG_ZNAKOW):
                    wiersze.append(("govpl", skrot, katalog, rok, poz))
        zapisz_roznice(wiersze, cel)
        print(f"{skrot} deklarowane={deklarowane} brakuje={len(wiersze)}", flush=True)
    print(f"roznica zapisana: {cel}", flush=True)


def bieg_z_roznicy(plik: Path) -> None:
    """Pobranie pozycji toru gov.pl wskazanych plikiem roznicy."""
    po_skrocie = {p["skrot"]: p for p in czytaj_rejestr()}
    potrzebne: dict[str, set[tuple[int, int]]] = {}
    for wiersz in plik.read_text(encoding="utf-8").splitlines():
        pola = wiersz.split("\t")
        if len(pola) < 5 or pola[0] != "govpl":
            continue
        potrzebne.setdefault(pola[1], set()).add((int(pola[3]), int(pola[4])))
    licznik = {
        "nowy": 0,
        "byl": 0,
        "pusty": 0,
        "bez_adresu": 0,
        "bez_strony": 0,
        "bez_zalacznika": 0,
        "blad": 0,
    }
    for skrot, adresy in sorted(potrzebne.items()):
        publikator = po_skrocie.get(skrot)
        if not publikator:
            continue
        galaz, katalog = GALEZIE[publikator["grupa"]], publikator["katalog"]
        wybrane = [r for r in rekordy(publikator["pageId"]) if rok_i_pozycja(r) in adresy]
        with ThreadPoolExecutor(max_workers=WATKI) as pula:
            zlecenia = [pula.submit(jeden_akt, galaz, katalog, skrot, rekord) for rekord in wybrane]
            for zlecenie in as_completed(zlecenia):
                try:
                    licznik[zlecenie.result()[0]] += 1
                except Exception:
                    licznik["blad"] += 1
        print(f"{skrot} z roznicy: zadania={len(wybrane)} stan={licznik}", flush=True)


def bieg(wybrane: set[str] | None) -> None:
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    dziennik = DZIENNIK.open("a", encoding="utf-8")

    def zapisz(tekst: str) -> None:
        stempel = time.strftime("%Y-%m-%dT%H:%M:%S")
        print(f"{stempel} {tekst}", flush=True)
        dziennik.write(f"{stempel} {tekst}\n")
        dziennik.flush()

    for publikator in czytaj_rejestr():
        skrot = publikator["skrot"]
        if wybrane and skrot not in wybrane:
            continue
        galaz, katalog = GALEZIE[publikator["grupa"]], publikator["katalog"]
        try:
            wszystkie = rekordy(publikator["pageId"])
        except Exception as blad:
            zapisz(f"{skrot} BLAD rejestru: {blad}")
            continue
        zapisz(f"{skrot} rejestr {publikator['pageId']}: rekordow={len(wszystkie)}")

        po_latach: dict[int, list[dict]] = {}
        for rekord in wszystkie:
            adres = rok_i_pozycja(rekord)
            if adres:
                po_latach.setdefault(adres[0], []).append(rekord)

        for rok in sorted(po_latach):
            pozycje = po_latach[rok]
            zapisz_wykaz(katalog, rok, pozycje)
            licznik = {
                "nowy": 0,
                "byl": 0,
                "pusty": 0,
                "bez_adresu": 0,
                "bez_strony": 0,
                "bez_zalacznika": 0,
                "blad": 0,
            }
            with ThreadPoolExecutor(max_workers=WATKI) as pula:
                zlecenia = [
                    pula.submit(jeden_akt, galaz, katalog, skrot, rekord) for rekord in pozycje
                ]
                for zlecenie in as_completed(zlecenia):
                    try:
                        licznik[zlecenie.result()[0]] += 1
                    except Exception:
                        licznik["blad"] += 1
            zapisz(
                f"{skrot} {rok} deklarowane={len(pozycje)} nowe={licznik['nowy']} "
                f"byly={licznik['byl']} puste={licznik['pusty']} "
                f"bez_zalacznika={licznik['bez_zalacznika']} bledy={licznik['blad']}"
            )
    dziennik.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publikatory", help="skróty po przecinku, np. ms,mf")
    parser.add_argument("--roznica", action="store_true", help="tylko porownanie z dyskiem")
    parser.add_argument("--data", default=time.strftime("%Y%m%d"), help="stempel pliku roznicy")
    parser.add_argument("--z-roznicy", help="pobranie pozycji wskazanych plikiem roznicy")
    args = parser.parse_args()
    wybrane = {s.strip().lower() for s in args.publikatory.split(",")} if args.publikatory else None
    if args.z_roznicy:
        bieg_z_roznicy(Path(args.z_roznicy))
    elif args.roznica:
        roznica(wybrane, args.data)
    else:
        bieg(wybrane)
    return 0


if __name__ == "__main__":
    sys.exit(main())
