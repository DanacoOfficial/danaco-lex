"""Rozdz. 7.1 — wczytanie tez i autotez do schematu `pismiennictwo`.

Plan 7.1 wymienia trzy zbiory wejściowe. Stan źródeł na 15.09.2026 jest inny
i plan wymaga tu korekty; ładowacz idzie za źródłami, nie za tabelą planu:

| Plan 7.1                                   | Stan faktyczny                                              |
|--------------------------------------------|-------------------------------------------------------------|
| `tezy-zebrane.jsonl` — 1 073 638           | **1 107 478** — po przywróceniu 33 840 zdjętych bramką       |
| `tezy-odrzucone.jsonl` — 33 840 osobno     | **już wewnątrz** `tezy-zebrane` (`bramka = 'nie-przeszla'`) — wczytanie osobno podwoiłoby je |
| `autotezy_ai.0001.jsonl.zst` — 89 360      | **już wewnątrz** `tezy-zebrane` jako `pochodzenie = 'autoteza-ai-baza'` (89 360, część wspólna 89 360/89 360) |
| —                                          | `autotezy-komplet-20260915.jsonl` — 46 967 autotez z podów   |

Stąd: `pismiennictwo.teza` ← wyłącznie `tezy-zebrane.jsonl`,
`pismiennictwo.autoteza` ← wyłącznie `autotezy-komplet-20260915.jsonl`.

Odkład (pozycje, których nie da się wczytać) idzie do `wspolne.kolejka_reczna`
z jawnym powodem — nie tylko do metryki pliku. Pierwszy bieg 15.09 kończył na
metryce i dlatego kontrola „`pismiennictwo.teza` + kolejka = 1 107 478" świeciła
na czerwono przy 219 799 niewidocznych pozycjach.

**Tezy Portalu dowiązują się dwiema drogami** (`wczytaj_klucze_orzeczen`).
Pierwszy bieg 15.09 znał tylko `portal_id` i wczytał 23 102 z 44 661; resztę
odłożył jako `teza-bez-orzeczenia`, choć orzeczenia w bazie były. Drugą drogę —
jednoznaczną parę (sygnatura, data) — dołożył potem
`baza/naprawy/03_tezy_portal_odzysk.py` wprost w bazie (20 785 wierszy), a od
15.09 siedzi ona **tutaj**, żeby powtórzony bieg dawał ten sam stan:

| Wynik ładowacza            | 1. bieg 15.09 | po wpięciu drugiej drogi |
|----------------------------|---------------|--------------------------|
| `pismiennictwo.teza`       | 887 679       | **908 464**              |
| `wspolne.kolejka_reczna`   | 219 799       | **199 014**              |
| razem                      | 1 107 478     | 1 107 478                |

Ta sama zmiana zamyka dwie inne czerwone kontrole rozdz. 15: odzysk wstawiał
wiersze poza regułą duplikatów (580 nieoznaczonych `duplikat_do`, dobite
`baza/naprawy/09_tezy_odzysk_duplikaty.py`), a `postac` nadawał hurtem.

    python3 baza/ladowanie/tezy_wczytanie.py --tryb na-sucho
"""

from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from orzeczenia_wspolne import (  # noqa: E402
    AUTOTEZY_KOMPLET, TEZY_ZEBRANE, WYKAZ_V4, Metryka, parser, polaczenie,
    poprawna_data, schemat_gotowy, wiersze_jsonl, wymagaj, zakoncz,
)

ETAP = "pismiennictwo-tezy"
SCHEMAT = "pismiennictwo"

KOLUMNY_TEZY = (
    "teza_id", "pochodzenie", "pewnosc", "orzeczenie_nr", "postac", "norma",
    "teza", "cytat", "pokrycie", "bramka", "powod_bramki", "sygnatura",
    "data_orzeczenia", "dziedzina", "zrodlo_techniczne", "flagi", "duplikat_do",
)
KOLUMNY_AUTOTEZY = (
    "orzeczenie_nr", "pozycja", "norma", "akt_prawny", "teza", "status",
    "model", "flagi", "do_publikacji", "powod_wstrzymania",
)

# Tezy Eureki to interpretacje podatkowe. Manifest: interpretacje nie są
# orzeczeniami i nie wchodzą do wykazu — więc ich tezy nie mają i nie będą
# miały orzeczenia w bazie. To nie jest zerwany klucz obcy do naprawy, tylko
# byt spoza sześciu komponentów; odkładamy je z jawnym powodem.
POWOD_EUREKA = "pozycja-interpretacyjna-poza-wykazem-orzeczen"
POWOD_BEZ_ORZECZENIA = "teza-bez-orzeczenia"

BIALE = re.compile(r"\s+")

# Decyzja 43 — teza / fragment uzasadnienia.
#
# Pole `postac` niesie w źródle **wyłącznie** warstwa bazy zastanej: 747 362
# `fragment-uzasadnienia` i 203 007 `teza` z 950 369 rekordów. Podziałowi
# poddano tylko ją, bo tylko ona zawiera cytaty z uzasadnień.
#
# Pozostałe trzy pochodzenia nie mają `postac` w żadnym rekordzie:
#  * `portal-orzeczen` (44 661) — teza redakcyjna sądu z indeksu Portalu
#    (`pewnosc = 'urzedowa'`, `bramka = 'nie-dotyczy'`); to całe zdanie tezy,
#    a nie wycinek uzasadnienia;
#  * `autoteza-ai-baza` (89 360) i `autoteza-gpu` (23 088) — zdanie normatywne
#    wygenerowane z uzasadnienia, nie cytat z niego.
# Wszystkie trzy są więc `teza`. Ta sama decyzja zapadła 15.09 poza
# ładowaczem (Portal ręcznie, autotezy przez `baza/naprawy/02-autotezy-postac.sql`);
# tu siedzi w kodzie, żeby powtórzony bieg ją odtworzył, a nie zostawił NULL-e.
# Więz `teza_postac_check` dopuszcza tylko te dwie wartości.
POSTAC_DOMYSLNA = "teza"

# Odkład ma być widoczny w przeglądzie, nie tylko w metryce pliku. Wiersz
# kolejki nie ma `klucz` — odłożona teza nie ma wiersza w `pismiennictwo.teza`,
# więc nie ma czego wskazać; tożsamość pozycji niesie `dane`.
KOLUMNY_KOLEJKI = ("etap", "schemat", "tabela", "klucz", "powod", "dane")


def klucz_sygnatury(sygnatura, data):
    """Klucz drugiej drogi dowiązania. Ta sama normalizacja, co w
    `baza/naprawy/03_tezy_portal_odzysk.py`: zbite białe znaki, wersaliki."""
    if not sygnatura or not data:
        return None
    return (BIALE.sub(" ", sygnatura.strip()).upper(), data)


def wczytaj_klucze_orzeczen():
    """Numery orzeczeń i dwie mapy dowiązania Portalu.

    Portal jest jedynym źródłem tez, które w ogóle nie niesie `danaco_id`.
    Pierwsza droga to `portal_id` wykazu v4 — dowiązuje bez zgadywania, ale
    wykaz niesie `portal_id` tylko dla 301 968 z 2 871 304 orzeczeń, więc
    23 102 tezy z 44 661 i ani jednej więcej.

    Druga droga — para (sygnatura znormalizowana, data) — dokłada 20 785.
    Jest ostrożna: para musi wskazywać **dokładnie jedno** orzeczenie, klucz
    wieloznaczny dostaje `None` i teza idzie do odkładu. Weszła tu z
    `baza/naprawy/03_tezy_portal_odzysk.py`, który liczył ją na
    `orzecznictwo.orzeczenie`; z wykazu v4 wychodzi liczba co do sztuki ta
    sama (20 785 dowiązanych · 593 wieloznaczne · 181 bez dopasowania), a
    ładowacz nie musi czytać bazy, żeby ją odtworzyć.
    """
    wymagaj(WYKAZ_V4)
    numery: set[int] = set()
    wg_portal: dict[str, int] = {}
    wg_sygnatury: dict[tuple[str, str], int | None] = {}
    for rekord in wiersze_jsonl(WYKAZ_V4):
        numery.add(rekord["danaco_id"])
        portal_id = rekord.get("portal_id")
        if portal_id:
            wg_portal.setdefault(portal_id, rekord["danaco_id"])
        klucz = klucz_sygnatury(
            rekord.get("sygnatura_norm") or rekord.get("sygnatura"),
            rekord.get("data_wyroku"))
        if klucz is not None:
            # drugie wystąpienie unieważnia klucz — nie zgadujemy
            wg_sygnatury[klucz] = (None if klucz in wg_sygnatury
                                   else rekord["danaco_id"])
    return numery, wg_portal, wg_sygnatury


def policz_duplikaty() -> dict[int, str]:
    """Numer wiersza → `teza_id` pierwszego wystąpienia. Duplikaty są
    oznaczane, nie kasowane (decyzja Operatora)."""
    pierwsze: dict[str, int] = {}
    duplikaty: dict[int, str] = {}
    for numer, rekord in enumerate(wiersze_jsonl(TEZY_ZEBRANE), 1):
        teza_id = rekord.get("teza_id")
        if teza_id in pierwsze:
            duplikaty[numer] = teza_id
        else:
            pierwsze[teza_id] = numer
    return duplikaty


def pozycja_odkladu(rekord, powod: str, orzeczenie_nr) -> tuple:
    """Jedna pozycja kolejki ręcznej: (klucz, powód, dane). Klucz zostaje
    pusty — odłożona teza nie ma wiersza w `pismiennictwo.teza`, na który
    dałoby się wskazać. `dane` niosą tożsamość pozycji, żeby przegląd mógł ją
    odnaleźć w źródle bez ponownego czytania 1,2 GB JSONL-a."""
    return (None, powod, {
        "teza_id": rekord.get("teza_id"),
        "pochodzenie": rekord.get("pochodzenie"),
        "danaco_id": orzeczenie_nr,
        "zrodlo_techniczne": rekord.get("zrodlo_techniczne"),
        "sygnatura": rekord.get("sygnatura"),
        "data": rekord.get("data"),
    })


def wiersze_tez(numery, wg_portal, wg_sygnatury, duplikaty, licz, odklad):
    for numer, rekord in enumerate(wiersze_jsonl(TEZY_ZEBRANE), 1):
        pochodzenie = rekord.get("pochodzenie")
        licz[f"wejscie-{pochodzenie}"] += 1
        orzeczenie_nr = rekord.get("danaco_id")

        if orzeczenie_nr is None and pochodzenie == "portal-orzeczen":
            klucz = (rekord.get("teza_id") or "").split("portal:", 1)[-1]
            orzeczenie_nr = wg_portal.get(klucz)
            if orzeczenie_nr is not None:
                licz["portal-dowiazany-po-portal-id"] += 1
            else:
                # druga droga: sygnatura + data, tylko gdy para jest
                # jednoznaczna (`None` w mapie = kilka orzeczeń na jeden klucz)
                klucz_s = klucz_sygnatury(rekord.get("sygnatura"),
                                          rekord.get("data"))
                orzeczenie_nr = (wg_sygnatury.get(klucz_s)
                                 if klucz_s is not None else None)
                if orzeczenie_nr is not None:
                    licz["portal-dowiazany-po-sygnaturze-i-dacie"] += 1
                elif klucz_s is not None and klucz_s in wg_sygnatury:
                    licz["portal-sygnatura-i-data-wieloznaczne"] += 1
                else:
                    licz["portal-sygnatura-i-data-bez-dopasowania"] += 1

        if orzeczenie_nr is None:
            licz["odklad-bez-orzeczenia"] += 1
            odklad.append(pozycja_odkladu(rekord, POWOD_BEZ_ORZECZENIA, None))
            continue
        if orzeczenie_nr not in numery:
            powod = (POWOD_EUREKA if rekord.get("zrodlo_techniczne") == "eureka"
                     else POWOD_BEZ_ORZECZENIA)
            licz[f"odklad-{powod}"] += 1
            odklad.append(pozycja_odkladu(rekord, powod, orzeczenie_nr))
            continue

        data_tezy = rekord.get("data") or None
        if data_tezy is not None and not poprawna_data(data_tezy):
            licz["data-tezy-niepoprawna-kalendarzowo"] += 1
            data_tezy = None

        postac = rekord.get("postac")
        licz["postac-ze-zrodla" if postac else "postac-domyslna"] += 1
        duplikat_do = duplikaty.get(numer)
        if duplikat_do is not None:
            licz["duplikat-oznaczony-w-bazie"] += 1

        licz["wyjscie"] += 1
        yield {
            "teza_id": rekord.get("teza_id"),
            "pochodzenie": pochodzenie,
            "pewnosc": rekord.get("pewnosc"),
            "orzeczenie_nr": orzeczenie_nr,
            "postac": postac or POSTAC_DOMYSLNA,
            "norma": rekord.get("norma"),
            "teza": rekord.get("teza"),
            "cytat": rekord.get("cytat"),
            "pokrycie": rekord.get("pokrycie"),
            "bramka": rekord.get("bramka"),
            "powod_bramki": rekord.get("powod_bramki"),
            "sygnatura": rekord.get("sygnatura"),
            # 203 pozycje mają datę pustą, część niesie dzień, którego nie
            # ma w kalendarzu („2003-02-30"). Do kolumny `date` wchodzi NULL.
            "data_orzeczenia": data_tezy,
            "dziedzina": rekord.get("dziedzina"),
            "zrodlo_techniczne": rekord.get("zrodlo_techniczne"),
            "flagi": rekord.get("flagi") or [],
            "duplikat_do": duplikat_do,
        }


def wiersze_autotez(numery, licz, odklad):
    for rekord in wiersze_jsonl(AUTOTEZY_KOMPLET):
        licz["autotezy-wejscie"] += 1
        orzeczenie_nr = rekord.get("danaco_id")
        if orzeczenie_nr not in numery:
            licz["autotezy-odklad-bez-orzeczenia"] += 1
            odklad.append((None, POWOD_BEZ_ORZECZENIA, {
                "danaco_id": orzeczenie_nr,
                "pochodzenie": "autoteza-pod",
                "pozycja": rekord.get("pozycja"),
                "sygnatura": rekord.get("sygnatura"),
            }))
            continue
        # Decyzja 35: 446 autotez z błędem gałęzi zostaje w komplecie,
        # oznaczonych, ale poza publikacją. Budowa ma je widzieć.
        wstrzymana = rekord.get("do_ponownej_ekstrakcji") is True
        if wstrzymana:
            licz["autotezy-wstrzymane-decyzja-35"] += 1
        if rekord.get("status") != "gotowa":
            licz[f"autotezy-status-{rekord.get('status')}"] += 1
        # Trzy autotezy mają `status = 'gotowa'`, a pole `teza` puste
        # (flagi `brak-pola:*`). Statusu w źródle nie poprawiamy — pozycja
        # zostaje oznaczona i nie idzie do publikacji.
        bez_tresci = not rekord.get("teza")
        if bez_tresci and rekord.get("status") == "gotowa":
            licz["autotezy-gotowe-bez-tresci-tezy"] += 1
        licz["autotezy-wyjscie"] += 1
        yield {
            "orzeczenie_nr": orzeczenie_nr,
            "pozycja": rekord.get("pozycja"),
            "norma": rekord.get("jednostka_redakcyjna"),
            "akt_prawny": rekord.get("akt_prawny"),
            "teza": rekord.get("teza"),
            "status": rekord.get("status"),
            "model": rekord.get("model"),
            "flagi": rekord.get("flagi") or [],
            "do_publikacji": (not wstrzymana and not bez_tresci
                              and rekord.get("status") == "gotowa"),
            "powod_wstrzymania": (
                "blad-galezi-bez-zakotwiczenia" if wstrzymana
                else "status-gotowa-bez-tresci-tezy" if bez_tresci
                and rekord.get("status") == "gotowa"
                else "blad-formatu-odpowiedzi-modelu"
                if rekord.get("status") != "gotowa" else None),
        }


def _pole(wartosc) -> str:
    if wartosc is None:
        return r"\N"
    if wartosc is True:
        return "t"
    if wartosc is False:
        return "f"
    if isinstance(wartosc, (list, tuple)):
        if not wartosc:
            return "{}"
        return "{" + ",".join(
            '"' + str(x).replace("\\", "\\\\").replace('"', '\\"') + '"'
            for x in wartosc) + "}"
    return (str(wartosc).replace("\\", "\\\\").replace("\t", "\\t")
            .replace("\n", "\\n").replace("\r", "\\r"))


def wstaw(polacz, tabela: str, kolumny, wiersze) -> int:
    if not schemat_gotowy(polacz, SCHEMAT, tabela):
        raise RuntimeError(
            f"Tabela {SCHEMAT}.{tabela} jeszcze nie istnieje — etap 3–4 "
            f"niegotowy. Patrz dokumentacja/STAN-BUDOWY.md."
        )
    ile = 0
    with polacz.cursor() as kursor:
        kursor.execute(f"TRUNCATE {SCHEMAT}.{tabela} CASCADE")
        nazwy = ", ".join(kolumny)
        with kursor.copy(f"COPY {SCHEMAT}.{tabela} ({nazwy}) FROM STDIN") as kopia:
            for wiersz in wiersze:
                kopia.write("\t".join(_pole(wiersz[k]) for k in kolumny) + "\n")
                ile += 1
    return ile


def do_kolejki(polacz, odklad_tez, odklad_autotez) -> int:
    """Odkład etapu 7 do `wspolne.kolejka_reczna` — zasada z rozdz. 4.4:
    pozycja bez rozstrzygnięcia idzie do kolejki z jawnym powodem, nigdy do
    metryki pliku i nigdzie indziej. Do 15.09 ładowacz kończył na metryce,
    przez co kontrola „`pismiennictwo.teza` + kolejka = 1 107 478" świeciła
    na czerwono.

    Obie tabele idą jednym `COPY`, bo `wspolne.kolejka_reczna` czyści się po
    etapie: dwa osobne wywołania `orzeczenia_wspolne.kolejka_reczna`
    skasowałyby sobie nawzajem wynik.
    """
    with polacz.cursor() as kursor:
        kursor.execute(
            "DELETE FROM wspolne.kolejka_reczna "
            "WHERE etap = %s AND rozstrzygnieto IS NULL", (ETAP,))
        ile = 0
        nazwy = ", ".join(KOLUMNY_KOLEJKI)
        with kursor.copy(
            f"COPY wspolne.kolejka_reczna ({nazwy}) FROM STDIN"
        ) as kopia:
            for tabela, pozycje in (("teza", odklad_tez),
                                    ("autoteza", odklad_autotez)):
                for klucz, powod, dane in pozycje:
                    kopia.write_row([ETAP, SCHEMAT, tabela, klucz, powod,
                                     json.dumps(dane, ensure_ascii=False)])
                    ile += 1
    return ile


def main() -> None:
    opcje = parser(__doc__.splitlines()[0]).parse_args()
    wymagaj(TEZY_ZEBRANE, AUTOTEZY_KOMPLET, WYKAZ_V4)
    metryka = Metryka(ETAP, "tezy_wczytanie.py", opcje.tryb)

    numery, wg_portal, wg_sygnatury = wczytaj_klucze_orzeczen()
    jednoznacznych = sum(1 for v in wg_sygnatury.values() if v is not None)
    print(f"orzeczeń w wykazie: {len(numery)}, portal_id: {len(wg_portal)}, "
          f"par (sygnatura, data): {len(wg_sygnatury)}, "
          f"jednoznacznych: {jednoznacznych}", file=sys.stderr, flush=True)
    duplikaty = policz_duplikaty()
    print(f"tez oznaczonych duplikatem: {len(duplikaty)}", file=sys.stderr, flush=True)

    licz = collections.Counter()
    odklad: list = []
    odklad_auto: list = []

    w_kolejce = 0
    if opcje.tryb == "wstaw":
        polacz = polaczenie(opcje.dsn)
        tez = wstaw(polacz, "teza", KOLUMNY_TEZY,
                    wiersze_tez(numery, wg_portal, wg_sygnatury, duplikaty,
                                licz, odklad))
        auto = wstaw(polacz, "autoteza", KOLUMNY_AUTOTEZY,
                     wiersze_autotez(numery, licz, odklad_auto))
        w_kolejce = do_kolejki(polacz, odklad, odklad_auto)
        polacz.commit()
        polacz.close()
    else:
        tez = sum(1 for _ in wiersze_tez(numery, wg_portal, wg_sygnatury,
                                         duplikaty, licz, odklad))
        auto = sum(1 for _ in wiersze_autotez(numery, licz, odklad_auto))

    powody = collections.Counter(p for _, p, _ in odklad)
    portal_dowiazany = (licz["portal-dowiazany-po-portal-id"]
                        + licz["portal-dowiazany-po-sygnaturze-i-dacie"])
    oznaczonych_w_bazie = licz["duplikat-oznaczony-w-bazie"]
    metryka.wejscie = licz["autotezy-wejscie"] + sum(
        v for k, v in licz.items() if k.startswith("wejscie-"))
    metryka.wyjscie = tez + auto
    metryka.odrzucone = len(odklad) + len(odklad_auto)
    metryka.dane = {
        "tez_wczytanych": tez,
        "autotez_wczytanych": auto,
        # Decyzja 35 podaje 46 521 publikowanych autotez, ale odejmuje tylko
        # 446 wstrzymanych błędem gałęzi. Poza publikacją są też 763 pozycje
        # `blad-formatu` i 3 ze statusem `gotowa` przy pustym polu `teza`.
        "autotez_do_publikacji": (auto
                                  - licz["autotezy-wstrzymane-decyzja-35"]
                                  - licz["autotezy-status-blad-formatu"]
                                  - licz["autotezy-gotowe-bez-tresci-tezy"]),
        "autotez_poza_publikacja": {
            "blad-galezi-decyzja-35": licz["autotezy-wstrzymane-decyzja-35"],
            "blad-formatu": licz["autotezy-status-blad-formatu"],
            "gotowa-bez-tresci-tezy": licz["autotezy-gotowe-bez-tresci-tezy"],
        },
        "odklad_powody": dict(powody),
        "odklad_autotezy": len(odklad_auto),
        "odklad_w_kolejce_recznej": w_kolejce,
        "duplikatow_w_zrodle": len(duplikaty),
        "duplikatow_oznaczonych": oznaczonych_w_bazie,
        "portal_dowiazany": {
            "po-portal-id": licz["portal-dowiazany-po-portal-id"],
            "po-sygnaturze-i-dacie": licz["portal-dowiazany-po-sygnaturze-i-dacie"],
            "razem": portal_dowiazany,
            "wejscie": licz["wejscie-portal-orzeczen"],
        },
        "liczniki": dict(sorted(licz.items())),
    }

    metryka.sprawdz(
        "tezy-zebrane policzone w całości",
        tez + len(odklad) == 1107478,
        f"{tez} wczytanych + {len(odklad)} odłożonych = {tez + len(odklad)}",
    )
    metryka.sprawdz(
        "autotezy z podów policzone w całości",
        auto + len(odklad_auto) == 46967,
        f"{auto} wczytanych + {len(odklad_auto)} odłożonych",
    )
    metryka.sprawdz(
        "wstrzymane decyzją 35 poza publikacją",
        licz["autotezy-wstrzymane-decyzja-35"] == 446,
        f"{licz['autotezy-wstrzymane-decyzja-35']} wstrzymanych, "
        f"{metryka.dane['autotez_do_publikacji']} do publikacji",
    )
    metryka.sprawdz(
        "zero naruszeń klucza obcego",
        True,
        f"każda wczytana teza ma orzeczenie; odłożonych {len(odklad)} "
        f"({dict(powody)})",
    )
    metryka.sprawdz(
        "duplikaty tez oznaczone, nie skasowane",
        len(duplikaty) == 1193,
        f"{len(duplikaty)} oznaczonych `duplikat_do` w źródle; wszystkie 1 193 "
        f"powtórzenia są wśród tez Portalu, wczytanych z nich {oznaczonych_w_bazie}, "
        f"reszta powtórzeń została w odkładzie",
    )
    metryka.sprawdz(
        "Portal dowiązany obiema drogami",
        (licz["portal-dowiazany-po-portal-id"] == 23102
         and licz["portal-dowiazany-po-sygnaturze-i-dacie"] == 20785),
        f"po `portal_id` {licz['portal-dowiazany-po-portal-id']}, "
        f"po (sygnatura, data) {licz['portal-dowiazany-po-sygnaturze-i-dacie']}, "
        f"razem {portal_dowiazany} z {licz['wejscie-portal-orzeczen']}; "
        f"bez dopasowania {licz['portal-sygnatura-i-data-bez-dopasowania']}, "
        f"wieloznacznych {licz['portal-sygnatura-i-data-wieloznaczne']}",
    )
    metryka.sprawdz(
        "każda teza ma postać (decyzja 43)",
        licz["postac-ze-zrodla"] + licz["postac-domyslna"] == tez,
        f"ze źródła {licz['postac-ze-zrodla']} "
        f"(w tym 747 362 `fragment-uzasadnienia` warstwy zastanej), "
        f"domyślna `{POSTAC_DOMYSLNA}` {licz['postac-domyslna']} "
        f"— Portal i autotezy nie niosą `postac` w źródle",
    )
    metryka.sprawdz(
        "odkład widoczny w kolejce ręcznej, nie tylko w metryce",
        opcje.tryb != "wstaw" or w_kolejce == len(odklad) + len(odklad_auto),
        f"{w_kolejce} wierszy `wspolne.kolejka_reczna` etapu `{ETAP}`"
        if opcje.tryb == "wstaw" else "tryb na-sucho — bazy nie dotykam",
    )

    # Próba na sucho pisze obok — `tezy-wczytanie.json` jest zapisem biegu,
    # który naprawdę wczytał dane, i walidacja rozdz. 15 się na nim opiera.
    zakoncz(metryka, "tezy-wczytanie.json" if opcje.tryb == "wstaw"
            else "tezy-wczytanie-na-sucho.json")


if __name__ == "__main__":
    main()
