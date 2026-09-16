#!/usr/bin/env python3
"""Pobranie aktów z Dziennika Urzędowego Ministra Obrony Narodowej.

Serwis składa strony htmx-em: `/dziennik/pozycje/<rok>?page=<n>` oddaje trzydzieści
pozycji rocznika, a `/dziennik/pozycja/<slug>` — metrykę aktu wraz z odnośnikiem
do PDF-u z treścią. Pozycji ani slugów nie da się wyliczyć, więc trzeba przejść
listy.

Przed serwisem stoi ochrona F5 (`bobcmn`, ciasteczka TSPD). Odpowiada wyłącznie
klientowi z pełnym zestawem nagłówków przeglądarki i kompresją, a przy natłoku
żądań podmienia treść na stronę z zagadką — także prawdziwej przeglądarce, i to
na długo. Dlatego: pobranie idzie przez `curl` ze wspólnym słojem ciasteczek,
najwyżej kilka wątków, z przerwą między żądaniami, a ruch można przełożyć na inny
adres wyjściowy tunelem SOCKS (`--socks 127.0.0.1:18081`), a odstęp między żądaniami
dobrać kluczem `--odstep`. Stronę-zagadkę
rozpoznajemy po `bobcmn` i traktujemy jak błąd, nie jak pustą listę.

Użycie:
    pobierz_mon.py --socks 127.0.0.1:18081
    pobierz_mon.py --od-roku 2024 --tylko-wykazy
"""

from __future__ import annotations

import argparse
import html
import re
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pobierz import GALEZIE, PROG_ZNAKOW, sciezka_aktu  # noqa: E402
from pobierz_serwisy import bez_znacznikow, tekst_z_pdf, zapisz_wykaz  # noqa: E402

ADRES = "https://www.dz.urz.mon.gov.pl"
GALAZ = GALEZIE["min"]
SKROT = "mon"
KATALOG = "ministra-obrony-narodowej"
DZIENNIK = Path(__file__).resolve().parents[2] / "dzienniki" / "dzienniki-resortowe-mon.log"

PRZEGLADARKA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
)
ODSTEP = [0.6]
PROBY = 4
LIMIT_CZASU = 60

_slój = threading.local()
_zwloka = threading.Lock()
_ostatnie = [0.0]


class Zagadka(RuntimeError):
    """Serwis odpowiedział stroną ochrony F5 zamiast treścią."""


def _ciasteczka() -> str:
    """Słój ciasteczek osobny dla wątku — curl nie dzieli go bezpiecznie."""
    if not hasattr(_slój, "plik"):
        katalog = Path(tempfile.mkdtemp(prefix="mon-"))
        _slój.plik = str(katalog / "ciasteczka")
    return _slój.plik


def siec(adres: str, socks: str | None) -> bytes:
    """Treść spod adresu przez curl — z ciasteczkami, kompresją i odstępem."""
    polecenie = [
        "curl",
        "-sS",
        "-k",
        "--compressed",
        "--http1.1",
        "-m",
        str(LIMIT_CZASU),
        "-A",
        PRZEGLADARKA,
        "-H",
        "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "-H",
        "Accept-Language: pl-PL,pl;q=0.9",
        "-c",
        _ciasteczka(),
        "-b",
        _ciasteczka(),
        adres,
    ]
    if socks:
        polecenie[1:1] = ["--socks5-hostname", socks]
    ostatni: Exception | None = None
    for proba in range(PROBY):
        with _zwloka:
            przerwa = ODSTEP[0] - (time.monotonic() - _ostatnie[0])
            if przerwa > 0:
                time.sleep(przerwa)
            _ostatnie[0] = time.monotonic()
        wynik = subprocess.run(polecenie, capture_output=True, timeout=LIMIT_CZASU + 30)
        if wynik.returncode == 0 and b"bobcmn" not in wynik.stdout[:4000]:
            return wynik.stdout
        ostatni = Zagadka(f"ochrona serwisu albo blad curl ({wynik.returncode}) na {adres}")
        time.sleep(10 * (proba + 1))
    raise ostatni


def rozgrzej(socks: str | None) -> None:
    """Pierwsze wejście na stronę główną zakłada ciasteczka ochrony."""
    siec(f"{ADRES}/", socks)


WIERSZ = re.compile(
    r"(?is)<tr[^>]*>\s*<td[^>]*>\s*(\d+)\.?\s*</td>.*?"
    r'hx-get="(/dziennik/pozycja/[^"]+)"[^>]*>\s*(.*?)\s*</div>\s*</td>\s*'
    r"<td[^>]*>\s*(.*?)\s*</td>\s*<td[^>]*>\s*([0-9.]+)\s*</td>"
)


def wykaz_rocznika(rok: int, socks: str | None) -> list[dict]:
    """Pozycje rocznika — lista jest stronicowana po trzydzieści wierszy."""
    zebrane: dict[int, dict] = {}
    numer = 1
    while True:
        tresc = siec(f"{ADRES}/dziennik/pozycje/{rok}?page={numer}", socks).decode(
            "utf-8", errors="replace"
        )
        for poz, slug, tytul, organ, data in WIERSZ.findall(tresc):
            zebrane.setdefault(
                int(poz),
                {
                    "rok": rok,
                    "poz": int(poz),
                    "typ": bez_znacznikow(tytul).split(" ", 1)[0],
                    "status": "",
                    "adres_publikacyjny": "",
                    "ogloszenie": data.replace(".", "-"),
                    "tytul": bez_znacznikow(tytul),
                    "organ": bez_znacznikow(organ),
                    "slug": html.unescape(slug),
                },
            )
        strony = [int(n) for n in re.findall(r"\?page=(\d+)\"", tresc)] or [1]
        if numer >= max(strony):
            break
        numer += 1
    return sorted(zebrane.values(), key=lambda w: w["poz"])


def jeden_akt(wpis: dict, socks: str | None) -> tuple[str, int]:
    cel = sciezka_aktu(GALAZ, KATALOG, SKROT, wpis["rok"], str(wpis["poz"]))
    if cel.exists() and cel.stat().st_size > PROG_ZNAKOW:
        return "byl", cel.stat().st_size
    strona = siec(ADRES + wpis["slug"], socks).decode("utf-8", errors="replace")
    plik = re.search(r'href="([^"]+\.pdf)"', strona)
    if not plik:
        return "bez_pliku", 0
    adres_pliku = html.unescape(plik.group(1))
    if adres_pliku.startswith("/"):
        adres_pliku = ADRES + adres_pliku
    tekst = tekst_z_pdf(siec(adres_pliku, socks))
    if len(tekst) < PROG_ZNAKOW:
        return "pusty", len(tekst)
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst + "\n", encoding="utf-8")
    return "nowy", len(tekst)


def bieg(od_roku: int, do_roku: int, tylko_wykazy: bool, watki: int, socks: str | None) -> None:
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    dziennik = DZIENNIK.open("a", encoding="utf-8")

    def zapisz(tekst: str) -> None:
        stempel = time.strftime("%Y-%m-%dT%H:%M:%S")
        print(f"{stempel} {tekst}", flush=True)
        dziennik.write(f"{stempel} {tekst}\n")
        dziennik.flush()

    rozgrzej(socks)
    for rok in range(od_roku, do_roku + 1):
        try:
            pozycje = wykaz_rocznika(rok, socks)
        except Exception as blad:
            zapisz(f"mon {rok} BLAD wykazu: {blad}")
            continue
        if not pozycje:
            zapisz(f"mon {rok} wykaz pusty")
            continue
        zapisz_wykaz(KATALOG, rok, pozycje)
        zapisz(f"mon {rok} wykaz: pozycji={len(pozycje)}")
        if tylko_wykazy:
            continue
        licznik = {"nowy": 0, "byl": 0, "pusty": 0, "bez_pliku": 0, "blad": 0}
        with ThreadPoolExecutor(max_workers=watki) as pula:
            zlecenia = [pula.submit(jeden_akt, wpis, socks) for wpis in pozycje]
            for zlecenie in as_completed(zlecenia):
                try:
                    licznik[zlecenie.result()[0]] += 1
                except Exception:
                    licznik["blad"] += 1
        zapisz(
            f"mon {rok} deklarowane={len(pozycje)} nowe={licznik['nowy']} "
            f"byly={licznik['byl']} puste={licznik['pusty']} "
            f"bez_pliku={licznik['bez_pliku']} bledy={licznik['blad']}"
        )
    dziennik.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--od-roku", type=int, default=2012)
    parser.add_argument("--do-roku", type=int, default=2026)
    parser.add_argument("--tylko-wykazy", action="store_true")
    parser.add_argument("--watki", type=int, default=3)
    parser.add_argument("--socks", help="adres tunelu SOCKS, np. 127.0.0.1:18081")
    parser.add_argument(
        "--odstep",
        type=float,
        default=ODSTEP[0],
        help="przerwa miedzy zadaniami w sekundach",
    )
    args = parser.parse_args()
    ODSTEP[0] = args.odstep
    bieg(args.od_roku, args.do_roku, args.tylko_wykazy, args.watki, args.socks)
    return 0


if __name__ == "__main__":
    sys.exit(main())
