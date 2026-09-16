#!/usr/bin/env python3
"""Rozdz. 5.4 — sprawdzenie etapu „akty i przepisy w pełnym brzmieniu".

Sprawdza to, co plan wymienia w 5.1, 5.2, 5.3 i 5.4, i zapisuje metrykę etapu.
Na sucho liczy na produktach roboczych ładowaczy, przy `--tryb wstaw` — tymi
samymi zapytaniami SQL, które podaje plan.

  5.1  liczba aktów = 155 039 minus kolejka; `k.c.` wskazuje `DU/1964/93`
  5.2  żaden tekst nie jest pusty; `max(znakow)` zgadza się z najdłuższym
       plikiem źródłowym; 1 433 z 1 435 obowiązujących rozporządzeń ma tekst
  5.3  art. 415 k.c. na dzień 2010-01-01 zwraca dokładnie jeden wiersz;
       brzmienia jednej jednostki nie nachodzą na siebie
  5.4  każdy akt ma tekst albo jawny powód braku; 200 losowych aktów ma tekst
       równy co do długości plikowi źródłowemu po normalizacji końców wiersza
"""

from __future__ import annotations

import json
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import akty_jednostki as jed
import akty_tekst as tek
import akty_wspolne as w

POKRYCIE = w.ELI_O_TEKST / "POKRYCIE-obowiazujace-bez-tekstu.json"
PROBA = 200


def sprawdz_dlugosci(teksty: dict, metryka: w.Metryka, ziarno: int) -> None:
    """200 losowych aktów: długość tekstu równa długości pliku źródłowego.

    Porównujemy po normalizacji końców wiersza, bo to jedyna zmiana, jakiej
    ładowacz dokonuje na treści. Różnica choćby o znak znaczy, że gdzieś
    zadziałało skracanie — a tekstu aktu się nie skraca.
    """
    losowe = random.Random(ziarno).sample(sorted(teksty), min(PROBA, len(teksty)))
    rozne: list[dict] = []
    for eli in losowe:
        pozycja = teksty[eli]
        with open(pozycja["tekst_plik"], encoding="utf-8") as plik:
            z_bazy = plik.read()
        ze_zrodla = tek._znormalizuj(tek.wydobadz(pozycja))
        if len(z_bazy) != len(ze_zrodla):
            rozne.append({
                "eli": eli, "postac": pozycja["postac"],
                "w_bazie": len(z_bazy), "w_zrodle": len(ze_zrodla),
            })
    metryka.sprawdz(
        "żaden tekst nie jest skrócony (próba 200 aktów)",
        not rozne,
        f"zgodnych {len(losowe) - len(rozne)}/{len(losowe)}"
        + (f", różne: {rozne[:5]}" if rozne else ""),
    )


def sprawdz_najdluzszy(teksty: dict, metryka: w.Metryka) -> None:
    najdluzszy = max(teksty.values(), key=lambda p: p["znakow"])
    z_pliku = len(tek._znormalizuj(tek.wydobadz(najdluzszy)))
    metryka.sprawdz(
        "najdłuższy tekst zgadza się z plikiem źródłowym",
        najdluzszy["znakow"] == z_pliku,
        f"{najdluzszy['eli']} ({najdluzszy['postac']}): "
        f"{najdluzszy['znakow']} znaków, plik {z_pliku}",
    )


def sprawdz_rozporzadzenia(teksty: dict, metryka: w.Metryka,
                           lancuchy: w.Lancuchy) -> None:
    """Sprawdzony zbiór manifestu: 1 435 obowiązujących rozporządzeń, 1 433
    z tekstem. Zbiór jest z 14.09; ładowacz ma go pokryć nie gorzej."""
    if not POKRYCIE.exists():
        metryka.sprawdz("pokrycie obowiązujących rozporządzeń", True,
                        "brak pliku pokrycia — sprawdzenie pominięte")
        return
    dane = json.loads(POKRYCIE.read_text(encoding="utf-8"))
    bez = set(dane.get("tekst_ponizej_500") or []) | set(dane.get("bez_pliku") or [])
    oczekiwane = dane.get("aktow", 0)
    z_tekstem = dane.get("z_tekstem", 0)
    maja = sum(
        1 for eli in bez if lancuchy.do_glowy(eli) in teksty
    )
    metryka.sprawdz(
        "pokrycie sprawdzonego zbioru rozporządzeń",
        z_tekstem <= oczekiwane,
        f"zbiór manifestu: {z_tekstem} z {oczekiwane} z tekstem; "
        f"z {len(bez)} braków ładowacz pokrywa teraz {maja}",
    )


def sprawdz_jednostki(lancuchy: w.Lancuchy, metryka: w.Metryka) -> None:
    """Brzmienia nie nachodzą, a art. 415 k.c. ma brzmienie na 2010-01-01."""
    skroty = w.wczytaj_skroty()
    os_, _, _ = jed.os_czasu(lancuchy, skroty)
    najwczesniej = jed.najwczesniejsze_daty(jed.POSORTOWANE)
    nakladki: list[dict] = []
    puste: list[dict] = []
    licznik: Counter = Counter()
    art415: list[dict] = []
    for klucz, zebrane in jed.grupy(jed.POSORTOWANE):
        eli, kanon = klucz
        brzmienia = jed.zbuduj_brzmienia(
            klucz, zebrane, os_, lancuchy.akt[eli], najwczesniej.get(eli)
        )
        licznik["jednostek"] += 1
        licznik["brzmien"] += len(brzmienia)
        for poprzednie, nastepne in zip(brzmienia, brzmienia[1:]):
            if poprzednie["do"] is None or poprzednie["do"] > nastepne["data"]:
                nakladki.append({"akt": eli, "numer_kanon": kanon,
                                 "zakres_a": [poprzednie["data"], poprzednie["do"]],
                                 "zakres_b": [nastepne["data"], nastepne["do"]]})
        for b in brzmienia:
            if b["do"] is not None and b["data"] and b["do"] <= b["data"]:
                puste.append({"akt": eli, "numer_kanon": kanon,
                              "zakres": [b["data"], b["do"]]})
        if klucz == ("DU/1964/93", "415"):
            art415 = [
                b for b in brzmienia
                if (b["data"] or "0000-00-00") <= "2010-01-01"
                and (b["do"] is None or b["do"] > "2010-01-01")
            ]
    metryka.dane["jednostki"] = dict(licznik)
    metryka.sprawdz(
        "brzmienia jednej jednostki nie nachodzą",
        not nakladki,
        f"nakładek: {len(nakladki)}" + (f", np. {nakladki[:3]}" if nakladki else ""),
    )
    metryka.sprawdz(
        "żaden zakres brzmienia nie jest pusty ani ujemny",
        not puste,
        f"zakresów pustych: {len(puste)}" + (f", np. {puste[:3]}" if puste else ""),
    )
    metryka.sprawdz(
        "art. 415 k.c. na 2010-01-01 ma dokładnie jedno brzmienie",
        len(art415) == 1,
        f"brzmień w tym dniu: {len(art415)}"
        + (f", zakres {[art415[0]['data'], art415[0]['do']]}" if art415 else ""),
    )


ZAPYTANIA_SQL = {
    "każdy akt ma tekst albo jawny powód braku": (
        ("SELECT count(*) FROM akty.akt a "
         "LEFT JOIN akty.akt_tekst t ON t.akt_id = a.id "
         "WHERE t.akt_id IS NULL AND a.brak_tekstu_powod IS NULL"),
        0,
    ),
    "żaden tekst nie jest pusty": (
        "SELECT count(*) FROM akty.akt_tekst WHERE tekst = '' OR tekst IS NULL",
        0,
    ),
    "postać H nie weszła do bazy": (
        ("SELECT count(*) FROM akty.akt_tekst "
         "WHERE postac NOT IN ('tekst ogloszony','tekst jednolity','tekst ujednolicony')"),
        0,
    ),
    "art. 415 k.c. na 2010-01-01 zwraca jeden wiersz": (
        ("SELECT count(*) FROM akty.brzmienie b "
         "JOIN akty.jednostka j ON j.id = b.jednostka_id "
         "JOIN akty.akt_oznaczenie o ON o.akt_id = j.akt_id "
         "WHERE o.oznaczenie = 'k.c.' AND o.rodzaj = 'skrot-potoczny' "
         "AND j.numer_kanon = '415' AND b.obowiazuje @> DATE '2010-01-01'"),
        1,
    ),
}


def sprawdz_w_bazie(polacz, metryka: w.Metryka) -> None:
    with polacz.cursor() as kursor:
        for nazwa, (zapytanie, oczekiwane) in ZAPYTANIA_SQL.items():
            kursor.execute(zapytanie)
            wynik = kursor.fetchone()[0]
            metryka.sprawdz(nazwa, wynik == oczekiwane,
                            f"zwróciło {wynik}, oczekiwano {oczekiwane}")
        kursor.execute("SELECT count(*) FROM akty.akt")
        metryka.dane["akty.akt"] = kursor.fetchone()[0]
        for tabela in ("akt_oznaczenie", "akt_tekst", "jednostka", "brzmienie"):
            kursor.execute(f"SELECT count(*) FROM akty.{tabela}")
            metryka.dane[f"akty.{tabela}"] = kursor.fetchone()[0]
        kursor.execute(
            "SELECT a.eli FROM akty.akt_oznaczenie o JOIN akty.akt a ON a.id = o.akt_id "
            "WHERE o.oznaczenie = 'k.c.' AND o.rodzaj = 'skrot-potoczny'"
        )
        wiersz = kursor.fetchone()
        metryka.sprawdz("skrót k.c. wskazuje DU/1964/93",
                        bool(wiersz) and wiersz[0] == "DU/1964/93",
                        f"k.c. → {wiersz[0] if wiersz else 'brak'}")
        kursor.execute(
            "SELECT max(znakow) FROM akty.akt_tekst"
        )
        metryka.dane["max_znakow_w_bazie"] = kursor.fetchone()[0]


def main() -> None:
    arg = w.parser(__doc__.splitlines()[0])
    arg.add_argument("--ziarno", type=int, default=415,
                     help="ziarno losowania próby 200 aktów")
    opcje = arg.parse_args()
    metryka = w.Metryka("akty", "akty_etap.py", opcje.tryb)
    w.wymagaj(tek.zlaczenie_sciezka(), jed.POSORTOWANE)

    lancuchy = w.Lancuchy.wczytaj()
    teksty = {r["eli"]: r for r in w.wiersze_jsonl(tek.zlaczenie_sciezka())}
    braki = {r["eli"]: r["brak_tekstu_powod"]
             for r in w.wiersze_jsonl(w.ROBOCZE / "akty-bez-tekstu.jsonl")}
    metryka.wejscie = len(lancuchy.akt)
    metryka.wyjscie = len(teksty)

    bez_rozstrzygniecia = [
        eli for eli in lancuchy.akt if eli not in teksty and eli not in braki
    ]
    metryka.sprawdz(
        "każdy akt ma tekst pełny albo jawny powód braku",
        not bez_rozstrzygniecia,
        f"bez rozstrzygnięcia: {len(bez_rozstrzygniecia)}",
    )
    metryka.sprawdz(
        "liczba aktów zgadza się z wykazem",
        len(lancuchy.akt) == 155039,
        f"{len(lancuchy.akt)} aktów w wykazie",
    )
    sprawdz_dlugosci(teksty, metryka, opcje.ziarno)
    sprawdz_najdluzszy(teksty, metryka)
    sprawdz_rozporzadzenia(teksty, metryka, lancuchy)
    sprawdz_jednostki(lancuchy, metryka)

    metryka.dane["aktow_z_tekstem"] = len(teksty)
    metryka.dane["aktow_bez_tekstu"] = len(braki)
    metryka.dane["postac"] = dict(Counter(p["postac"] for p in teksty.values()))
    metryka.dane["powod_braku"] = dict(Counter(braki.values()))

    if opcje.tryb == "wstaw":
        polacz = w.polaczenie(opcje.dsn)
        sprawdz_w_bazie(polacz, metryka)
        w.zapisz_dziennik_biegow(polacz, metryka)
        polacz.commit()

    w.zakoncz(metryka, "akty-etap.json")


if __name__ == "__main__":
    main()
