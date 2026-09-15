"""Rozdz. 6 — wczytanie wykazu orzeczeń v4 z treścią do `orzecznictwo.orzeczenie`.

Wejście kanoniczne: `zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl`
(2 871 304 pozycje). Treść z `korpus/` i z katalogów nowego materiału N12.

Treść waży 45 mld znaków i w pamięci się nie zmieści, więc bieg idzie tak:
wykaz wchodzi do pamięci jako wiersze **bez** treści, każde źródło treści jest
czytane raz, a gotowy wiersz od razu ląduje na wysypie w formacie COPY. Na
końcu wysyp idzie jednym `COPY ... FROM STDIN` do bazy. W trybie `na-sucho`
wysyp jest tylko liczony i nic nie dotyka bazy.

    python3 baza/ladowanie/orzeczenia_wykaz.py --tryb na-sucho
    python3 baza/ladowanie/orzeczenia_wykaz.py --tryb wstaw --dsn ...
"""

from __future__ import annotations

import collections
import concurrent.futures as rownolegle
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import orzeczenia_tresc as tresci  # noqa: E402
from orzeczenia_wspolne import (  # noqa: E402
    KORPUS, NOWY_MATERIAL, WYKAZ_V4, ZRODLO_DATY, Metryka, bieg_koniec,
    bieg_start, kolejka_reczna, parser, polaczenie, poprawna_data,
    schemat_gotowy,
    wczytaj_indeks_sadow, wczytaj_mape_id, wczytaj_wydzialy, wiersze_jsonl,
    wymagaj, zakoncz,
)

ETAP = "orzecznictwo"
SCHEMAT = "orzecznictwo"
TABELA = "orzeczenie"

KOLUMNY = (
    "nr", "sygnatura", "sygnatura_norm", "data_orzeczenia", "data_pewna",
    "data_zrodlo", "organ", "sad_id", "wydzial_id", "galaz", "galaz_zrodlo",
    "rodzaj", "tresc", "znakow_tresci", "zrodlo_pozycji", "wady", "duplikat_do",
)

ZRODLA_PLIKOWE = ("tk-ipo", "tsue-cellar", "etpcz-hudoc", "kio-uzp")


# --- Wysyp w formacie COPY --------------------------------------------------


def _pole(wartosc) -> str:
    """Jedno pole formatu tekstowego COPY. NULL to `\\N`; tabulator, koniec
    wiersza i odwrotny ukośnik muszą być osłonięte, bo inaczej pojedyncze
    orzeczenie z tabulatorem w treści rozjeżdża cały wysyp."""
    if wartosc is None:
        return r"\N"
    if wartosc is True:
        return "t"
    if wartosc is False:
        return "f"
    if isinstance(wartosc, (list, tuple)):
        if not wartosc:
            return "{}"
        srodek = ",".join('"' + str(x).replace("\\", "\\\\").replace('"', '\\"') + '"'
                          for x in wartosc)
        return "{" + srodek + "}"
    tekst = str(wartosc)
    return (tekst.replace("\\", "\\\\").replace("\t", "\\t")
            .replace("\n", "\\n").replace("\r", "\\r"))


class Wysyp:
    """Zbiera gotowe wiersze na dysk, żeby treść nie leżała w pamięci."""

    def __init__(self, sucho: bool, tylko_tresc: bool = False):
        self.sucho = sucho
        self.tylko_tresc = tylko_tresc
        self.wierszy = 0
        self.znakow = 0
        self.wydane: set[int] = set()
        self.plik = None
        if not sucho:
            uchwyt, sciezka = tempfile.mkstemp(prefix="orzeczenie-", suffix=".copy")
            os.close(uchwyt)
            self.sciezka = Path(sciezka)
            self.plik = open(self.sciezka, "w", encoding="utf-8", newline="")

    def wydaj(self, wiersz: dict, tekst: str | None) -> None:
        if wiersz["nr"] in self.wydane:
            return
        self.wydane.add(wiersz["nr"])
        self.wierszy += 1
        if tekst:
            self.znakow += len(tekst)
        if self.plik is None:
            return
        znakow = len(tekst) if tekst else 0
        if self.tylko_tresc:
            if not znakow:
                return
            self.plik.write(
                f"{wiersz['nr']}\t{_pole(tekst)}\t{znakow}\n")
            return
        wiersz = dict(wiersz, tresc=tekst, znakow_tresci=znakow)
        self.plik.write("\t".join(_pole(wiersz[k]) for k in KOLUMNY) + "\n")

    def zamknij(self) -> None:
        if self.plik is not None:
            self.plik.close()


# --- Budowa wiersza (6.1, 6.2) ----------------------------------------------


def zbuduj_wiersz(rekord: dict, indeks_sadow: dict[str, int],
                  wydzialy: dict[tuple[int, str], int],
                  licz: collections.Counter) -> dict:
    wady = list(rekord.get("wady") or [])

    # sąd: najpierw jednostka z wykazu, potem rejestr taksonomii po nazwie
    sad_id = rekord.get("jednostka_id")
    if sad_id is None:
        nazwa = rekord.get("sad")
        if nazwa:
            sad_id = indeks_sadow.get(nazwa)
            if sad_id is not None:
                licz["sad-dopasowany-z-rejestru"] += 1
    if sad_id is None:
        licz["sad-bez-dopasowania"] += 1
        if "sad-bez-dopasowania-do-rejestru" not in wady:
            wady.append("sad-bez-dopasowania-do-rejestru")

    # wydział: wyciąg starej bazy wydziału nie niesie, nowy materiał niekiedy tak
    wydzial_id = None
    nazwa_wydzialu = rekord.get("wydzial")
    if nazwa_wydzialu and sad_id is not None:
        wydzial_id = wydzialy.get((sad_id, nazwa_wydzialu.strip().lower()))
        if wydzial_id is None:
            bez_numeru = nazwa_wydzialu.split(" ", 1)[-1].strip().lower()
            wydzial_id = wydzialy.get((sad_id, bez_numeru))
        licz["wydzial-dopasowany" if wydzial_id else "wydzial-bez-dopasowania"] += 1
    elif nazwa_wydzialu:
        licz["wydzial-bez-sadu"] += 1

    galaz = rekord.get("galaz")
    if galaz is None and "brak-galezi" not in wady:
        wady.append("brak-galezi")

    # Wykaz niesie daty, których w kalendarzu nie ma („2010-09-31"). Kolumna
    # `date` takiej nie przyjmie, a podmiana na sąsiedni dzień byłaby zmyśleniem
    # daty orzeczenia — zostaje NULL z jawną wadą i pozycją w kolejce ręcznej.
    data = rekord.get("data_wyroku")
    if data is None:
        licz["bez-daty"] += 1
    elif not poprawna_data(data):
        licz["data-niepoprawna-kalendarzowo"] += 1
        wady.append("data-niepoprawna-kalendarzowo")
        data = None

    return {
        "nr": rekord["danaco_id"],
        "sygnatura": rekord.get("sygnatura") or None,
        "sygnatura_norm": rekord.get("sygnatura_norm") or None,
        "data_orzeczenia": data,
        "data_pewna": bool(rekord.get("data_pewna")),
        "data_zrodlo": ZRODLO_DATY.get(rekord.get("sposob_odczytu_daty"),
                                       "kolumna-zastana"),
        "organ": rekord.get("organ"),
        "sad_id": sad_id,
        "wydzial_id": wydzial_id,
        "galaz": galaz,
        "galaz_zrodlo": rekord.get("zrodlo_przypisania_galezi"),
        "rodzaj": (rekord.get("rodzaj") or None),
        "tresc": None,
        "znakow_tresci": 0,
        "zrodlo_pozycji": rekord.get("zrodlo_pozycji"),
        "wady": wady,
        "duplikat_do": rekord.get("duplikat_do"),
        "_plik": rekord["plik"],
        "_portal_id": rekord.get("portal_id"),
        "_id_zrodla": rekord.get("id_zrodla"),
    }


def wczytaj_wykaz(indeks_sadow, wydzialy, limit: int = 0):
    licz = collections.Counter()
    wiersze: dict[int, dict] = {}
    for numer, rekord in enumerate(wiersze_jsonl(WYKAZ_V4), 1):
        wiersze[rekord["danaco_id"]] = zbuduj_wiersz(
            rekord, indeks_sadow, wydzialy, licz)
        if limit and numer >= limit:
            break
    return wiersze, licz


# --- Dopinanie treści -------------------------------------------------------


def dopnij_korpus(wiersze, mapa_id, licz, wysyp: Wysyp) -> None:
    for sciezka in sorted(KORPUS.glob("*/*.jsonl.zst")):
        for klucz, tekst, sposob in tresci.pary_z_korpusu(sciezka, mapa_id):
            licz[f"korpus-klucz-{sposob}"] += 1
            if klucz is None:
                continue
            wiersz = wiersze.get(klucz)
            if wiersz is None:
                licz["korpus-tresc-bez-pozycji-w-wykazie"] += 1
                continue
            if not tekst:
                continue
            licz["tresc-z-korpusu"] += 1
            wysyp.wydaj(wiersz, tekst)


def dopnij_portal(wiersze, wg_portal_id, licz, wysyp: Wysyp) -> None:
    for sciezka in sorted(NOWY_MATERIAL["portal-ms-indeks"].glob("*.jsonl")):
        for portal_id, tekst in tresci.pary_z_portalu(sciezka):
            nr = wg_portal_id.get(portal_id)
            if nr is None:
                licz["portal-tresc-bez-pozycji-w-wykazie"] += 1
                continue
            if not tekst:
                licz["portal-bez-tresci"] += 1
                continue
            licz["tresc-z-portalu"] += 1
            wysyp.wydaj(wiersze[nr], tekst)


def dopnij_sn(wiersze, wg_id_zrodla, licz, wysyp: Wysyp) -> None:
    for sciezka in sorted(NOWY_MATERIAL["sn"].glob("*.jsonl")):
        for id_zrodla, tekst in tresci.pary_z_sn(sciezka):
            nr = wg_id_zrodla.get(str(id_zrodla))
            if nr is None:
                licz["sn-bez-dopasowania"] += 1
                continue
            if not tekst:
                licz["sn-bez-tresci"] += 1
                continue
            licz["tresc-z-sn"] += 1
            wysyp.wydaj(wiersze[nr], tekst)


def _jeden_plik(zadanie):
    nr, plik = zadanie
    tekst, powod = tresci.tresc_z_pliku(plik)
    return nr, tekst, powod


def dopnij_plikowe(wiersze, licz, wysyp: Wysyp, probka: int, procesow: int) -> None:
    """TK, TSUE, ETPCz, KIO — jeden plik na orzeczenie. KIO to PDF-y, więc
    rozdzielamy je na procesy; inaczej sam `pdftotext` liczyłby godzinami."""
    zadania = [(nr, w["_plik"]) for nr, w in wiersze.items()
               if w["_plik"].split("/", 1)[0] in ZRODLA_PLIKOWE]
    if probka:
        zadania = zadania[:probka]
    if not zadania:
        return
    with rownolegle.ProcessPoolExecutor(max_workers=procesow) as pula:
        for nr, tekst, powod in pula.map(_jeden_plik, zadania, chunksize=32):
            wiersz = wiersze[nr]
            czlon = wiersz["_plik"].split("/", 1)[0]
            if tekst:
                licz[f"tresc-z-{czlon}"] += 1
                wysyp.wydaj(wiersz, tekst)
            else:
                licz[f"brak-tresci-{czlon}-{powod}"] += 1
                if powod == "brak-u-zrodla" and "brak-u-zrodla" not in wiersz["wady"]:
                    wiersz["wady"].append("brak-u-zrodla")


def wydaj_reszte(wiersze, licz, wysyp: Wysyp) -> None:
    """Pozycje, dla których treści nie ma: `tresc IS NULL` i powód w `wady`."""
    for wiersz in wiersze.values():
        if wiersz["nr"] in wysyp.wydane:
            continue
        licz["bez-tresci"] += 1
        if not any(w in wiersz["wady"] for w in
                   ("brak-u-zrodla", "kadlubek", "brak-tresci",
                    "tresc-jeszcze-niepobrana", "brak-tresci-u-zrodla")):
            wiersz["wady"].append("brak-u-zrodla")
        wysyp.wydaj(wiersz, None)


# --- Wstawienie -------------------------------------------------------------


def wstaw(polacz, wysyp: Wysyp) -> int:
    """`TRUNCATE` tabeli docelowej i `COPY` z wysypu — reguła rozdz. 3.4.

    Klucz obcy `duplikat_do` wskazuje inne orzeczenie z tego samego wsadu,
    więc na czas kopiowania odraczamy więzy; gdyby któryś cel nie wszedł,
    `COMMIT` i tak odmówi.
    """
    if not schemat_gotowy(polacz, SCHEMAT, TABELA):
        raise RuntimeError(
            f"Tabela {SCHEMAT}.{TABELA} jeszcze nie istnieje — etap 3–4 "
            f"(schematy) niegotowy. Patrz dokumentacja/STAN-BUDOWY.md."
        )
    kolumny = ", ".join(KOLUMNY)
    with polacz.cursor() as kursor:
        kursor.execute(f"TRUNCATE {SCHEMAT}.{TABELA} CASCADE")
        kursor.execute("SET CONSTRAINTS ALL DEFERRED")
        with kursor.copy(f"COPY {SCHEMAT}.{TABELA} ({kolumny}) FROM STDIN") as kopia:
            with open(wysyp.sciezka, "rb") as plik:
                while (kawalek := plik.read(1 << 22)):
                    kopia.write(kawalek)
        kursor.execute(f"SELECT count(*) FROM {SCHEMAT}.{TABELA}")
        return kursor.fetchone()[0]


def dograj_tresc(polacz, wysyp: Wysyp) -> int:
    """Dopisanie samej treści do wierszy, które już stoją w bazie.

    Pierwszy bieg wstawia wykaz bez treści (45 mld znaków czyta się dłużej, niż
    trwa termin), potem treść dochodzi tą drogą. `TRUNCATE` tu nie wchodzi w grę:
    skasowałby kaskadą tezy i autotezy przypięte do orzeczeń.
    """
    with polacz.cursor() as kursor:
        kursor.execute(
            "CREATE TEMP TABLE tresc_wsad (nr bigint PRIMARY KEY, "
            "tresc text, znakow integer) ON COMMIT DROP")
        with kursor.copy("COPY tresc_wsad (nr, tresc, znakow) FROM STDIN") as kopia:
            with open(wysyp.sciezka, "rb") as plik:
                while (kawalek := plik.read(1 << 22)):
                    kopia.write(kawalek)
        kursor.execute(
            f"UPDATE {SCHEMAT}.{TABELA} o "
            "   SET tresc = w.tresc, znakow_tresci = w.znakow "
            "  FROM tresc_wsad w "
            " WHERE o.nr = w.nr AND w.znakow > 0")
        return kursor.rowcount


def kolizje_klucza_naturalnego(wiersze) -> list[tuple]:
    """Plan 6.1 chce `UNIQUE (sygnatura_norm, data_orzeczenia, sad_id)` poza
    duplikatami. Zbieramy kolizje, zamiast zakładać więz, który by nie wstał —
    i oddajemy je do kolejki ręcznej z jawnym powodem."""
    wedlug: dict[tuple, list[int]] = collections.defaultdict(list)
    for wiersz in wiersze.values():
        if wiersz["duplikat_do"] is not None:
            continue
        wedlug[(wiersz["sygnatura_norm"], wiersz["data_orzeczenia"],
                wiersz["sad_id"])].append(wiersz["nr"])
    kolizje = []
    for klucz, numery in wedlug.items():
        if len(numery) > 1:
            for nr in numery[1:]:
                kolizje.append((nr, "klucz-naturalny-powtorzony", {
                    "sygnatura_norm": klucz[0], "data_orzeczenia": klucz[1],
                    "sad_id": klucz[2], "pozostale": numery[:1] + numery[1:],
                }))
    return kolizje


def main() -> None:
    arg = parser(__doc__.splitlines()[0])
    arg.add_argument("--bez-tresci", action="store_true",
                     help="pomiń dopinanie treści (szybkie sprawdzenie wykazu)")
    arg.add_argument("--probka-plikowa", type=int, default=0,
                     help="ogranicz źródła plikowe (TK, TSUE, ETPCz, KIO) do N")
    arg.add_argument("--procesow", type=int, default=8,
                     help="procesy do źródeł plikowych (domyślnie 8)")
    arg.add_argument("--tylko-tresc", action="store_true",
                     help="dopisz samą treść do wierszy już wstawionych "
                          "(bez TRUNCATE, bez kasowania tez kaskadą)")
    opcje = arg.parse_args()

    wymagaj(WYKAZ_V4, KORPUS, *NOWY_MATERIAL.values())
    metryka = Metryka(ETAP, "orzeczenia_wykaz.py", opcje.tryb)

    indeks_sadow = wczytaj_indeks_sadow()
    wydzialy = wczytaj_wydzialy()
    mapa_id = wczytaj_mape_id()
    print(f"rejestr sądów: {len(indeks_sadow)}, wydziały: {len(wydzialy)}, "
          f"mapa S3: {len(mapa_id)}", file=sys.stderr, flush=True)

    wiersze, licz = wczytaj_wykaz(indeks_sadow, wydzialy, opcje.probka)
    metryka.wejscie = len(wiersze)
    print(f"wykaz v4: {len(wiersze)} pozycji", file=sys.stderr, flush=True)

    wysyp = Wysyp(sucho=(opcje.tryb == "na-sucho"),
                  tylko_tresc=opcje.tylko_tresc)
    if not opcje.bez_tresci:
        wg_portal_id = {w["_portal_id"]: nr for nr, w in wiersze.items()
                        if w["_portal_id"]}
        wg_id_zrodla = {str(w["_id_zrodla"]): nr for nr, w in wiersze.items()
                        if w["_id_zrodla"] is not None and w["_plik"].startswith("sn/")}
        dopnij_korpus(wiersze, mapa_id, licz, wysyp)
        print(f"korpus: {licz['tresc-z-korpusu']} treści", file=sys.stderr, flush=True)
        dopnij_portal(wiersze, wg_portal_id, licz, wysyp)
        print(f"portal: {licz['tresc-z-portalu']} treści", file=sys.stderr, flush=True)
        dopnij_sn(wiersze, wg_id_zrodla, licz, wysyp)
        dopnij_plikowe(wiersze, licz, wysyp, opcje.probka_plikowa, opcje.procesow)
        print("źródła plikowe gotowe", file=sys.stderr, flush=True)
    if not opcje.tylko_tresc:
        wydaj_reszte(wiersze, licz, wysyp)
    wysyp.zamknij()

    metryka.dane = {
        "z_trescia": len(wiersze) - licz["bez-tresci"],
        "bez_tresci": licz["bez-tresci"],
        "znakow_tresci_lacznie": wysyp.znakow,
        "sad_id_null": sum(1 for w in wiersze.values() if w["sad_id"] is None),
        "wydzial_id_null": sum(1 for w in wiersze.values() if w["wydzial_id"] is None),
        "galaz_null": sum(1 for w in wiersze.values() if w["galaz"] is None),
        "duplikat_do": sum(1 for w in wiersze.values() if w["duplikat_do"]),
        "liczniki": dict(sorted(licz.items())),
    }
    z_trescia = metryka.dane["z_trescia"]

    # --- Sprawdzenia etapu (6.3) ---
    metryka.sprawdz("każde orzeczenie ma numer",
                    all(w["nr"] is not None for w in wiersze.values()),
                    "nr = danaco_id, klucz główny")
    poza = [w["nr"] for w in wiersze.values()
            if not (100001 <= w["nr"] <= 9999999999)]
    metryka.sprawdz("numery z zakresu 100001–9999999999", not poza,
                    f"poza zakresem: {len(poza)}")
    metryka.sprawdz("liczba zgodna z wykazem v4",
                    bool(opcje.probka) or len(wiersze) == 2871304,
                    f"{len(wiersze)} wierszy")
    metryka.sprawdz("każdy wiersz wydany raz", wysyp.wierszy == len(wiersze),
                    f"wydanych {wysyp.wierszy} z {len(wiersze)}")
    if not opcje.bez_tresci and not opcje.probka and not opcje.probka_plikowa:
        metryka.sprawdz("treść nie mniejsza niż próg 6.1", z_trescia >= 2287285,
                        f"z treścią: {z_trescia}, próg: 2 287 285")
    metryka.sprawdz(
        "sądy bez dopasowania policzone do kolejki",
        metryka.dane["sad_id_null"] == licz.get("sad-bez-dopasowania", 0),
        f"{metryka.dane['sad_id_null']} pozycji z sad_id IS NULL",
    )

    kolizje = kolizje_klucza_naturalnego(wiersze)
    bez_sadu = [(w["nr"], "sad-bez-dopasowania-do-rejestru",
                 {"sad": None, "organ": w["organ"], "plik": w["_plik"]})
                for w in wiersze.values() if w["sad_id"] is None]
    zle_daty = [(w["nr"], "data-niepoprawna-kalendarzowo",
                 {"organ": w["organ"], "sygnatura": w["sygnatura"],
                  "plik": w["_plik"]})
                for w in wiersze.values()
                if "data-niepoprawna-kalendarzowo" in w["wady"]]
    metryka.dane["kolizje_klucza_naturalnego"] = len(kolizje)
    metryka.dane["daty_niepoprawne_kalendarzowo"] = len(zle_daty)

    if opcje.tryb == "wstaw":
        polacz = polaczenie(opcje.dsn)
        bieg = bieg_start(polacz, ETAP, "baza/ladowanie/orzeczenia_wykaz.py")
        try:
            metryka.wyjscie = (dograj_tresc(polacz, wysyp)
                               if opcje.tylko_tresc
                               else wstaw(polacz, wysyp))
            do_kolejki = (0 if opcje.tylko_tresc else
                          kolejka_reczna(polacz, ETAP, SCHEMAT, TABELA,
                                         bez_sadu + kolizje + zle_daty))
            metryka.odrzucone = do_kolejki
            if opcje.tylko_tresc:
                metryka.sprawdz("treść dopisana do wierszy z bazy",
                                metryka.wyjscie == wysyp.wierszy,
                                f"{metryka.wyjscie} wierszy z treścią")
            else:
                metryka.sprawdz("wstawiono tyle, ile wejścia",
                                metryka.wyjscie == metryka.wejscie,
                                f"{metryka.wyjscie} wierszy")
            metryka.sprawdz(
                "kolejka ręczna ma wiersz dla każdego sądu bez dopasowania",
                opcje.tylko_tresc
                or do_kolejki == len(bez_sadu) + len(kolizje) + len(zle_daty),
                f"{len(bez_sadu)} sądów bez dopasowania + "
                f"{len(kolizje)} kolizji klucza naturalnego + "
                f"{len(zle_daty)} dat niepoprawnych kalendarzowo",
            )
            bieg_koniec(polacz, bieg, "ok" if metryka.wszystko_ok else "blad",
                        metryka.wejscie, metryka.wyjscie, metryka.odrzucone,
                        metryka.dane)
            polacz.commit()
        except Exception:
            polacz.rollback()
            raise
        finally:
            polacz.close()
        wysyp.sciezka.unlink(missing_ok=True)
    else:
        metryka.wyjscie = wysyp.wierszy
        metryka.odrzucone = len(bez_sadu) + len(kolizje) + len(zle_daty)

    zakoncz(metryka, "orzeczenia-tresc.json" if opcje.tylko_tresc
            else "orzeczenia-wykaz.json")


if __name__ == "__main__":
    main()
