"""Braki w zbiorze mierzone ciągłością numeracji repertoriów.

Kanał zewnętrzny nie zawsze jest na dysku, a bez niego pytanie „czego brakuje" zwykle
zostaje bez odpowiedzi. Jest jednak miara, którą da się policzyć na samym materiale:
sygnatura sądowa niesie numer kolejny sprawy w danym repertorium i roczniku. Sprawy
numerowane są bez przerw, więc dziura w ciągu numerów jest śladem pozycji, której
w zbiorze nie ma.

Miara jest górnym oszacowaniem, nie liczbą dokładną, i tak trzeba ją czytać. Numer
wypada z ciągu także wtedy, gdy sprawa zakończyła się bez orzeczenia podlegającego
publikacji — cofnięciem wniosku, przekazaniem, połączeniem z inną sprawą. Dlatego
raport podaje osobno dziury w ciągu i osobno rok ostatniej pozycji, bo urwanie się
rocznika jest śladem mocniejszym: oznacza, że kanał przestał być zaciągany.
"""

import json
import os
import re
import subprocess
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import normalizuj_sygnature  # noqa: E402

KATALOG_ZRODLA = "/danaco/projekty/danaco-lex/zrodla/wyciag/orzeczenia"

# Sygnatura rozłożona na części: wydział (cyfra rzymska, nieobowiązkowy), kod
# repertorium, numer kolejny, rocznik. Wydział celowo wypada z klucza — ten sam
# ciąg numerów bywa zapisany raz z wydziałem, raz bez niego, a numeracja jest wspólna.
RE_CZESCI = re.compile(r"^(?:[IVXLC]{1,5}\s+)?([A-Z][A-Z/]{0,12})\s+(\d{1,6})/(\d{2,4})$")
RE_CZESCI_TSUE = re.compile(r"^([CTF])-(\d{1,4})/(\d{2,4})$")

# Repertoria, w których numeracja jest z założenia nieciągła i miara nie ma sensu.
# W repertorium „Ts" Trybunału numer nadaje się wnioskowi wstępnemu, a część spraw
# kończy się zarządzeniem, którego Trybunał nie publikuje — dziura nie jest tam brakiem.
POMIJANE = set()


def rocznik_czterocyfrowy(rr):
    """Rocznik dwucyfrowy na czterocyfrowy. Granica 54 wynika z tego, że materiał
    zaczyna się w latach pięćdziesiątych (pierwsze sprawy Trybunału w Luksemburgu),
    a kończy w bieżącej dekadzie — dwucyfrowy zapis nie może więc być dwuznaczny."""
    n = int(rr)
    if len(str(rr)) == 4:
        return n
    return 1900 + n if n >= 54 else 2000 + n


def zbierz(organ):
    numery = defaultdict(set)
    bez_rozbioru = 0
    razem = 0
    kat = os.path.join(KATALOG_ZRODLA, organ)
    for nazwa in sorted(os.listdir(kat)):
        if not nazwa.endswith(".jsonl.zst"):
            continue
        proces = subprocess.Popen(["zstd", "-dcq", os.path.join(kat, nazwa)],
                                  stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                  bufsize=1 << 20)
        reszta = b""
        while True:
            porcja = proces.stdout.read(8 << 20)
            if not porcja:
                break
            bufor = reszta + porcja
            wiersze = bufor.split(b"\n")
            reszta = wiersze.pop()
            for surowy in wiersze:
                if not surowy.strip():
                    continue
                try:
                    rek = json.loads(surowy)
                except Exception:
                    continue
                razem += 1
                syg = normalizuj_sygnature(rek.get("sygnatura_norm") or rek.get("sygnatura"))
                m = RE_CZESCI.match(syg) or RE_CZESCI_TSUE.match(syg)
                if not m:
                    bez_rozbioru += 1
                    continue
                kod, numer, rok = m.group(1), int(m.group(2)), rocznik_czterocyfrowy(m.group(3))
                numery[(kod, rok)].add(numer)
        proces.wait()
    return numery, razem, bez_rozbioru


def policz(organ, prog_rocznika=3):
    numery, razem, bez_rozbioru = zbierz(organ)
    wg_lat = defaultdict(lambda: {"pozycji": 0, "dziur": 0, "najwyzszy_numer": 0,
                                  "repertoriow": 0})
    dziury_wg_kodu = defaultdict(int)
    pozycji_wg_kodu = defaultdict(int)
    ostatni_rok_kodu = {}
    for (kod, rok), zbior in numery.items():
        if kod in POMIJANE or len(zbior) < prog_rocznika:
            # Rocznik z pojedynczą pozycją nie mówi nic o ciągu; wliczamy go do liczby
            # pozycji, ale nie liczymy z niego dziur, bo najwyższy numer bywa tam
            # przypadkową sprawą z końca roku i dawałby setki fikcyjnych braków.
            wg_lat[rok]["pozycji"] += len(zbior)
            pozycji_wg_kodu[kod] += len(zbior)
            ostatni_rok_kodu[kod] = max(ostatni_rok_kodu.get(kod, 0), rok)
            continue
        najwyzszy = max(zbior)
        dziur = najwyzszy - len(zbior)
        wg_lat[rok]["pozycji"] += len(zbior)
        wg_lat[rok]["dziur"] += dziur
        wg_lat[rok]["najwyzszy_numer"] = max(wg_lat[rok]["najwyzszy_numer"], najwyzszy)
        wg_lat[rok]["repertoriow"] += 1
        dziury_wg_kodu[kod] += dziur
        pozycji_wg_kodu[kod] += len(zbior)
        ostatni_rok_kodu[kod] = max(ostatni_rok_kodu.get(kod, 0), rok)

    return {
        "organ": organ,
        "pozycji_razem": razem,
        "sygnatur_nierozebranych": bez_rozbioru,
        "pozycji_w_ciagach": sum(v["pozycji"] for v in wg_lat.values()),
        "dziur_w_ciagach": sum(v["dziur"] for v in wg_lat.values()),
        "wg_lat": {str(r): wg_lat[r] for r in sorted(wg_lat)},
        "wg_repertorium": {
            k: {"pozycji": pozycji_wg_kodu[k], "dziur": dziury_wg_kodu[k],
                "ostatni_rocznik": ostatni_rok_kodu.get(k)}
            for k in sorted(pozycji_wg_kodu, key=lambda x: -pozycji_wg_kodu[x])[:40]
        },
    }


def main():
    wyjscie = sys.argv[1]
    organy = sys.argv[2:] or ["TK", "SN", "TSUE"]
    wynik = {}
    for organ in organy:
        wynik[organ] = policz(organ)
        print(f"{organ}: pozycji {wynik[organ]['pozycji_razem']}, "
              f"dziur w ciagach {wynik[organ]['dziur_w_ciagach']}", flush=True)
    with open(wyjscie, "w", encoding="utf-8") as f:
        json.dump(wynik, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
