#!/usr/bin/env python3
"""Pobranie aktów z dzienników urzędowych urzędów centralnych spoza Legislatora.

Te publikatory nie wystawiają ani API platformy Legislator (`/api/eli/acts`),
ani rejestru portalu gov.pl. Wykaz pozycji trzeba wyjąć z HTML-a podstrony
rocznika. Serwisy rozkładają się na cztery rodziny układu strony:

  sip      — CMS urzędowy z tabelą `table-listing`; wiersz niesie numer pozycji
             i odnośnik do strony aktu, a strona aktu ma bliźniaczy adres z
             rozszerzeniem `.pdf` (ABW, GUM, UTK),
  sip-lista— ten sam CMS, ale wykaz jako `table-items`, z odnośnikiem do PDF
             wprost w wierszu (AW),
  gus      — tabela `nice-table`; kolumna `position` i odnośnik `a.pdf` (GUS),
  wug      — wykaz bez identyfikatorów; PDF leży pod stałym wzorem nazwy
             `files/DU_WUG-<rok>-<poz>.pdf` (WUG).

PDF jest plikiem roboczym: tekst wyciąga `pdftotext -layout`, PDF ginie wraz z
katalogiem tymczasowym. W składzie zostaje wyłącznie `.txt` nazwany adresem
publikacyjnym wydawcy.

Użycie:
    pobierz_urzedy_centralne.py --licz               # sam wykaz pozycji
    pobierz_urzedy_centralne.py --publikatory wug,gus
"""

from __future__ import annotations

import argparse
import html as modul_html
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pobierz import PROG_ZNAKOW, WYKAZY, pobierz, sciezka_aktu  # noqa: E402
from pobierz_govpl import tekst_z_pdf  # noqa: E402

GALAZ = "DzUrzCentr"
DZIENNIK = Path(__file__).resolve().parents[2] / "dzienniki" / "urzedy-centralne-pobranie.log"
WATKI = 8
KLIENT = "Mozilla/5.0 (X11; Linux x86_64)"
# Adres tunelu SOCKS, gdy ruch ma iść przez VPS zamiast serwera głównego.
SOCKS = os.environ.get("DANACO_SOCKS", "")

PUBLIKATORY = {
    "abw": {
        "rodzaj": "sip",
        "katalog": "agencji-bezpieczenstwa-wewnetrznego",
        "nazwa": "Dziennik Urzędowy Agencji Bezpieczeństwa Wewnętrznego",
        "korzen": "https://www.abw.gov.pl",
        "wykaz": "https://www.abw.gov.pl/ABW/dziennik",
        "rocznik": "https://www.abw.gov.pl/ABW/dziennik/{rok}",
        "wzor_rocznika": r"/ABW/dziennik/(\d{4})\b",
    },
    "aw": {
        "rodzaj": "sip-lista",
        "katalog": "agencji-wywiadu",
        "nazwa": "Dziennik Urzędowy Agencji Wywiadu",
        "korzen": "https://bip.aw.gov.pl",
        "wykaz": "https://bip.aw.gov.pl/bip/dziennik-urzedowy/dzienniki-urzedowe",
        "rocznik": "https://bip.aw.gov.pl/bip/dziennik-urzedowy/dzienniki-urzedowe/{rok}",
        "wzor_rocznika": r"/bip/dziennik-urzedowy/dzienniki-urzedowe/(\d{4})\b",
    },
    # Publikator dziala, ale odcina adres po serii pobran — pelny rocznik
    # schodzi dopiero powtarzanymi obrotami: baza/robocze/petla-resortowe-gum.sh.
    "gum": {
        "rodzaj": "sip",
        "watki": 2,  # serwis odcina adres po serii równoległych zapytań
        "katalog": "glownego-urzedu-miar",
        "nazwa": "Dziennik Urzędowy Głównego Urzędu Miar",
        "korzen": "https://www.gum.gov.pl",
        "wykaz": "https://www.gum.gov.pl/du/dzienniki-urzedowe/dzienniki-urzedowe-glownego-ur",
        "rocznik": "https://www.gum.gov.pl/du/dzienniki-urzedowe/dzienniki-urzedowe-glownego-ur/{rok}",
        "wzor_rocznika": r"/du/dzienniki-urzedowe/dzienniki-urzedowe-glownego-ur/(\d{4})\b",
    },
    "utk": {
        "rodzaj": "sip",
        "katalog": "urzedu-transportu-kolejowego",
        "nazwa": "Dziennik Urzędowy Urzędu Transportu Kolejowego",
        "korzen": "https://dziennikurzedowy.utk.gov.pl",
        "wykaz": "https://dziennikurzedowy.utk.gov.pl/du/dzienniki",
        "rocznik": "https://dziennikurzedowy.utk.gov.pl/du/dzienniki/{rok}",
        "wzor_rocznika": r"/du/dzienniki/(\d{4})\b",
    },
    # 17.09.2026: host stat.gov.pl przyjmuje polaczenie na porcie 443, ale nie
    # odpowiada na zadanie — z danaco-server publikator jest nieosiagalny
    # (blokada po stronie wydawcy, nie zmiana adresu; adres nadal wlasciwy).
    # Internet Archive nie ma tych stron, wiec droga zastepczej nie ma.
    "gus": {
        "niedostepny": "blokada wydawcy, sprawdzone 17.09.2026",
        "rodzaj": "gus",
        "katalog": "glownego-urzedu-statystycznego",
        "nazwa": "Dziennik Urzędowy Głównego Urzędu Statystycznego",
        "korzen": "https://dziennikigus.stat.gov.pl",
        "wykaz": "https://dziennikigus.stat.gov.pl/dzienniki-urzedowe-gus/",
        "rocznik": "https://dziennikigus.stat.gov.pl/dzienniki-urzedowe-gus/{rok},arch.html",
        "wzor_rocznika": r"/dzienniki-urzedowe-gus/(\d{4}),arch\.html",
    },
    "wug": {
        "rodzaj": "wug",
        "katalog": "wyzszego-urzedu-gorniczego",
        "nazwa": "Dziennik Urzędowy Wyższego Urzędu Górniczego",
        "korzen": "https://edzienniki.wug.gov.pl",
        "wykaz": "https://edzienniki.wug.gov.pl/",
        "rocznik": "https://edzienniki.wug.gov.pl/?{rok}",
        "wzor_rocznika": r"\?(\d{4})\"",
    },
}


def przez_gniazdo(adres: str) -> bytes:
    """Pobranie przez tunel SOCKS na VPS-ie — dla serwisów, które odcinają
    adres serwera głównego po serii zapytań (GUM). Tunel podnosi się poleceniem
    `ssh -i ~/.ssh/id_ed25519_vps -N -D <port> danaco-data`."""
    wynik = subprocess.run(
        [
            "curl",
            "-sk",
            "-L",
            "--socks5-hostname",
            SOCKS,
            "--max-time",
            "90",
            "-A",
            KLIENT,
            adres,
        ],
        capture_output=True,
        timeout=120,
    )
    if wynik.returncode or not wynik.stdout:
        raise RuntimeError(f"nieudane pobranie przez tunel {adres}: kod {wynik.returncode}")
    return wynik.stdout


def sciagnij(adres: str) -> bytes:
    return przez_gniazdo(adres) if SOCKS else pobierz(adres)


def strona(adres: str) -> str:
    return sciagnij(adres).decode("utf-8", errors="replace")


def bez_znacznikow(surowy: str) -> str:
    tekst = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", surowy)
    tekst = re.sub(r"<[^>]+>", " ", tekst)
    return re.sub(r"\s+", " ", modul_html.unescape(tekst)).strip()


def roczniki(publikator: dict) -> list[int]:
    """Lata wystawione w nawigacji publikatora."""
    lata = {int(r) for r in re.findall(publikator["wzor_rocznika"], strona(publikator["wykaz"]))}
    return sorted(lata)


def pozycje_sip(publikator: dict, rok: int) -> list[dict]:
    """Wiersze tabeli `table-listing`; UTK stronicuje wykaz parametrem `page`.

    Ogłoszony tekst leży w załączniku `/download/...`. Adres strony aktu z
    końcówką `.pdf` też oddaje PDF, ale jest to wydruk strony serwisu — nagłówek
    serwisu, adres i data wydruku zamiast treści aktu — więc go nie tykamy.
    UTK podaje załącznik wprost w wierszu wykazu; ABW i GUM dopiero na stronie
    aktu, stąd pole `strona_aktu` rozwiązywane przy pobraniu.
    """
    zebrane: dict[int, dict] = {}
    for numer_strony in range(0, 40):
        adres = publikator["rocznik"].format(rok=rok)
        if numer_strony:
            adres = f"{adres}?page={numer_strony}"
        tresc = strona(adres)
        przed = len(zebrane)
        for wiersz in re.findall(r"(?is)<tr>(.*?)</tr>", tresc):
            numer = re.search(r'(?is)<td[^>]*class="center"[^>]*>\s*(\d+)\s*</td>', wiersz)
            odnosnik = re.search(r'(?is)<a\s+href="([^"]+\.html)"', wiersz)
            if not numer or not odnosnik:
                continue
            zalacznik = re.search(r'(?is)href="(/download/[^"]+\.pdf)"', wiersz)
            poz = int(numer.group(1))
            zebrane.setdefault(
                poz,
                {
                    "poz": poz,
                    "tytul": bez_znacznikow(wiersz.split("</td>")[1]),
                    "pdf": publikator["korzen"] + zalacznik.group(1) if zalacznik else "",
                    "strona_aktu": publikator["korzen"] + odnosnik.group(1),
                },
            )
        if len(zebrane) == przed or "page=" not in tresc:
            break
    return sorted(zebrane.values(), key=lambda w: w["poz"])


def zalacznik_aktu(strona_aktu: str) -> str:
    """Pierwszy plik ogłoszenia podwieszony pod stroną aktu."""
    trafienie = re.search(r'(?is)href="(/download/[^"]+\.pdf)"', strona(strona_aktu))
    if not trafienie:
        raise RuntimeError(f"brak załącznika na stronie {strona_aktu}")
    korzen = "/".join(strona_aktu.split("/")[:3])
    return korzen + trafienie.group(1)


def pozycje_sip_lista(publikator: dict, rok: int) -> list[dict]:
    """Wykaz `table-items` — numer pozycji i PDF w tym samym bloku `<ul>`."""
    tresc = strona(publikator["rocznik"].format(rok=rok))
    blok = tresc[tresc.find('<div class="table-items">') :]
    zebrane = []
    for wpis in re.findall(r"(?is)<ul>\s*<li>(\d+)</li>(.*?)</ul>", blok):
        plik = re.search(r'(?is)<a\s+href="([^"]+\.pdf)"', wpis[1])
        if not plik:
            continue
        zebrane.append(
            {
                "poz": int(wpis[0]),
                "tytul": bez_znacznikow(wpis[1].split("</li>")[0]),
                "pdf": publikator["korzen"] + plik.group(1),
            }
        )
    return sorted(zebrane, key=lambda w: w["poz"])


def pozycje_gus(publikator: dict, rok: int) -> list[dict]:
    """Tabela `nice-table`: kolumna `position` i odnośnik klasy `pdf`.

    Rocznik idzie po dwadzieścia wierszy na stronę, a kolejne strony mają adres
    `<rok>,<strona>,arch.html`. Roczniki sprzed 2012 nie mają kolumny pozycji —
    ogłaszano je zeszytami, gdzie jeden PDF niesie kilka pozycji naraz, więc
    wiersz bez numeru pozycji pomijamy zamiast zgadywać adres publikacyjny.
    """
    zebrane: dict[int, dict] = {}
    for numer_strony in range(1, 60):
        adres = publikator["rocznik"].format(rok=rok)
        if numer_strony > 1:
            adres = adres.replace(",arch.html", f",{numer_strony},arch.html")
        tresc = strona(adres)
        przed = len(zebrane)
        for wiersz in re.findall(r"(?is)<tr class=\"dziennik\">(.*?)</tr>", tresc):
            numer = re.search(r'(?is)class="position"[^>]*>\s*(\d+)\s*<', wiersz)
            plik = re.search(r'(?is)<a\s+class="pdf"\s+href="([^"]+)"', wiersz)
            tytul = re.search(r'(?is)<div class="lato-bold">(.*?)</div>', wiersz)
            if not numer or not plik:
                continue
            zebrane.setdefault(
                int(numer.group(1)),
                {
                    "poz": int(numer.group(1)),
                    "tytul": bez_znacznikow(tytul.group(1)) if tytul else "",
                    "pdf": publikator["korzen"] + plik.group(1),
                },
            )
        if len(zebrane) == przed:
            break
    return sorted(zebrane.values(), key=lambda w: w["poz"])


def pozycje_wug(publikator: dict, rok: int) -> list[dict]:
    """Wykaz WUG nie ma stron aktów — PDF wisi pod stałym wzorem nazwy.

    Do rocznika 2019 wydawca nazywał pliki `DzU-<rok>-<poz>`, od 2020
    `DU_WUG-<rok>-<poz>`; numer pozycji w obu postaciach stoi na końcu nazwy.
    """
    tresc = strona(publikator["rocznik"].format(rok=rok))
    zebrane = {}
    for plik in re.findall(r'href="(files/(?:DU_WUG|DzU)-(\d{4})-(\d+)\.pdf)"', tresc):
        if int(plik[1]) != rok:
            continue
        zebrane[int(plik[2])] = {
            "poz": int(plik[2]),
            "tytul": "",
            "pdf": f"{publikator['korzen']}/{plik[0]}",
        }
    return sorted(zebrane.values(), key=lambda w: w["poz"])


WYDOBYCIE = {
    "sip": pozycje_sip,
    "sip-lista": pozycje_sip_lista,
    "gus": pozycje_gus,
    "wug": pozycje_wug,
}


def pozycje(publikator: dict, rok: int) -> list[dict]:
    return WYDOBYCIE[publikator["rodzaj"]](publikator, rok)


def jeden_akt(skrot: str, katalog: str, rok: int, wpis: dict) -> str:
    cel = sciezka_aktu(GALAZ, katalog, skrot, rok, str(wpis["poz"]))
    if cel.exists() and cel.stat().st_size > PROG_ZNAKOW:
        return "byl"
    adres = wpis["pdf"] or zalacznik_aktu(wpis["strona_aktu"])
    tekst = tekst_z_pdf(sciagnij(adres))
    if len(tekst) < PROG_ZNAKOW:
        return "pusty"
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst + "\n", encoding="utf-8")
    return "nowy"


def zapisz_wykaz(katalog: str, skrot: str, rok: int, wpisy: list[dict]) -> None:
    cel = WYKAZY / katalog / f"{rok}.tsv"
    cel.parent.mkdir(parents=True, exist_ok=True)
    wiersze = ["eli\trok\tpoz\ttyp\tstatus\tadres_publikacyjny\togloszenie\ttytul"]
    for wpis in wpisy:
        adres = f"Dz. Urz. {skrot.upper()} z {rok} r. poz. {wpis['poz']}"
        tytul = wpis["tytul"].replace("\t", " ").replace("\n", " ")
        wiersze.append(f"\t{rok}\t{wpis['poz']}\t\t\t{adres}\t\t{tytul}")
    cel.write_text("\n".join(wiersze) + "\n", encoding="utf-8")


def bieg(wybrane: set[str], tylko_licz: bool) -> None:
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    dziennik = DZIENNIK.open("a", encoding="utf-8")

    def zapisz(tekst: str) -> None:
        stempel = time.strftime("%Y-%m-%dT%H:%M:%S")
        print(f"{stempel} {tekst}", flush=True)
        dziennik.write(f"{stempel} {tekst}\n")
        dziennik.flush()

    for skrot, publikator in PUBLIKATORY.items():
        if wybrane and skrot not in wybrane:
            continue
        katalog = publikator["katalog"]
        powod = publikator.get("niedostepny")
        if powod:
            # Publikator odnotowany jako nieosiagalny — piszemy o tym wprost,
            # zeby bieg nie milczal i nie wygladal na udany.
            zapisz(f"{skrot} POMINIETY: publikator niedostepny ({powod})")
            continue
        try:
            lata = roczniki(publikator)
        except Exception as blad:
            zapisz(f"{skrot} BLAD wykazu roczników: {blad}")
            continue
        zapisz(f"{skrot} roczniki {lata[0]}-{lata[-1]} ({len(lata)})" if lata else f"{skrot} brak")

        razem = 0
        for rok in lata:
            try:
                wpisy = pozycje(publikator, rok)
            except Exception as blad:
                zapisz(f"{skrot} {rok} BLAD wykazu: {blad}")
                continue
            razem += len(wpisy)
            if tylko_licz:
                zapisz(f"{skrot} {rok} deklarowane={len(wpisy)}")
                continue
            zapisz_wykaz(katalog, skrot, rok, wpisy)
            licznik = {"nowy": 0, "byl": 0, "pusty": 0, "blad": 0}
            with ThreadPoolExecutor(max_workers=publikator.get("watki", WATKI)) as pula:
                zlecenia = [pula.submit(jeden_akt, skrot, katalog, rok, w) for w in wpisy]
                for zlecenie in as_completed(zlecenia):
                    try:
                        licznik[zlecenie.result()] += 1
                    except Exception:
                        licznik["blad"] += 1
            zapisz(
                f"{skrot} {rok} deklarowane={len(wpisy)} nowe={licznik['nowy']} "
                f"byly={licznik['byl']} puste={licznik['pusty']} bledy={licznik['blad']}"
            )
        zapisz(f"{skrot} RAZEM deklarowane={razem}")
    dziennik.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publikatory", help="skróty po przecinku, np. wug,gus")
    parser.add_argument("--licz", action="store_true", help="policz pozycje, nie pobieraj")
    args = parser.parse_args()
    wybrane = (
        {s.strip().lower() for s in args.publikatory.split(",")} if args.publikatory else set()
    )
    bieg(wybrane, args.licz)
    return 0


if __name__ == "__main__":
    sys.exit(main())
