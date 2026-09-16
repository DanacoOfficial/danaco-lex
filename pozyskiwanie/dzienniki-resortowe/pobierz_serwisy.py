#!/usr/bin/env python3
"""Pobranie aktów z dzienników resortowych prowadzonych na własnych serwisach.

Te publikatory nie stoją ani na Legislatorze, ani w rejestrze gov.pl — każdy ma
swój silnik strony, więc wykaz zbiera osobny zbieracz, dobierany po kolumnie
`silnik` w publikatory_serwisy.tsv:

  wordpress — typ wpisu `dziennik` w REST API (`/wp-json/wp/v2/dziennik`); rok,
              pozycja i adres PDF leżą w polu `post_meta`,
  nauka     — WordPress z niedziałającym REST API dla tego typu wpisu; wykaz
              czytany z tabeli rocznika na stronie, wraz z archiwami,
  mos       — statyczny TYPO3: rocznik dzieli się na kwartały, strona aktu
              wskazuje PDF w `fileadmin`.

Treść aktu jest wszędzie PDF-em z warstwą tekstową, więc wyciąg robi `pdftotext`,
bez OCR. PDF jest plikiem roboczym — po wyciągnięciu tekstu znika; w składzie
zostaje wyłącznie `.txt` nazwany adresem publikacyjnym wydawcy.

Użycie:
    pobierz_serwisy.py                     # wszystkie publikatory z rejestru
    pobierz_serwisy.py --publikatory me,mkis
    pobierz_serwisy.py --tylko-wykazy      # samo rozpoznanie: ile pozycji deklarują
"""

from __future__ import annotations

import argparse
import gzip
import html
import json
import re
import ssl
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pobierz import GALEZIE, PROG_ZNAKOW, WYKAZY, sciezka_aktu  # noqa: E402

REJESTR = Path(__file__).resolve().parent / "publikatory_serwisy.tsv"
DZIENNIK = Path(__file__).resolve().parents[2] / "dzienniki" / "dzienniki-resortowe-serwisy.log"

# Serwery resortowe podają certyfikaty bez pełnego łańcucha; materiał jest jawny
# i weryfikowany treścią, więc łańcucha nie wymuszamy.
KONTEKST = ssl.create_default_context()
KONTEKST.check_hostname = False
KONTEKST.verify_mode = ssl.CERT_NONE

# Część serwisów odcina klientów, którzy nie wyglądają na przeglądarkę — stąd
# pełny zestaw nagłówków i obsługa kompresji.
NAGLOWKI = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "pl-PL,pl;q=0.9",
    "Accept-Encoding": "gzip, deflate",
}
PROBY = 8
LIMIT_CZASU = 45
LIMIT_CZASU_PDF = 180
WATKI = [8]


SOCKS = [""]
# Tunel zakładamy pod serwis, który nie odpowiada z adresu serwera głównego.
# gov.pl odpowiada stamtąd bez zarzutu, a przez tunel bywa nieosiągalny, więc
# archiwalne roczniki ciągniemy wprost niezależnie od klucza `--socks`.
BEZ_TUNELU = ("www.gov.pl",)


def przez_curl(adres: str, limit_czasu: int) -> bytes:
    """Pobranie tunelem SOCKS — urllib nie zna tego protokołu, curl zna."""
    polecenie = [
        "curl", "-sS", "-k", "-L", "--compressed",
        "--socks5-hostname", SOCKS[0],
        "-m", str(limit_czasu),
        "-A", NAGLOWKI["User-Agent"],
        "-H", f"Accept-Language: {NAGLOWKI['Accept-Language']}",
        adres,
    ]
    wynik = subprocess.run(polecenie, capture_output=True, timeout=limit_czasu + 30)
    if wynik.returncode != 0:
        raise OSError(f"curl {wynik.returncode}: {wynik.stderr.decode(errors='replace')[:200]}")
    return wynik.stdout


def siec(adres: str, limit_czasu: int = LIMIT_CZASU) -> bytes:
    """Treść spod adresu, z ponowieniami i rozpakowaniem kompresji.

    Część serwisów odpowiada tylko części adresów wyjściowych — wtedy ruch idzie
    tunelem SOCKS na inny adres (klucz `--socks`).
    """
    adres = urllib.parse.quote(adres, safe=":/?&=#%+,~@!$'()*;[]")
    ostatni: Exception | None = None
    for proba in range(PROBY):
        try:
            # Serwisy resortowe rwą połączenia nierówno: raz nie odpowiadają
            # serwerowi głównemu, raz adresowi z tunelu. Kolejne próby idą więc
            # na przemian obiema drogami.
            tunelem = bool(SOCKS[0]) and not any(h in adres for h in BEZ_TUNELU)
            if tunelem and proba % 2 == 0:
                return przez_curl(adres, limit_czasu)
            zadanie = urllib.request.Request(adres, headers=NAGLOWKI)
            with urllib.request.urlopen(zadanie, timeout=limit_czasu, context=KONTEKST) as odp:
                dane = odp.read()
                kodowanie = (odp.headers.get("Content-Encoding") or "").lower()
            if kodowanie == "gzip":
                return gzip.decompress(dane)
            if kodowanie == "deflate":
                return zlib.decompress(dane, -zlib.MAX_WBITS)
            return dane
        except (urllib.error.URLError, OSError, zlib.error) as blad:
            ostatni = blad
            # Odmowa 403 i 429 to przytkanie serwisu nadmiarem żądań — wtedy
            # czekamy dłużej, zamiast dobijać się co dwie sekundy.
            kod = getattr(blad, "code", None)
            time.sleep(15 * (proba + 1) if kod in (403, 429) else 2 * (proba + 1))
    raise RuntimeError(f"nieudane pobranie {adres}: {ostatni}")


def strona(adres: str) -> str:
    return siec(adres).decode("utf-8", errors="replace")


def bez_znacznikow(fragment: str) -> str:
    czysty = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", fragment)
    czysty = re.sub(r"<[^>]+>", " ", czysty)
    return re.sub(r"\s+", " ", html.unescape(czysty)).strip()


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


# --- zbieracze wykazów ------------------------------------------------------


def wykaz_wordpress(adres: str) -> list[dict]:
    """Typ wpisu `dziennik` z REST API WordPressa — po sto rekordów na stronę."""
    zebrane: list[dict] = []
    numer = 1
    while True:
        try:
            surowe = siec(f"{adres}/wp-json/wp/v2/dziennik?per_page=100&page={numer}")
        except RuntimeError:
            # Za ostatnią stroną WordPress oddaje 400, nie pustą listę.
            break
        dane = json.loads(surowe.decode("utf-8", errors="replace"))
        if not isinstance(dane, list) or not dane:
            break
        for rekord in dane:
            meta = rekord.get("post_meta") or {}
            rok = re.search(r"\d{4}", str(rekord.get("year") or ""))
            poz = re.search(r"\d+", str(rekord.get("position") or meta.get("dziennik_position")))
            plik = str(meta.get("dziennik_new_pdf") or "")
            if not (rok and poz and plik.startswith("http")):
                continue
            # Metryka wpisu bywa przekłamana (u wydawcy trafiają się dwa akty pod
            # tą samą pozycją), a nazwa pliku niesie prawdziwy adres publikacyjny.
            z_nazwy = re.search(r"poz\.?[-_ ]?(\d+)\.pdf$", urllib.parse.unquote(plik))
            numer_pozycji = int(z_nazwy.group(1)) if z_nazwy else int(poz.group())
            zebrane.append(
                {
                    "rok": int(rok.group()),
                    "poz": numer_pozycji,
                    "typ": str(meta.get("dziennik_doc_type") or ""),
                    "status": "",
                    "adres_publikacyjny": "",
                    "ogloszenie": str(meta.get("dziennik_date_release") or ""),
                    "tytul": bez_znacznikow(str((rekord.get("title") or {}).get("rendered", ""))),
                    "pdf": plik,
                }
            )
        numer += 1
    return zebrane


ARCHIWUM_NAUKA = "https://www.gov.pl/web/nauka/nauka-i-szkolnictwo-wyzsze4"
ROCZNIK_NAUKA = re.compile(
    r'href="(/web/nauka/dziennik-urzedowy-ministra-nauki-i-szkolnictwa-wyzszego---rok-(\d{4}))"'
)


def wykaz_nauka_archiwum() -> list[dict]:
    """Roczniki sprzed 2023 r. leżą na gov.pl, nie w serwisie dziennika.

    Każdy rocznik to jedna strona z tabelą, a treść aktu wisi pod odnośnikiem
    `attachment`. Bierzemy wyłącznie strony tytułowane nazwą tego publikatora —
    pod tym samym adresem leżą archiwa innych dzienników.
    """
    zebrane: list[dict] = []
    spis = strona(ARCHIWUM_NAUKA)
    for sciezka, rocznik in sorted(set(ROCZNIK_NAUKA.findall(spis))):
        tresc = strona("https://www.gov.pl" + sciezka)
        for wiersz in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", tresc):
            komorki = re.findall(r"(?is)<td[^>]*>(.*?)</td>", wiersz)
            plik = re.search(r'href="(https://www\.gov\.pl/attachment/[0-9a-f-]+)"', wiersz)
            if len(komorki) < 2 or not plik:
                continue
            poz = re.match(r"\d+", bez_znacznikow(komorki[0]))
            if not poz:
                continue
            tytul = bez_znacznikow(komorki[1])
            zebrane.append(
                {
                    "rok": int(rocznik),
                    "poz": int(poz.group()),
                    "typ": tytul.split(" ", 1)[0],
                    "status": "",
                    "adres_publikacyjny": "",
                    "ogloszenie": bez_znacznikow(komorki[3]) if len(komorki) > 3 else "",
                    "tytul": tytul,
                    "pdf": plik.group(1),
                }
            )
    return zebrane


def wykaz_nauka(adres: str) -> list[dict]:
    """Wykaz z tabeli rocznika — REST API tego serwisu zwraca błąd krytyczny.

    Serwis dzieli się na część bieżącą i archiwa poprzednich nazw resortu; każda
    część ma własną numerację stron, a tabela niesie komplet metryki i adres PDF.
    """
    zebrane: dict[tuple[int, int], dict] = {}
    for czesc in ("", "/archiwum"):
        numer = 1
        while True:
            koniec = "" if numer == 1 else f"page/{numer}/"
            tresc = strona(f"{adres}{czesc}/{koniec}")
            znalezione = 0
            for wiersz in re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", tresc):
                komorki = re.findall(r"(?is)<td[^>]*>(.*?)</td>", wiersz)
                plik = re.search(r'href="([^"]+\.pdf)"', wiersz)
                if len(komorki) < 4 or not plik:
                    continue
                poz = re.search(r"\d+", bez_znacznikow(komorki[0]))
                rok = re.search(r"\d{4}", bez_znacznikow(komorki[2]))
                if not (poz and rok):
                    continue
                tytul = bez_znacznikow(komorki[1])
                zebrane.setdefault(
                    (int(rok.group()), int(poz.group())),
                    {
                        "rok": int(rok.group()),
                        "poz": int(poz.group()),
                        "typ": tytul.split(" ", 1)[0],
                        "status": "",
                        "adres_publikacyjny": "",
                        "ogloszenie": bez_znacznikow(komorki[3]),
                        "tytul": tytul,
                        "pdf": html.unescape(plik.group(1)),
                    },
                )
                znalezione += 1
            strony = [int(n) for n in re.findall(rf"{czesc}/page/(\d+)/", tresc)] or [1]
            if not znalezione or numer >= max(strony):
                break
            numer += 1
    for wpis in wykaz_nauka_archiwum():
        zebrane.setdefault((wpis["rok"], wpis["poz"]), wpis)
    return sorted(zebrane.values(), key=lambda w: (w["rok"], w["poz"]))


def wykaz_mos(adres: str) -> list[dict]:
    """Statyczny TYPO3: rocznik → kwartał (albo rok) → strona aktu → PDF.

    Rocznik podaje pozycję i tytuł już na liście, ale adres PDF wisi dopiero na
    stronie aktu, więc listę zbieramy najpierw, a PDF-y dociągamy równolegle.
    """
    strony_aktow: list[tuple[str, str]] = []
    korzen = strona(f"{adres}/")
    dzialy = sorted(set(re.findall(r'href="(dzienniki[^"]*?/index\.html)"', korzen)))
    odwiedzone: set[str] = set()
    do_obejrzenia = [f"{adres}/{d}" for d in dzialy]
    while do_obejrzenia:
        biezaca = do_obejrzenia.pop()
        if biezaca in odwiedzone:
            continue
        odwiedzone.add(biezaca)
        tresc = strona(biezaca)
        katalog = biezaca.rsplit("/", 1)[0]
        for odnosnik in re.findall(r'href="([^"#?]+/index\.html)"', tresc):
            cel = urllib.parse.urljoin(katalog + "/", odnosnik)
            if not cel.startswith(f"{adres}/dzienniki"):
                continue
            ogon = cel[len(adres) + 1 :]
            if "/" in ogon.rstrip("/index.html") and re.search(
                r"/(zarzadzenie|obwieszczenie|komunikat|decyzja|postanowienie|"
                r"porozumienie|uchwala|informacja|ogloszenie|wyrok)/",
                cel,
            ):
                strony_aktow.append((cel, tresc))
            elif cel not in odwiedzone:
                do_obejrzenia.append(cel)

    def jedna(para: tuple[str, str]) -> dict | None:
        adres_aktu = para[0]
        tresc = strona(adres_aktu)
        plik = re.search(r'href="([^"]+\.pdf)"', tresc)
        if not plik:
            return None
        naglowek = bez_znacznikow(tresc)
        oznaczenie = re.search(r"\(Poz\.\s*(\d+)\)", naglowek)
        rocznik = re.search(r"dzienniki[^/]*?(\d{4})", adres_aktu)
        data = re.search(r"Data publikacji:\s*(\d{4}-\d{2}-\d{2})", naglowek)
        if not oznaczenie or not (rocznik or data):
            return None
        rok = int(rocznik.group(1)) if rocznik else int(data.group(1)[:4])
        tytul = re.search(r"\(Poz\.\s*\d+\)\s*(.+?)(?:\s*Data publikacji|\s*$)", naglowek)
        nazwa = tytul.group(1).strip()[:600] if tytul else ""
        return {
            "rok": rok,
            "poz": int(oznaczenie.group(1)),
            # Katalog wydawcy nie rozróżnia rodzajów aktu (obwieszczenia leżą pod
            # „zarzadzenie"), więc rodzaj bierzemy z pierwszego słowa tytułu.
            "typ": nazwa.split(" ", 1)[0],
            "status": "",
            "adres_publikacyjny": "",
            "ogloszenie": data.group(1) if data else "",
            "tytul": nazwa,
            "pdf": urllib.parse.urljoin(adres_aktu, html.unescape(plik.group(1))),
        }

    zebrane: dict[tuple[int, int], dict] = {}
    with ThreadPoolExecutor(max_workers=WATKI[0]) as pula:
        for zlecenie in as_completed([pula.submit(jedna, p) for p in strony_aktow]):
            try:
                wpis = zlecenie.result()
            except Exception:
                continue
            if wpis:
                zebrane.setdefault((wpis["rok"], wpis["poz"]), wpis)
    return sorted(zebrane.values(), key=lambda w: (w["rok"], w["poz"]))


ZBIERACZE = {"wordpress": wykaz_wordpress, "nauka": wykaz_nauka, "mos": wykaz_mos}


# --- zapis ------------------------------------------------------------------


def zapisz_wykaz(katalog: str, rok: int, pozycje: list[dict]) -> None:
    """Metryka rocznika — poza składem, bo skład trzyma wyłącznie treść aktów."""
    cel = WYKAZY / katalog / f"{rok}.tsv"
    cel.parent.mkdir(parents=True, exist_ok=True)
    wiersze = ["eli\trok\tpoz\ttyp\tstatus\tadres_publikacyjny\togloszenie\ttytul"]
    for wpis in sorted(pozycje, key=lambda w: w["poz"]):
        pola = [
            "",
            str(rok),
            str(wpis["poz"]),
            wpis["typ"],
            wpis["status"],
            wpis["adres_publikacyjny"],
            wpis["ogloszenie"],
            wpis["tytul"],
        ]
        wiersze.append("\t".join(p.replace("\t", " ").replace("\n", " ") for p in pola))
    cel.write_text("\n".join(wiersze) + "\n", encoding="utf-8")


def jeden_akt(galaz: str, katalog: str, skrot: str, wpis: dict) -> tuple[str, int]:
    cel = sciezka_aktu(galaz, katalog, skrot, wpis["rok"], str(wpis["poz"]))
    if cel.exists() and cel.stat().st_size > PROG_ZNAKOW:
        return "byl", cel.stat().st_size
    tekst = tekst_z_pdf(siec(wpis["pdf"]))
    if len(tekst) < PROG_ZNAKOW:
        return "pusty", len(tekst)
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst + "\n", encoding="utf-8")
    return "nowy", len(tekst)


def czytaj_rejestr() -> list[dict]:
    publikatory = []
    for wiersz in REJESTR.read_text(encoding="utf-8").splitlines():
        if not wiersz.strip() or wiersz.startswith("#"):
            continue
        grupa, silnik, skrot, katalog, adres, nazwa = wiersz.split("\t")
        publikatory.append(
            {
                "grupa": grupa,
                "silnik": silnik,
                "skrot": skrot,
                "katalog": katalog,
                "adres": adres,
                "nazwa": nazwa,
            }
        )
    return publikatory


def bieg(wybrane: set[str] | None, tylko_wykazy: bool, watki: int) -> None:
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    dziennik = DZIENNIK.open("a", encoding="utf-8")

    def zapisz(tekst: str) -> None:
        stempel = time.strftime("%Y-%m-%dT%H:%M:%S")
        print(f"{stempel} {tekst}", flush=True)
        dziennik.write(f"{stempel} {tekst}\n")
        dziennik.flush()

    for publikator in czytaj_rejestr():
        skrot, silnik = publikator["skrot"], publikator["silnik"]
        if wybrane and skrot not in wybrane:
            continue
        if silnik not in ZBIERACZE:
            zapisz(f"{skrot} pominiety: silnik {silnik} ma osobny pobieracz")
            continue
        galaz, katalog = GALEZIE[publikator["grupa"]], publikator["katalog"]
        try:
            pozycje = ZBIERACZE[silnik](publikator["adres"])
        except Exception as blad:
            zapisz(f"{skrot} BLAD wykazu: {blad}")
            continue
        zapisz(f"{skrot} wykaz: pozycji={len(pozycje)}")

        po_latach: dict[int, list[dict]] = {}
        for wpis in pozycje:
            po_latach.setdefault(wpis["rok"], []).append(wpis)
        for rok in sorted(po_latach):
            zapisz_wykaz(katalog, rok, po_latach[rok])
        if tylko_wykazy:
            continue

        for rok in sorted(po_latach):
            licznik = {"nowy": 0, "byl": 0, "pusty": 0, "blad": 0}
            with ThreadPoolExecutor(max_workers=watki) as pula:
                zlecenia = [
                    pula.submit(jeden_akt, galaz, katalog, skrot, wpis) for wpis in po_latach[rok]
                ]
                for zlecenie in as_completed(zlecenia):
                    try:
                        licznik[zlecenie.result()[0]] += 1
                    except Exception:
                        licznik["blad"] += 1
            zapisz(
                f"{skrot} {rok} deklarowane={len(po_latach[rok])} nowe={licznik['nowy']} "
                f"byly={licznik['byl']} puste={licznik['pusty']} bledy={licznik['blad']}"
            )
    dziennik.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publikatory", help="skróty po przecinku, np. me,mein")
    parser.add_argument(
        "--tylko-wykazy", action="store_true", help="samo rozpoznanie liczby pozycji"
    )
    parser.add_argument("--watki", type=int, default=WATKI[0])
    parser.add_argument("--socks", default="", help="tunel SOCKS, np. 127.0.0.1:18081")
    args = parser.parse_args()
    WATKI[0] = args.watki
    SOCKS[0] = args.socks
    wybrane = {s.strip().lower() for s in args.publikatory.split(",")} if args.publikatory else None
    bieg(wybrane, args.tylko_wykazy, args.watki)
    return 0


if __name__ == "__main__":
    sys.exit(main())
