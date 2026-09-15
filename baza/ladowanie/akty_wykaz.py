#!/usr/bin/env python3
"""Rozdz. 5.1–5.2 — wczytanie aktów, oznaczeń i pełnych tekstów.

Tożsamością aktu jest adres rejestru ELI (`DU/1964/93`); skróty schodzą do
tablicy `akty.akt_oznaczenie` z kluczem głównym `(oznaczenie, rodzaj)`. Dzięki
temu jeden skrót wskazuje jeden akt — sprawdzenie z 5.4 jest wymuszone
konstrukcją, a nie kontrolą w kodzie.

Pięć rodzajów oznaczeń:
  `adres-rejestru`     — sam adres ELI, tożsamość aktu
  `adres-isap`         — postać `WDU19640160093` z rejestru ELI
  `skrot-urzedowy`     — `KC`, `PPSA`, `RPSW`: skróty z jednostek i powołań
  `skrot-potoczny`     — `k.c.`, `kc`: postać, w jakiej powołuje się sąd
  `tytul-wersalikami`  — `USTAWA-O-PODATKU-OD-TOWAROW-I-USLUG` z powołań

Wejście: `akty-wykaz.jsonl` (155 039), złączenie tekstu z `akty_tekst.py`,
tablica `akty_zrodlo` bazy zastanej i 1 974 postaci oznaczeń z powołań.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import akty_schemat
import akty_wspolne as w

ZLACZENIE_TEKSTU = w.ROBOCZE / "akty-tekst.jsonl"
BRAKI_TEKSTU = w.ROBOCZE / "akty-bez-tekstu.jsonl"
ODPIETE_TEKSTY = w.ROBOCZE / "akty-tekst-odpiete.jsonl"

# Skrót urzędowy złożony z samych wielkich liter da się zapisać potocznie
# z kropkami („KC" → „k.c."). Skróty mieszane (`PrBank`, `UoODO`) potocznej
# postaci nie mają — i nie zmyślamy jej.
RE_SKROT_LITEROWY = re.compile(r"^[A-Z]{1,6}$")
RE_AKT_SKROT = re.compile(rb'"akt_skrot"\s*:\s*"((?:[^"\\]|\\.)*)"')


# ------------------------------------------------------- postaci oznaczeń


def postaci_potoczne(skrot: str) -> list[str]:
    """`KC` → `k.c.`, `kc`. Dwie postaci, bo sądy powołują obie."""
    if not RE_SKROT_LITEROWY.match(skrot):
        return []
    male = skrot.lower()
    return [".".join(male) + ".", male]


def oznaczenia_z_powolan() -> tuple[Counter, int]:
    """Postaci oznaczenia aktu z powołań orzeczenie–przepis (1 974 postaci).

    Czytamy wyrażeniem regularnym po bajtach, a nie parserem JSON: powołań jest
    17 413 384, a potrzebna jest z nich jedna wartość. Parsowanie całości
    kosztowałoby kwadrans, wyrażenie — minutę.
    """
    postacie: Counter = Counter()
    wierszy = 0
    pliki = sorted(w.POWIAZANIA.glob("orzeczenie_przepisy.*.jsonl.zst"))
    for plik in pliki:
        proces = subprocess.Popen(
            ["zstd", "-dcq", str(plik.resolve())], stdout=subprocess.PIPE,
            bufsize=1 << 22,
        )
        assert proces.stdout is not None
        for surowy in proces.stdout:
            wierszy += 1
            dop = RE_AKT_SKROT.search(surowy)
            if dop:
                wartosc = dop.group(1).decode("utf-8", "replace")
                if wartosc and wartosc != "null":
                    postacie[wartosc] += 1
        proces.stdout.close()
        proces.wait()
    return postacie, wierszy


def oznaczenia_z_jednostek() -> Counter:
    """Postaci `akt_skrot` niesione przez jednostki redakcyjne."""
    postacie: Counter = Counter()
    for plik in w.ARTYKULY:
        proces = subprocess.Popen(
            ["zstd", "-dcq", str(Path(plik).resolve())], stdout=subprocess.PIPE,
            bufsize=1 << 22,
        )
        assert proces.stdout is not None
        for surowy in proces.stdout:
            dop = RE_AKT_SKROT.search(surowy)
            if dop:
                postacie[dop.group(1).decode("utf-8", "replace")] += 1
        proces.stdout.close()
        proces.wait()
    return postacie


def rodzaj_oznaczenia(oznaczenie: str) -> str:
    if w.RE_ELI.match(oznaczenie):
        return "adres-rejestru"
    if w.RE_ISAP.match(oznaczenie):
        return "adres-isap"
    if "-" in oznaczenie and oznaczenie == oznaczenie.upper():
        return "tytul-wersalikami"
    return "skrot-urzedowy"


def wersaliki(tekst: str) -> str:
    """Tytuł → postać wersalikowa z myślnikami, jak w powołaniach."""
    bez = tekst
    for para in (("ą", "a"), ("ć", "c"), ("ę", "e"), ("ł", "l"), ("ń", "n"),
                 ("ó", "o"), ("ś", "s"), ("ż", "z"), ("ź", "z")):
        bez = bez.replace(para[0], para[1]).replace(para[0].upper(), para[1].upper())
    bez = re.sub(r"[^A-Za-z0-9]+", "-", bez.upper())
    return bez.strip("-")


# ------------------------------------------------------------- budowa tablic


def zbuduj_oznaczenia(lancuchy: w.Lancuchy, metryka: w.Metryka, kolejka: w.Kolejka):
    """Zwraca listę krotek (oznaczenie, rodzaj, eli aktu, źródło)."""
    skroty = w.wczytaj_skroty()
    z_powolan, powolan = oznaczenia_z_powolan()
    z_jednostek = oznaczenia_z_jednostek()

    # Tytuł wersalikami → akt; potrzebny, gdy powołanie niesie sam tytuł,
    # a tablica skrótów bazy zastanej takiej postaci nie zna.
    po_tytule: dict[str, list[str]] = {}
    for eli, akt in lancuchy.akt.items():
        klucz = wersaliki(akt.get("tytul") or "")
        if klucz:
            po_tytule.setdefault(klucz, []).append(eli)

    def rozwiaz(oznaczenie: str) -> str | None:
        if w.RE_ELI.match(oznaczenie):
            return lancuchy.do_glowy(oznaczenie)
        z_isap = w.eli_z_isap(oznaczenie)
        if z_isap:
            return lancuchy.do_glowy(z_isap)
        if oznaczenie in skroty:
            return lancuchy.do_glowy(skroty[oznaczenie])
        kandydaci = po_tytule.get(oznaczenie)
        if kandydaci and len(kandydaci) == 1:
            return kandydaci[0]
        return None

    wpisy: dict[tuple[str, str], tuple[str, str]] = {}
    licznik: Counter = Counter()

    def dodaj(oznaczenie: str, rodzaj: str, eli: str, zrodlo: str) -> None:
        klucz = (oznaczenie, rodzaj)
        stary = wpisy.get(klucz)
        if stary is None:
            wpisy[klucz] = (eli, zrodlo)
            licznik[rodzaj] += 1
            return
        if stary[0] != eli:
            # Jeden skrót nie może wskazywać dwóch aktów — klucz główny by tego
            # nie przyjął, więc kolizja idzie do kolejki z obiema stronami.
            licznik["kolizja"] += 1
            kolejka.dodaj(
                "akty", "akt_oznaczenie", None, "oznaczenie-wskazuje-dwa-akty",
                {"oznaczenie": oznaczenie, "rodzaj": rodzaj,
                 "akt_przyjety": stary[0], "akt_odrzucony": eli,
                 "zrodlo_przyjete": stary[1], "zrodlo_odrzucone": zrodlo},
            )

    # 1. Adres rejestru — tożsamość każdego aktu.
    for eli in lancuchy.akt:
        dodaj(eli, "adres-rejestru", eli, "wykaz aktów")

    # 2. Adres ISAP z rejestru ELI — postać, w jakiej powołania niosą akt.
    if w.REJESTR_ELI.exists():
        rejestr = json.loads(w.REJESTR_ELI.read_text(encoding="utf-8"))
        for eli_pozycji, pozycja in rejestr.items():
            adres = pozycja.get("address")
            glowa = lancuchy.do_glowy(eli_pozycji)
            if adres and glowa:
                dodaj(adres, "adres-isap", glowa, "rejestr ELI")

    # 3. Skróty z jednostek redakcyjnych i z powołań.
    for postacie, zrodlo in ((z_jednostek, "akt_skrot jednostek"),
                             (z_powolan, "powołania orzeczenie–przepis")):
        for oznaczenie, ile in postacie.items():
            rodzaj = rodzaj_oznaczenia(oznaczenie)
            eli = rozwiaz(oznaczenie)
            if not eli:
                licznik["nierozwiazane"] += 1
                kolejka.dodaj(
                    "akty", "akt_oznaczenie", None, "skrot-bez-aktu",
                    {"oznaczenie": oznaczenie, "rodzaj": rodzaj,
                     "zrodlo": zrodlo, "wystapien": ile},
                )
                continue
            dodaj(oznaczenie, rodzaj, eli, zrodlo)
            if rodzaj == "skrot-urzedowy":
                for potoczne in postaci_potoczne(oznaczenie):
                    dodaj(potoczne, "skrot-potoczny", eli, f"wywiedzione z {oznaczenie}")

    metryka.dane["oznaczenia"] = dict(licznik)
    metryka.dane["powolan_przeczytanych"] = powolan
    metryka.dane["postaci_w_powolaniach"] = len(z_powolan)
    metryka.dane["postaci_w_jednostkach"] = len(z_jednostek)
    return [(o, r, eli, zrodlo) for (o, r), (eli, zrodlo) in wpisy.items()]


def wiersz_aktu(akt: dict, powod_braku: str | None, wady_tekstu: list | None = None) -> tuple:
    """Wiersz `akty.akt`. `wady_tekstu` dokłada wady rozpoznane przy doborze
    tekstu (5.2) do wad z wykazu — zasada projektu: wady się oznacza."""
    wady = list(akt.get("wady") or [])
    for wada in wady_tekstu or []:
        if wada not in wady:
            wady.append(wada)
    return (
        akt["eli"],
        akt.get("publikator"),
        akt.get("rok"),
        akt.get("pozycja"),
        akt.get("adres_publikacyjny"),
        akt.get("tytul") or akt["eli"],
        w.nazwa_potoczna(akt.get("tytul")),
        akt.get("typ"),
        akt.get("status"),
        bool(akt.get("w_mocy")),
        akt.get("data_aktu"),
        akt.get("wejscie_w_zycie"),
        akt.get("wazny_od"),
        akt.get("data_uchylenia"),
        bool(akt.get("czy_nowelizowany")),
        akt.get("aktow_zmieniajacych"),
        akt.get("data_ostatniej_nowelizacji"),
        akt.get("najblizsza_nowelizacja_przyszla"),
        json.dumps(akt.get("pozycje_lancucha") or [], ensure_ascii=False),
        powod_braku,
        wady,
    )


KOLUMNY_AKT = (
    "eli, publikator, rok, pozycja, adres_publikacyjny, tytul, nazwa_potoczna, "
    "typ, status, w_mocy, data_aktu, wejscie_w_zycie, wazny_od, data_uchylenia, "
    "czy_nowelizowany, aktow_zmieniajacych, data_ostatniej_nowelizacji, "
    "najblizsza_nowelizacja_przyszla, pozycje_lancucha, brak_tekstu_powod, wady"
)


def odmow_gdy_ktos_wisi(kursor) -> None:
    """Odmowa `TRUNCATE ... CASCADE`, gdy na aktach wisi już cudza tablica.

    `akty.akt` jest dnem zależności: rozdz. 8 wiąże z nim przepis główny,
    rozdz. 9 — komentarze. `CASCADE` skasowałby ich wiersze bez słowa, więc
    ładowacz woli stanąć i powiedzieć, czyje dane by zniknęły.
    """
    kursor.execute(
        """
        SELECT n.nspname || '.' || c.relname
        FROM pg_constraint co
        JOIN pg_class c ON c.oid = co.conrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        JOIN pg_class cf ON cf.oid = co.confrelid
        JOIN pg_namespace nf ON nf.oid = cf.relnamespace
        WHERE co.contype = 'f' AND nf.nspname = 'akty' AND n.nspname <> 'akty'
        """
    )
    zalezne = [wiersz[0] for wiersz in kursor.fetchall()]
    z_wierszami = []
    for tabela in zalezne:
        kursor.execute(f"SELECT EXISTS (SELECT 1 FROM {tabela} LIMIT 1)")  # noqa: S608
        if kursor.fetchone()[0]:
            z_wierszami.append(tabela)
    if z_wierszami:
        raise RuntimeError(
            "Na schemacie `akty` wiszą cudze tablice z wierszami: "
            + ", ".join(z_wierszami)
            + ". Ponowne wczytanie aktów skasowałoby je kaskadą. "
            "Uzgodnij kolejność z właścicielami tych etapów przed biegiem."
        )


def wstaw(polacz, lancuchy: w.Lancuchy, braki: dict, teksty: dict,
          oznaczenia: list, metryka: w.Metryka, wady_tekstu: dict | None = None) -> None:
    wady_tekstu = wady_tekstu or {}
    with polacz.cursor() as kursor:
        kursor.execute(akty_schemat.DDL)
        odmow_gdy_ktos_wisi(kursor)
        kursor.execute(akty_schemat.TRUNCATE)
        with kursor.copy(
            f"COPY akty.akt ({KOLUMNY_AKT}) FROM STDIN"
        ) as kopia:
            for eli, akt in lancuchy.akt.items():
                kopia.write_row(wiersz_aktu(akt, braki.get(eli), wady_tekstu.get(eli)))
        kursor.execute("SELECT id, eli FROM akty.akt")
        id_po_eli = {eli: nr for nr, eli in kursor.fetchall()}

        with kursor.copy(
            "COPY akty.akt_oznaczenie (oznaczenie, rodzaj, akt_id, zrodlo) FROM STDIN"
        ) as kopia:
            for oznaczenie, rodzaj, eli, zrodlo in oznaczenia:
                if eli in id_po_eli:
                    kopia.write_row((oznaczenie, rodzaj, id_po_eli[eli], zrodlo))

        with kursor.copy(
            "COPY akty.akt_tekst (akt_id, postac, stan_na, tekst, zrodlo_plik, "
            "odpowiada_stanowi_biezacemu, powod_oceny) FROM STDIN"
        ) as kopia:
            for eli, pozycja in teksty.items():
                nr = id_po_eli.get(eli)
                if nr is None:
                    continue
                with open(pozycja["tekst_plik"], encoding="utf-8") as plik:
                    tekst = plik.read()
                kopia.write_row((
                    nr,
                    pozycja["postac"],
                    pozycja.get("stan_na") or None,
                    tekst,
                    pozycja["plik"] or ";".join(pozycja.get("czesci") or []),
                    pozycja["odpowiada_stanowi_biezacemu"],
                    pozycja["powod_oceny"],
                ))
    metryka.dane["wstawiono_aktow"] = len(id_po_eli)


def main() -> None:
    opcje = w.parser(__doc__.splitlines()[0]).parse_args()
    metryka = w.Metryka("akty", "akty_wykaz.py", opcje.tryb)
    w.wymagaj(w.WYKAZ, ZLACZENIE_TEKSTU, BRAKI_TEKSTU)

    polacz = None
    if opcje.tryb == "wstaw":
        polacz = w.polaczenie(opcje.dsn)
        # Reguła 3.4: bieg powtórzony odtwarza stan, nie dokłada. Kolejka
        # ręczna też jest wynikiem biegu, więc własne wpisy idą precz.
        with polacz.cursor() as kursor:
            kursor.execute(
                "DELETE FROM wspolne.kolejka_reczna "
                "WHERE etap = %s AND tabela = %s", (w.ETAP, "akt_oznaczenie"),
            )
    kolejka = w.Kolejka("kolejka-oznaczenia.jsonl", polacz)

    lancuchy = w.Lancuchy.wczytaj()
    metryka.wejscie = len(lancuchy.akt)

    teksty = {r["eli"]: r for r in w.wiersze_jsonl(ZLACZENIE_TEKSTU)}
    braki = {r["eli"]: r["brak_tekstu_powod"] for r in w.wiersze_jsonl(BRAKI_TEKSTU)}
    # Wady rozpoznane przy doborze tekstu (5.2): cudzy tekst odpięty od aktu
    # oraz plik z `eli-T`, który tekstem jednolitym nie jest.
    wady_tekstu: dict[str, list[str]] = {}
    for eli, pozycja in teksty.items():
        if pozycja.get("wady"):
            wady_tekstu.setdefault(eli, []).extend(pozycja["wady"])
    if ODPIETE_TEKSTY.exists():
        for rekord in w.wiersze_jsonl(ODPIETE_TEKSTY):
            wady_tekstu.setdefault(rekord["eli"], []).append(
                rekord.get("wada") or "tekst-cudzy-odpiety"
            )
    metryka.dane["wady_z_doboru_tekstu"] = sum(len(v) for v in wady_tekstu.values())
    oznaczenia = zbuduj_oznaczenia(lancuchy, metryka, kolejka)

    metryka.wyjscie = len(lancuchy.akt)
    metryka.odrzucone = kolejka.razem
    metryka.dane["oznaczen_razem"] = len(oznaczenia)
    metryka.dane["aktow_z_tekstem"] = len(teksty)
    metryka.dane["aktow_bez_tekstu"] = len(braki)
    metryka.dane["nazwa_potoczna_wypelniona"] = sum(
        1 for a in lancuchy.akt.values() if w.nazwa_potoczna(a.get("tytul"))
    )
    metryka.dane["kolejka_reczna"] = dict(kolejka.licznik)

    if polacz is not None:
        wstaw(polacz, lancuchy, braki, teksty, oznaczenia, metryka, wady_tekstu)
        w.zapisz_dziennik_biegow(polacz, metryka)
        polacz.commit()

    # 5.1: liczba aktów = 155 039 minus kolejka (pozycje bez ELI w postaci
    # wymaganej). Wzorzec sprawdzamy tu, a baza dodatkowo więzem CHECK.
    poza_wzorcem = [e for e in lancuchy.akt if not w.RE_ELI.match(e)]
    metryka.sprawdz(
        "każdy akt ma ELI w postaci wymaganej",
        not poza_wzorcem,
        f"poza wzorcem: {len(poza_wzorcem)}",
    )
    metryka.sprawdz(
        "akt ma tekst albo jawny powód braku",
        len(teksty) + len(braki) == len(lancuchy.akt),
        f"{len(teksty)} + {len(braki)} = {len(lancuchy.akt)}",
    )
    slownik = {(o, r): eli for o, r, eli, _ in oznaczenia}
    metryka.sprawdz(
        "skrót k.c. wskazuje Kodeks cywilny",
        slownik.get(("k.c.", "skrot-potoczny")) == "DU/1964/93",
        f"k.c. → {slownik.get(('k.c.', 'skrot-potoczny'))}",
    )
    metryka.sprawdz(
        "jeden skrót wskazuje jeden akt",
        len(slownik) == len(oznaczenia),
        f"{len(oznaczenia)} oznaczeń, {len(slownik)} kluczy",
    )
    kolejka.zamknij()
    w.zakoncz(metryka, "akty-wykaz.json")


if __name__ == "__main__":
    main()
