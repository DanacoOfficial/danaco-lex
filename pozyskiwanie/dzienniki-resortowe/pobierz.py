#!/usr/bin/env python3
"""Pobranie aktów z dzienników urzędowych ministrów i urzędów centralnych.

Publikatory stoją na tej samej platformie co dzienniki wojewódzkie (Legislator),
więc droga jest ta sama: wykaz roczny `api/eli/acts/<kod>/<rok>` daje metrykę,
a `api/eli/acts/<kod>/<rok>/<poz>/text.html` oddaje pełną treść aktu. PDF-u nie
pobieramy w ogóle — warstwa tekstowa jest dostępna wprost.

Zapis: zrodla/00-tekst-jednolity/<galaz>/<katalog>/<rok>/<galaz>-<skrot>_<rok>_<poz>.txt
Skład trzyma wyłącznie treść aktów, więc metryka rocznika idzie poza niego,
do zrodla/01-akty-prawne/dzienniki-resortowe-wykazy/<katalog>/<rok>.tsv.
Bieg jest wznawialny: pliki już zapisane są pomijane.
"""

from __future__ import annotations

import argparse
import html
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
REJESTR = Path(__file__).resolve().parent / "publikatory.tsv"
SKLAD = KORZEN / "zrodla" / "00-tekst-jednolity"
WYKAZY = KORZEN / "zrodla" / "01-akty-prawne" / "dzienniki-resortowe-wykazy"
DZIENNIK = KORZEN / "dzienniki" / "dzienniki-resortowe-pobranie.log"

GALEZIE = {"min": "DzUrzMin", "centr": "DzUrzCentr"}

# Serwery resortowe podają certyfikaty bez pełnego łańcucha w naszym magazynie;
# materiał jest jawny i weryfikowany treścią, więc łańcucha nie wymuszamy.
KONTEKST = ssl.create_default_context()
KONTEKST.check_hostname = False
KONTEKST.verify_mode = ssl.CERT_NONE

NAGLOWKI = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64)", "Accept": "*/*"}
PROG_ZNAKOW = 200
PROBY = 3
LIMIT_CZASU = 60
WATKI = 8


def pobierz(adres: str, limit_czasu: int = LIMIT_CZASU) -> bytes:
    """Treść spod adresu, z ponowieniami przy błędzie przejściowym."""
    ostatni: Exception | None = None
    for proba in range(PROBY):
        try:
            zadanie = urllib.request.Request(adres, headers=NAGLOWKI)
            with urllib.request.urlopen(zadanie, timeout=limit_czasu, context=KONTEKST) as odp:
                return odp.read()
        except (urllib.error.URLError, OSError) as blad:
            ostatni = blad
            time.sleep(2 * (proba + 1))
    raise RuntimeError(f"nieudane pobranie {adres}: {ostatni}")


def na_tekst(surowy: bytes) -> str:
    """Warstwa tekstowa z HTML-a oddawanego przez punkt `text.html`."""
    tresc = surowy.decode("utf-8", errors="replace")
    tresc = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", tresc)
    tresc = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</tr>", "\n", tresc)
    tresc = re.sub(r"<[^>]*>", " ", tresc)
    tresc = html.unescape(tresc)
    tresc = re.sub(r"[ \t ]+", " ", tresc)
    tresc = re.sub(r"\n\s*\n\s*\n+", "\n\n", tresc)
    return "\n".join(w.strip() for w in tresc.splitlines()).strip()


def wykaz_rocznika(host: str, kod: str, rok: int) -> list[dict]:
    """Pozycje rocznika z wykazu ELI; wykaz bywa stronicowany."""
    import json

    zebrane: list[dict] = []
    przesuniecie = 0
    while True:
        adres = f"https://{host}/api/eli/acts/{kod}/{rok}?offset={przesuniecie}&limit=500"
        dane = json.loads(pobierz(adres).decode("utf-8", errors="replace"))
        # Część instancji oddaje klucze PascalCase (Items/TotalCount) — ta sama
        # rozbieżność, co w dziennikach wojewódzkich.
        if isinstance(dane, dict):
            czesc = next(
                (w for k, w in dane.items() if k.lower() == "items" and isinstance(w, list)),
                None,
            )
            if czesc is None:
                break
            razem_tekst = klucz(dane, "totalCount")
            razem = int(razem_tekst) if razem_tekst.isdigit() else None
        else:
            czesc, razem = dane, None
        if not czesc:
            break
        zebrane.extend(czesc)
        if razem is None or len(zebrane) >= razem:
            break
        przesuniecie = len(zebrane)
    return zebrane


def klucz(wpis: dict, pole: str, zapas: str = "") -> str:
    """Wartość pola niezależnie od wielkości liter w kluczu (instancje różnią się)."""
    for nazwa, wartosc in wpis.items():
        if nazwa.lower() == pole.lower():
            return "" if wartosc is None else str(wartosc)
    return zapas


def sciezka_aktu(galaz: str, katalog: str, skrot: str, rok: int, poz: str) -> Path:
    """Miejsce aktu w składzie — konwencja gałęzi DzUrzWoj: katalog publikatora
    małymi literami z myślnikami, nazwa pliku ze skrótem urzędowym."""
    return SKLAD / galaz / katalog / str(rok) / f"{galaz}-{skrot}_{rok}_{int(poz):05d}.txt"


def do_pobrania(wpis: dict) -> bool:
    """Czy pozycja ma treść pod adresem `text.html`.

    Roczniki sprzed 2012 ogłaszano zeszytami (`Volume` większe od zera); wydawca
    nie wystawia dla nich warstwy tekstowej — `text.html` oddaje 404. Takie
    pozycje pomijamy, zamiast trzykrotnie dobijać się o nie do serwera.
    """
    poz = klucz(wpis, "pos")
    if not poz.isdigit() or int(poz) <= 0:
        return False
    zeszyt = klucz(wpis, "volume")
    return not (zeszyt.isdigit() and int(zeszyt) > 0)


def jeden_akt(
    host: str, galaz: str, kod: str, katalog: str, skrot: str, rok: int, poz: str
) -> tuple[str, int]:
    cel = sciezka_aktu(galaz, katalog, skrot, rok, poz)
    if cel.exists() and cel.stat().st_size > PROG_ZNAKOW:
        return "byl", cel.stat().st_size
    tekst = na_tekst(pobierz(f"https://{host}/api/eli/acts/{kod}/{rok}/{poz}/text.html"))
    if len(tekst) < PROG_ZNAKOW:
        return "pusty", len(tekst)
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst + "\n", encoding="utf-8")
    return "nowy", len(tekst)


def zapisz_wykaz(katalog: str, rok: int, pozycje: list[dict]) -> None:
    """Metryka rocznika — poza składem, bo skład trzyma wyłącznie treść aktów."""
    cel = WYKAZY / katalog / f"{rok}.tsv"
    cel.parent.mkdir(parents=True, exist_ok=True)
    wiersze = ["eli\trok\tpoz\ttyp\tstatus\tadres_publikacyjny\togloszenie\ttytul"]
    for wpis in pozycje:
        pola = [
            klucz(wpis, "eli") or klucz(wpis, "address"),
            str(rok),
            klucz(wpis, "pos"),
            klucz(wpis, "type"),
            klucz(wpis, "status"),
            klucz(wpis, "displayAddress"),
            klucz(wpis, "announcementDate") or klucz(wpis, "promulgation"),
            klucz(wpis, "title"),
        ]
        wiersze.append("\t".join(p.replace("\t", " ").replace("\n", " ") for p in pola))
    tymczasowy = cel.with_suffix(".tsv.tmp")
    tymczasowy.write_text("\n".join(wiersze) + "\n", encoding="utf-8")
    os.replace(tymczasowy, cel)


def czytaj_rejestr() -> list[dict]:
    publikatory = []
    for wiersz in REJESTR.read_text(encoding="utf-8").splitlines():
        if not wiersz.strip() or wiersz.startswith("#"):
            continue
        grupa, kod, host, skrot, katalog, nazwa = wiersz.split("\t")
        publikatory.append(
            {
                "grupa": grupa,
                "kod": kod,
                "host": host,
                "skrot": skrot,
                "katalog": katalog,
                "nazwa": nazwa,
            }
        )
    return publikatory


def lata_publikatora(host: str, kod: str) -> list[int]:
    import json

    dane = json.loads(pobierz(f"https://{host}/api/eli/acts").decode("utf-8", errors="replace"))
    for wpis in dane:
        if klucz(wpis, "code") == kod:
            pole = klucz(wpis, "years")
            return [int(r) for r in re.findall(r"\d{4}", pole)]
    return []


def sciezka_roznicy(data: str) -> Path:
    """Plik z listą braków — poza składem, obok metryk roczników."""
    return WYKAZY / f"_roznica-{data}.tsv"


NAGLOWEK_ROZNICY = "tor\tskrot\tkatalog\trok\tpoz"


def braki_publikatora(
    host: str,
    kod: str,
    galaz: str,
    katalog: str,
    skrot: str,
    od_roku: int,
    do_roku: int,
) -> tuple[list[tuple[str, str, str, int, str]], int]:
    """Pozycje wykazu wydawcy, dla których na dysku nie ma treści.

    Zwraca listę wierszy różnicy oraz liczbę pozycji deklarowanych przez wydawcę.
    """
    braki: list[tuple[str, str, str, int, str]] = []
    deklarowane = 0
    for rok in [r for r in lata_publikatora(host, kod) if od_roku <= r <= do_roku]:
        pozycje = wykaz_rocznika(host, kod, rok)
        zapisz_wykaz(katalog, rok, pozycje)
        for wpis in pozycje:
            if not do_pobrania(wpis):
                continue
            deklarowane += 1
            poz = klucz(wpis, "pos")
            cel = sciezka_aktu(galaz, katalog, skrot, rok, poz)
            if not (cel.exists() and cel.stat().st_size > PROG_ZNAKOW):
                braki.append(("eli", skrot, katalog, rok, poz))
    return braki, deklarowane


def zapisz_roznice(wiersze: list[tuple[str, str, str, int, str]], cel: Path) -> None:
    """Dopisanie różnicy do wspólnego pliku — oba tory piszą do tego samego."""
    cel.parent.mkdir(parents=True, exist_ok=True)
    istniejace: list[str] = []
    if cel.exists():
        istniejace = [w for w in cel.read_text(encoding="utf-8").splitlines() if w.strip()]
        istniejace = [w for w in istniejace if w != NAGLOWEK_ROZNICY]
    nowe = [f"{t}\t{s}\t{k}\t{r}\t{int(p):05d}" for t, s, k, r, p in wiersze]
    razem = sorted(dict.fromkeys(istniejace + nowe))
    tymczasowy = cel.with_suffix(".tsv.tmp")
    tymczasowy.write_text("\n".join([NAGLOWEK_ROZNICY] + razem) + "\n", encoding="utf-8")
    os.replace(tymczasowy, cel)


def roznica(wybrane: set[str] | None, od_roku: int, do_roku: int, data: str) -> None:
    """Porównanie wykazu wydawcy z zawartością dysku dla toru ELI."""
    cel = sciezka_roznicy(data)
    for publikator in czytaj_rejestr():
        skrot = publikator["skrot"]
        if wybrane and skrot not in wybrane:
            continue
        if publikator["kod"].startswith("GOVPL_"):
            continue
        try:
            wiersze, deklarowane = braki_publikatora(
                publikator["host"],
                publikator["kod"],
                GALEZIE[publikator["grupa"]],
                publikator["katalog"],
                skrot,
                od_roku,
                do_roku,
            )
        except Exception as blad:
            print(f"{skrot} BLAD roznicy: {blad}", flush=True)
            continue
        zapisz_roznice(wiersze, cel)
        print(f"{skrot} deklarowane={deklarowane} brakuje={len(wiersze)}", flush=True)
    print(f"roznica zapisana: {cel}", flush=True)


def bieg_z_roznicy(plik: Path, tor: str = "eli") -> None:
    """Pobranie dokładnie tych pozycji, które wskazuje plik różnicy."""
    po_skrocie = {p["skrot"]: p for p in czytaj_rejestr()}
    licznik = {"nowy": 0, "byl": 0, "pusty": 0, "blad": 0}
    zadania: list[tuple[dict, int, str]] = []
    for wiersz in plik.read_text(encoding="utf-8").splitlines():
        if not wiersz.strip() or wiersz.startswith("tor\t"):
            continue
        pola = wiersz.split("\t")
        if len(pola) < 5 or pola[0] != tor:
            continue
        publikator = po_skrocie.get(pola[1])
        if publikator:
            zadania.append((publikator, int(pola[3]), pola[4]))
    with ThreadPoolExecutor(max_workers=WATKI) as pula:
        zlecenia = [
            pula.submit(
                jeden_akt,
                p["host"],
                GALEZIE[p["grupa"]],
                p["kod"],
                p["katalog"],
                p["skrot"],
                rok,
                poz,
            )
            for p, rok, poz in zadania
        ]
        for zlecenie in as_completed(zlecenia):
            try:
                licznik[zlecenie.result()[0]] += 1
            except Exception:
                licznik["blad"] += 1
    print(
        f"z roznicy: zadania={len(zadania)} nowe={licznik['nowy']} byly={licznik['byl']} "
        f"puste={licznik['pusty']} bledy={licznik['blad']}",
        flush=True,
    )


def bieg(wybrane: set[str] | None, od_roku: int, do_roku: int) -> None:
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    dziennik = DZIENNIK.open("a", encoding="utf-8")

    def zapisz(tekst: str) -> None:
        stempel = time.strftime("%Y-%m-%dT%H:%M:%S")
        print(f"{stempel} {tekst}", flush=True)
        dziennik.write(f"{stempel} {tekst}\n")
        dziennik.flush()

    for publikator in czytaj_rejestr():
        kod, host, skrot = publikator["kod"], publikator["host"], publikator["skrot"]
        katalog = publikator["katalog"]
        if wybrane and skrot not in wybrane:
            continue
        galaz = GALEZIE[publikator["grupa"]]
        try:
            lata = [r for r in lata_publikatora(host, kod) if od_roku <= r <= do_roku]
        except Exception as blad:  # publikator niedostępny — idziemy dalej
            zapisz(f"{skrot} BLAD wykazu lat: {blad}")
            continue
        zapisz(f"{skrot} ({kod}) lata {lata[0] if lata else '-'}..{lata[-1] if lata else '-'}")
        for rok in lata:
            try:
                pozycje = wykaz_rocznika(host, kod, rok)
            except Exception as blad:
                zapisz(f"{skrot} {rok} BLAD wykazu: {blad}")
                continue
            zapisz_wykaz(katalog, rok, pozycje)
            licznik = {"nowy": 0, "byl": 0, "pusty": 0, "blad": 0}
            with ThreadPoolExecutor(max_workers=WATKI) as pula:
                zlecenia = {
                    pula.submit(
                        jeden_akt,
                        host,
                        galaz,
                        kod,
                        katalog,
                        skrot,
                        rok,
                        klucz(wpis, "pos"),
                    ): klucz(wpis, "pos")
                    for wpis in pozycje
                    if do_pobrania(wpis)
                }
                for zlecenie in as_completed(zlecenia):
                    try:
                        stan, _ = zlecenie.result()
                        licznik[stan] += 1
                    except Exception:
                        licznik["blad"] += 1
            pominiete = sum(1 for w in pozycje if not do_pobrania(w))
            if pominiete:
                zapisz(
                    f"{skrot} {rok} bez warstwy tekstowej u wydawcy: {pominiete} "
                    f"(zeszyty albo wykaz bez oznaczenia pozycji)"
                )
            zapisz(
                f"{skrot} {rok} deklarowane={len(pozycje)} nowe={licznik['nowy']} "
                f"byly={licznik['byl']} puste={licznik['pusty']} bledy={licznik['blad']}"
            )
    dziennik.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publikatory", help="skróty po przecinku, np. MZ,KGP")
    parser.add_argument("--od-roku", type=int, default=1990)
    parser.add_argument("--do-roku", type=int, default=2026)
    parser.add_argument(
        "--roznica",
        action="store_true",
        help="tylko porownanie wykazu wydawcy z dyskiem, bez pobierania",
    )
    parser.add_argument("--data", default=time.strftime("%Y%m%d"), help="stempel pliku roznicy")
    parser.add_argument("--z-roznicy", help="pobranie pozycji wskazanych plikiem roznicy")
    args = parser.parse_args()
    wybrane = {s.strip().lower() for s in args.publikatory.split(",")} if args.publikatory else None
    if args.z_roznicy:
        bieg_z_roznicy(Path(args.z_roznicy))
    elif args.roznica:
        roznica(wybrane, args.od_roku, args.do_roku, args.data)
    else:
        bieg(wybrane, args.od_roku, args.do_roku)
    return 0


if __name__ == "__main__":
    sys.exit(main())
