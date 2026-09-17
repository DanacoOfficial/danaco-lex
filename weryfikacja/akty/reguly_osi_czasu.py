"""Wspólne reguły osi czasu aktów: czytanie rejestru ELI, tożsamość łańcucha
(akt macierzysty kontra kopia tekstu jednolitego), porządkowanie dat.

Reguły siedzą w jednym module, bo etap budujący wersje aktu i etap czytający przypisy
z tekstów ujednoliconych muszą tak samo rozstrzygać, czy DU/2025/383 jest osobnym aktem,
czy tylko obwieszczeniem z tekstem Kodeksu karnego. Rozjazd tej jednej reguły dałby dwa
niezgodne wykazy dat i nie dałoby się orzec, który jest prawdziwy.
"""

import json
import re

REJESTR = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json"

# Krawędzie z datą. Data przy krawędzi to data skutku dla aktu opisywanego, nie data
# wydania aktu powiązanego — sprawdzone na Kodeksie karnym: przy DU/2022/1726 stoi
# 2022-09-01, czyli dzień wejścia w życie tej nowelizacji, a nie dzień jej ogłoszenia.
KRAWEDZ_ZMIENIAJACE = "Akty zmieniające"
KRAWEDZ_UCHYLAJACE = "Akty uchylające"
KRAWEDZ_UCHYLENIA_Z = "Uchylenia wynikające z"
KRAWEDZ_NOWELIZACJE_PO_TJ = "Nowelizacje po tekście jednolitym"
KRAWEDZ_TJ_DLA_AKTU = "Tekst jednolity dla aktu"
KRAWEDZ_INF_O_TJ = "Inf. o tekście jednolitym"

RE_DATA = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")

# Dziennik Ustaw zaczyna się w 1918 r.; data wcześniejsza albo późniejsza niż 2100 r.
# to błąd zapisu w rejestrze, nie fakt prawny, i nie wolno jej wpuścić na oś czasu.
ROK_MIN = 1918
ROK_MAX = 2100


def data_poprawna(s):
    """Zwraca datę ISO albo None. Odrzuca daty spoza zakresu istnienia Dziennika Ustaw."""
    if not s or not isinstance(s, str):
        return None
    m = RE_DATA.match(s.strip())
    if not m:
        return None
    rok, mies, dzien = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not (ROK_MIN <= rok <= ROK_MAX):
        return None
    if not (1 <= mies <= 12 and 1 <= dzien <= 31):
        return None
    return s.strip()


def wczytaj_rejestr(sciezka=REJESTR):
    with open(sciezka, encoding="utf-8") as f:
        return json.load(f)


def zbuduj_mape_lancuchow(rejestr):
    """Zwraca (do_macierzystego, kopie_tj).

    do_macierzystego: eli kopii tekstu jednolitego -> eli aktu macierzystego.
    Obwieszczenie z tekstem jednolitym ma krawędź „Tekst jednolity dla aktu" wskazującą
    akt pierwotny; nie jest osobnym aktem na osi czasu, bo nie zmienia treści prawa,
    tylko ogłasza ją na nowo. Przeciwną krawędź („Inf. o tekście jednolitym") ma akt
    macierzysty. Rozwiązujemy przechodnio z blokadą cyklu, bo w rejestrze zdarza się
    obwieszczenie wskazujące inne obwieszczenie.
    """
    bezposrednio = {}
    for eli, wpis in rejestr.items():
        cele = (wpis.get("references") or {}).get(KRAWEDZ_TJ_DLA_AKTU) or []
        cele = [c.get("id") for c in cele if c.get("id") and c.get("id") != eli]
        # Obwieszczenie zbiorcze ogłaszające tekst jednolity kilku aktów naraz nie ma
        # jednego macierzystego; zostawiamy je jako własny łańcuch, inaczej przypisalibyśmy
        # jego daty losowo wybranemu aktowi.
        if len(cele) == 1:
            bezposrednio[eli] = cele[0]
    do_macierzystego = {}
    for eli in bezposrednio:
        widziane = {eli}
        biezacy = eli
        while biezacy in bezposrednio:
            nastepny = bezposrednio[biezacy]
            if nastepny in widziane or nastepny not in rejestr:
                break
            widziane.add(nastepny)
            biezacy = nastepny
        if biezacy != eli:
            do_macierzystego[eli] = biezacy
    kopie_tj = {}
    for kopia, macierzysty in do_macierzystego.items():
        kopie_tj.setdefault(macierzysty, []).append(kopia)
    return do_macierzystego, kopie_tj
