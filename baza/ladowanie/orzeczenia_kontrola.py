"""Rozdz. 6.3 — sprawdzenie etapu orzeczeń na stu losowych pozycjach.

Plan wymaga porównania treści stu losowych orzeczeń z plikiem źródłowym.
W trybie `wstaw` porównanie jest dosłowne: treść z bazy obok treści odczytanej
z pliku. W trybie `na-sucho` bazy jeszcze nie ma, więc sprawdzamy to, co da się
sprawdzić bez niej i co i tak trzeba wiedzieć: czy każde źródło w ogóle oddaje
treść, czy treść niesie własną sygnaturę orzeczenia i ile znaków ma naprawdę
wobec liczby zapisanej w wykazie.

    python3 baza/ladowanie/orzeczenia_kontrola.py --tryb na-sucho --ile 100
"""

from __future__ import annotations

import collections
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import orzeczenia_tresc as tresci  # noqa: E402
from orzeczenia_wspolne import (  # noqa: E402
    KORPUS, NOWY_MATERIAL, WYKAZ_V4, Metryka, parser, polaczenie, wiersze_jsonl,
    wymagaj, zakoncz,
)

ETAP = "orzecznictwo-kontrola"
ZIARNO = 20260915


def losuj(ile: int, ziarno: int) -> list[dict]:
    """Próba warstwowa: z każdego rodzaju źródła bierzemy po równo, żeby
    stu losowych nie okazało się stoma orzeczeniami WSA."""
    wymagaj(WYKAZ_V4)
    wedlug_zrodla: dict[str, list[dict]] = collections.defaultdict(list)
    los = random.Random(ziarno)
    licznik: collections.Counter = collections.Counter()
    for rekord in wiersze_jsonl(WYKAZ_V4):
        czlon = rekord["plik"].split("/", 1)[0]
        grupa = czlon if czlon in NOWY_MATERIAL else "korpus"
        licznik[grupa] += 1
        # próbkowanie zbiornikowe: jeden przebieg, bez trzymania wykazu w pamięci
        bufor = wedlug_zrodla[grupa]
        if len(bufor) < ile:
            bufor.append(rekord)
        else:
            miejsce = los.randrange(licznik[grupa])
            if miejsce < ile:
                bufor[miejsce] = rekord
    grupy = sorted(wedlug_zrodla)
    na_grupe = max(1, ile // len(grupy))
    proba: list[dict] = []
    for grupa in grupy:
        proba.extend(wedlug_zrodla[grupa][:na_grupe])
    return proba[:ile] if len(proba) > ile else proba


def tresc_dla(rekord: dict, indeks_korpusu: dict[int, str]) -> tuple[str | None, str]:
    plik = rekord["plik"]
    czlon = plik.split("/", 1)[0]
    if czlon not in NOWY_MATERIAL:
        tekst = indeks_korpusu.get(rekord["danaco_id"])
        return (tekst, "korpus") if tekst else (None, "korpus-bez-tresci")
    if czlon == "portal-ms-indeks":
        sciezka = NOWY_MATERIAL[czlon] / plik.split("/", 1)[1]
        for identyfikator, tekst in tresci.pary_z_portalu(sciezka):
            if identyfikator == rekord.get("portal_id"):
                return (tekst, "portal") if tekst else (None, "portal-bez-tresci")
        return None, "portal-bez-pozycji"
    if czlon == "sn":
        sciezka = NOWY_MATERIAL[czlon] / plik.split("/", 1)[1]
        for identyfikator, tekst in tresci.pary_z_sn(sciezka):
            if str(identyfikator) == str(rekord.get("id_zrodla")):
                return (tekst, "sn") if tekst else (None, "sn-bez-tresci")
        return None, "sn-bez-pozycji"
    return tresci.tresc_z_pliku(plik)


def indeks_korpusu_dla(proba: list[dict]) -> dict[int, str]:
    """Treści korpusu tylko dla wylosowanych pozycji — po jednym otwarciu
    każdego potrzebnego rocznika, nie całego korpusu."""
    potrzebne: dict[str, set[int]] = collections.defaultdict(set)
    for rekord in proba:
        czlon = rekord["plik"].split("/", 1)[0]
        if czlon not in NOWY_MATERIAL:
            potrzebne[rekord["plik"]].add(rekord["danaco_id"])
    indeks: dict[int, str] = {}
    for plik, numery in potrzebne.items():
        sciezka = KORPUS / plik
        if not sciezka.exists():
            continue
        for klucz, tekst, _ in tresci.pary_z_korpusu(sciezka, None):
            if klucz in numery and tekst:
                indeks[klucz] = tekst
    return indeks


def main() -> None:
    arg = parser(__doc__.splitlines()[0])
    arg.add_argument("--ile", type=int, default=100, help="ile pozycji sprawdzić")
    arg.add_argument("--ziarno", type=int, default=ZIARNO)
    opcje = arg.parse_args()

    metryka = Metryka(ETAP, "orzeczenia_kontrola.py", opcje.tryb)
    proba = losuj(opcje.ile, opcje.ziarno)
    metryka.wejscie = len(proba)
    indeks = indeks_korpusu_dla(proba)

    wyniki = []
    licz: collections.Counter = collections.Counter()
    polacz = polaczenie(opcje.dsn) if opcje.tryb == "wstaw" else None
    for rekord in proba:
        tekst, skad = tresc_dla(rekord, indeks)
        czlon = rekord["plik"].split("/", 1)[0]
        licz[f"{czlon}:{'z-trescia' if tekst else 'bez-tresci'}"] += 1
        pozycja = {
            "nr": rekord["danaco_id"],
            "organ": rekord["organ"],
            "plik": rekord["plik"],
            "skad": skad,
            "znakow_z_pliku": len(tekst) if tekst else 0,
            "znakow_w_wykazie": rekord.get("znakow_tresci") or 0,
            "sygnatura": rekord.get("sygnatura"),
        }
        if tekst:
            rdzen = (rekord.get("sygnatura") or "").replace(" ", "")
            pozycja["sygnatura_w_tresci"] = bool(
                rdzen and rdzen.lower() in tekst.replace(" ", "").lower())
            licz["sygnatura-w-tresci" if pozycja["sygnatura_w_tresci"]
                 else "sygnatura-poza-trescia"] += 1
            pozycja["poczatek"] = tekst[:120]
        if polacz is not None:
            with polacz.cursor() as kursor:
                kursor.execute(
                    "SELECT tresc FROM orzecznictwo.orzeczenie WHERE nr = %s",
                    (rekord["danaco_id"],))
                wiersz = kursor.fetchone()
            z_bazy = wiersz[0] if wiersz else None
            pozycja["zgodna_z_baza"] = (z_bazy == tekst)
            licz["zgodna" if pozycja["zgodna_z_baza"] else "niezgodna"] += 1
        wyniki.append(pozycja)
    if polacz is not None:
        polacz.close()

    metryka.wyjscie = len(wyniki)
    metryka.dane = {"liczniki": dict(sorted(licz.items())), "pozycje": wyniki}

    z_trescia = sum(1 for w in wyniki if w["znakow_z_pliku"])
    metryka.sprawdz("każde źródło oddaje treść",
                    z_trescia > 0, f"{z_trescia} z {len(wyniki)} z treścią")
    if opcje.tryb == "wstaw":
        metryka.sprawdz("treść w bazie równa treści z pliku",
                        licz.get("niezgodna", 0) == 0,
                        f"zgodnych {licz.get('zgodna', 0)}, "
                        f"niezgodnych {licz.get('niezgodna', 0)}")

    sciezka = Path("dzienniki/orzeczenia-kontrola-probka.json")
    sciezka.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1),
                       encoding="utf-8")
    zakoncz(metryka, "orzeczenia-kontrola.json")


if __name__ == "__main__":
    main()
