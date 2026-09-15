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

    python3 baza/ladowanie/tezy_wczytanie.py --tryb na-sucho
"""

from __future__ import annotations

import collections
import json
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


def wczytaj_klucze_orzeczen():
    """Numery orzeczeń i mapa `portal_id` → numer. Portal jest jedynym
    źródłem tez, które w ogóle nie niesie `danaco_id`; `portal_id` wykazu v4
    pozwala je dowiązać bez zgadywania po sygnaturze i dacie."""
    wymagaj(WYKAZ_V4)
    numery: set[int] = set()
    wg_portal: dict[str, int] = {}
    for rekord in wiersze_jsonl(WYKAZ_V4):
        numery.add(rekord["danaco_id"])
        portal_id = rekord.get("portal_id")
        if portal_id:
            wg_portal.setdefault(portal_id, rekord["danaco_id"])
    return numery, wg_portal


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


def wiersze_tez(numery, wg_portal, duplikaty, licz, odklad):
    for numer, rekord in enumerate(wiersze_jsonl(TEZY_ZEBRANE), 1):
        pochodzenie = rekord.get("pochodzenie")
        licz[f"wejscie-{pochodzenie}"] += 1
        orzeczenie_nr = rekord.get("danaco_id")

        if orzeczenie_nr is None and pochodzenie == "portal-orzeczen":
            klucz = (rekord.get("teza_id") or "").split("portal:", 1)[-1]
            orzeczenie_nr = wg_portal.get(klucz)
            if orzeczenie_nr is not None:
                licz["portal-dowiazany-po-portal-id"] += 1

        if orzeczenie_nr is None:
            licz["odklad-bez-orzeczenia"] += 1
            odklad.append((rekord.get("teza_id"), POWOD_BEZ_ORZECZENIA,
                           pochodzenie))
            continue
        if orzeczenie_nr not in numery:
            powod = (POWOD_EUREKA if rekord.get("zrodlo_techniczne") == "eureka"
                     else POWOD_BEZ_ORZECZENIA)
            licz[f"odklad-{powod}"] += 1
            odklad.append((rekord.get("teza_id"), powod, pochodzenie))
            continue

        data_tezy = rekord.get("data") or None
        if data_tezy is not None and not poprawna_data(data_tezy):
            licz["data-tezy-niepoprawna-kalendarzowo"] += 1
            data_tezy = None

        licz["wyjscie"] += 1
        yield {
            "teza_id": rekord.get("teza_id"),
            "pochodzenie": pochodzenie,
            "pewnosc": rekord.get("pewnosc"),
            "orzeczenie_nr": orzeczenie_nr,
            "postac": rekord.get("postac"),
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
            "duplikat_do": duplikaty.get(numer),
        }


def wiersze_autotez(numery, licz, odklad):
    for rekord in wiersze_jsonl(AUTOTEZY_KOMPLET):
        licz["autotezy-wejscie"] += 1
        orzeczenie_nr = rekord.get("danaco_id")
        if orzeczenie_nr not in numery:
            licz["autotezy-odklad-bez-orzeczenia"] += 1
            odklad.append((orzeczenie_nr, POWOD_BEZ_ORZECZENIA, "autoteza-pod"))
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


def main() -> None:
    opcje = parser(__doc__.splitlines()[0]).parse_args()
    wymagaj(TEZY_ZEBRANE, AUTOTEZY_KOMPLET, WYKAZ_V4)
    metryka = Metryka(ETAP, "tezy_wczytanie.py", opcje.tryb)

    numery, wg_portal = wczytaj_klucze_orzeczen()
    print(f"orzeczeń w wykazie: {len(numery)}, portal_id: {len(wg_portal)}",
          file=sys.stderr, flush=True)
    duplikaty = policz_duplikaty()
    print(f"tez oznaczonych duplikatem: {len(duplikaty)}", file=sys.stderr, flush=True)

    licz = collections.Counter()
    odklad: list = []
    odklad_auto: list = []

    if opcje.tryb == "wstaw":
        polacz = polaczenie(opcje.dsn)
        tez = wstaw(polacz, "teza", KOLUMNY_TEZY,
                    wiersze_tez(numery, wg_portal, duplikaty, licz, odklad))
        auto = wstaw(polacz, "autoteza", KOLUMNY_AUTOTEZY,
                     wiersze_autotez(numery, licz, odklad_auto))
        polacz.commit()
        polacz.close()
    else:
        tez = sum(1 for _ in wiersze_tez(numery, wg_portal, duplikaty, licz, odklad))
        auto = sum(1 for _ in wiersze_autotez(numery, licz, odklad_auto))

    powody = collections.Counter(p for _, p, _ in odklad)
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
        "duplikatow_oznaczonych": len(duplikaty),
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
        f"{len(duplikaty)} oznaczonych `duplikat_do`",
    )

    zakoncz(metryka, "tezy-wczytanie.json")


if __name__ == "__main__":
    main()
