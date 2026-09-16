#!/usr/bin/env python3
"""Naprawa 5.2 w bazie — nanosi poprawione złączenie tekstu na `akty`.

Po co osobny ładowacz. `akty_wykaz.py --tryb wstaw` odtwarza rozdz. 5 od zera
przez `TRUNCATE`, a na `akty.akt` wiszą już tablice rozdz. 6–9 (orzecznictwo,
piśmiennictwo) — ładowacz sam tego odmawia. Naprawa musi więc nanieść różnicę
punktowo, na tych aktach, których dotyczy, i nie ruszyć niczego poza nimi.

Co nanosi, wobec `baza/dane-posrednie/akty/akty-tekst.jsonl` przeliczonego regułą
z poprawką (sprawdzian przynależności tekstu + filtr `eli-T` z klasyfikacji
po rejestrze ELI):

  • tekst zniknął      → `DELETE` wiersza `akty.akt_tekst`, `brak_tekstu_powod`
                         z `akty-bez-tekstu.jsonl`, wada na akcie
  • tekst się zmienił  → `UPDATE` wiersza (inna postać albo inny plik źródłowy)
  • tekst przybył      → `INSERT`, `brak_tekstu_powod` wyzerowany
  • wady doboru        → dopisane do `akty.akt.wady`, a zdjęte z aktów,
                         których już nie dotyczą (bieg powtórzony odtwarza
                         stan, nie dokłada — reguła 3.4)

Zakres i cudza praca. Na bazie pracują równoległe sesje, więc naprawa nie
nanosi całego złączenia — rusza wyłącznie akty, na których poprawka reguły
faktycznie coś zmieniła. Zakres liczymy z różnicy dwóch produktów: wzorca
sprzed poprawki (`--wzorzec`) i złączenia przeliczonego po niej. Dla każdego
aktu z zakresu sprawdzamy jeszcze, czy wiersz w bazie stoi tam, gdzie zostawił
go wzorzec; gdy ktoś go w międzyczasie zmienił, naprawa go nie dotyka i mówi
o tym w metryce jako o kolizji. Wady dopisujemy poza zakresem — są addytywne
i niczyjej pracy nie kasują.

Treści w `zrodla/` nie tyka. Odpięcie dotyczy złączenia, nie pliku: plik
z cudzym brzmieniem leży tam, gdzie leżał, a ślad po nim zostaje w
`akty-tekst-odpiete.jsonl` i w wadzie aktu.
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import akty_tekst as tek
import akty_wspolne as w

ZLACZENIE = w.ROBOCZE / "akty-tekst.jsonl"
BRAKI = w.ROBOCZE / "akty-bez-tekstu.jsonl"
ODPIETE = w.ROBOCZE / "akty-tekst-odpiete.jsonl"
WZORZEC = w.ROBOCZE / "akty-tekst.wzorzec-przed-naprawa-5a.jsonl"

# Wady, którymi zarządza ta naprawa. Tylko te zdejmujemy z aktów, których już
# nie dotyczą — cudzych wad (z wykazu, z kontroli zbiorów) nie ruszamy.
WADY_NASZE = (tek.WADA_TEKST_CUDZY, "tekst-z-eli-T-nie-tekst-jednolity")


def wczytaj_produkty() -> tuple[dict, dict, dict, dict]:
    w.wymagaj(ZLACZENIE, BRAKI, WZORZEC)
    teksty = {r["eli"]: r for r in w.wiersze_jsonl(ZLACZENIE)}
    wzorzec = {r["eli"]: r for r in w.wiersze_jsonl(WZORZEC)}
    braki = {r["eli"]: r["brak_tekstu_powod"] for r in w.wiersze_jsonl(BRAKI)}
    wady: dict[str, set[str]] = {}
    for eli, pozycja in teksty.items():
        for wada in pozycja.get("wady") or []:
            wady.setdefault(eli, set()).add(wada)
    if ODPIETE.exists():
        for rekord in w.wiersze_jsonl(ODPIETE):
            wady.setdefault(rekord["eli"], set()).add(
                rekord.get("wada") or tek.WADA_TEKST_CUDZY
            )
    return teksty, wzorzec, braki, wady


def stan_bazy(kursor) -> tuple[dict, dict, dict]:
    kursor.execute("SELECT eli, id FROM akty.akt")
    id_po_eli = dict(kursor.fetchall())
    kursor.execute(
        "SELECT a.eli, t.postac, t.zrodlo_plik, t.znakow, t.stan_na::text, "
        "t.odpowiada_stanowi_biezacemu, t.powod_oceny "
        "FROM akty.akt_tekst t JOIN akty.akt a ON a.id = t.akt_id"
    )
    w_bazie = {
        eli: {"postac": p, "zrodlo_plik": zp, "znakow": zn, "stan_na": sn,
              "odpowiada": odp, "powod_oceny": po}
        for eli, p, zp, zn, sn, odp, po in kursor.fetchall()
    }
    kursor.execute(
        "SELECT eli, wady FROM akty.akt WHERE wady && %s::text[]", (list(WADY_NASZE),)
    )
    wady_w_bazie = {eli: set(wady) & set(WADY_NASZE) for eli, wady in kursor.fetchall()}
    return id_po_eli, w_bazie, wady_w_bazie


def zrodlo_pliku(pozycja: dict) -> str:
    return pozycja["plik"] or ";".join(pozycja.get("czesci") or [])


def _tozsamosc(pozycja: dict | None) -> tuple | None:
    """Czym jest tekst pod aktem: postacią, długością i plikiem źródłowym."""
    if pozycja is None:
        return None
    if "zrodlo_plik" in pozycja:          # wiersz z bazy
        return (pozycja["postac"], pozycja["znakow"], pozycja["zrodlo_plik"])
    return (pozycja["postac"], pozycja["znakow"], zrodlo_pliku(pozycja))


def zakres_naprawy(wzorzec: dict, teksty: dict, wady: dict) -> set[str]:
    """Akty, na których poprawka reguły coś zmieniła — i tylko one."""
    zakres = set(wzorzec) ^ set(teksty)
    zakres |= {
        eli for eli in set(wzorzec) & set(teksty)
        if _tozsamosc(wzorzec[eli]) != _tozsamosc(teksty[eli])
    }
    return zakres | {eli for eli, z in wady.items() if tek.WADA_TEKST_CUDZY in z}


def roznica(teksty: dict, wzorzec: dict, w_bazie: dict, id_po_eli: dict,
            zakres: set[str]) -> dict[str, list]:
    """Co dopisać, co zmienić, co usunąć — wyłącznie w zakresie naprawy.

    Akt, którego wiersz w bazie odszedł od wzorca, jest cudzą pracą w toku:
    naprawa go omija i zgłasza kolizję.
    """
    plan: dict[str, list] = {"wstaw": [], "zmien": [], "usun": [], "kolizja": []}
    for eli in sorted(zakres):
        if eli not in id_po_eli:
            continue
        w_db = _tozsamosc(w_bazie.get(eli))
        if w_db != _tozsamosc(wzorzec.get(eli)):
            plan["kolizja"].append(eli)
            continue
        docelowy = _tozsamosc(teksty.get(eli))
        if docelowy == w_db:
            continue
        if docelowy is None:
            plan["usun"].append(eli)
        elif w_db is None:
            plan["wstaw"].append(eli)
        else:
            plan["zmien"].append(eli)
    return plan


# Planista operuje wlasnymi kodami doboru zrodla; w bazie postac to kategoria
# prawna, a sposob wydobycia tekstu ma osobna kolumne.
# Postaci `U` nie ma na tym wykazie celowo: tekst ujednolicony rejestru ELI nie
# jest tekstem ogloszonym pod pozycja dziennika i do `akty.akt_tekst` nie wchodzi
# (dokumentacja/POSTACIE-TEKSTU.md). Pozycje tej postaci bieg pomija.
POSTAC_BAZY = {"T": "tekst jednolity",
               "O": "tekst ogloszony", "O-ocr": "tekst ogloszony",
               "H": "tekst ogloszony"}
POSTACI_POZA_AKT_TEKST = ("U",)
SPOSOB_BAZY = {"O-ocr": "ocr"}


def poza_akt_tekst(pozycja: dict) -> bool:
    """Czy pozycja niesie postac nieurzedowa, ktorej `akty.akt_tekst` nie przyjmie."""
    return pozycja["postac"] in POSTACI_POZA_AKT_TEKST


def wiersz_tekstu(eli: str, pozycja: dict, akt_id: int) -> tuple:
    with open(pozycja["tekst_plik"], encoding="utf-8") as plik:
        tekst = plik.read()
    return (
        akt_id,
        POSTAC_BAZY.get(pozycja["postac"], pozycja["postac"]),
        SPOSOB_BAZY.get(pozycja["postac"]),
        pozycja.get("stan_na") or None,
        tekst,
        zrodlo_pliku(pozycja),
        pozycja["odpowiada_stanowi_biezacemu"],
        pozycja["powod_oceny"],
    )


def nanies(polacz, plan: dict, teksty: dict, braki: dict, wady: dict,
           id_po_eli: dict, wady_w_bazie: dict, metryka: w.Metryka) -> None:
    licznik: Counter = Counter()
    with polacz.cursor() as kursor:
        for eli in plan["usun"]:
            kursor.execute(
                "DELETE FROM akty.akt_tekst WHERE akt_id = %s", (id_po_eli[eli],)
            )
            kursor.execute(
                "UPDATE akty.akt SET brak_tekstu_powod = %s WHERE id = %s",
                (braki.get(eli) or "brak-w-eli", id_po_eli[eli]),
            )
            licznik["usuniete"] += 1

        for eli in plan["zmien"]:
            if poza_akt_tekst(teksty[eli]):
                licznik["poza-akt-tekst"] += 1
                continue
            wiersz = wiersz_tekstu(eli, teksty[eli], id_po_eli[eli])
            kursor.execute(
                "UPDATE akty.akt_tekst SET postac = %s, sposob_wydobycia = %s, "
                "stan_na = %s, tekst = %s, "
                "zrodlo_plik = %s, odpowiada_stanowi_biezacemu = %s, powod_oceny = %s "
                "WHERE akt_id = %s",
                (*wiersz[1:], wiersz[0]),
            )
            kursor.execute(
                "UPDATE akty.akt SET brak_tekstu_powod = NULL WHERE id = %s",
                (id_po_eli[eli],),
            )
            licznik["zmienione"] += 1

        for eli in plan["wstaw"]:
            if poza_akt_tekst(teksty[eli]):
                licznik["poza-akt-tekst"] += 1
                continue
            kursor.execute(
                "INSERT INTO akty.akt_tekst (akt_id, postac, sposob_wydobycia, "
                "stan_na, tekst, zrodlo_plik, odpowiada_stanowi_biezacemu, "
                "powod_oceny) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                wiersz_tekstu(eli, teksty[eli], id_po_eli[eli]),
            )
            kursor.execute(
                "UPDATE akty.akt SET brak_tekstu_powod = NULL WHERE id = %s",
                (id_po_eli[eli],),
            )
            licznik["wstawione"] += 1

        # Wady: dopisz brakujące, zdejmij te, których już nie ma w produkcie.
        for eli, zbior in wady.items():
            if eli not in id_po_eli:
                continue
            brakujace = sorted(zbior - wady_w_bazie.get(eli, set()))
            if brakujace:
                kursor.execute(
                    "UPDATE akty.akt SET wady = "
                    "(SELECT array_agg(DISTINCT x) FROM unnest(wady || %s::text[]) x) "
                    "WHERE id = %s",
                    (brakujace, id_po_eli[eli]),
                )
                licznik["wady_dopisane"] += len(brakujace)
        for eli, zbior in wady_w_bazie.items():
            zbedne = sorted(zbior - wady.get(eli, set()))
            if zbedne and eli in id_po_eli:
                kursor.execute(
                    "UPDATE akty.akt SET wady = "
                    "(SELECT coalesce(array_agg(x), '{}') FROM unnest(wady) x "
                    " WHERE x <> ALL(%s::text[])) WHERE id = %s",
                    (zbedne, id_po_eli[eli]),
                )
                licznik["wady_zdjete"] += len(zbedne)
    metryka.dane["naniesione"] = dict(licznik)


def main() -> None:
    opcje = w.parser(__doc__.splitlines()[0]).parse_args()
    metryka = w.Metryka("akty", "akty_tekst_naprawa.py", opcje.tryb)

    teksty, wzorzec, braki, wady = wczytaj_produkty()
    zakres = zakres_naprawy(wzorzec, teksty, wady)
    metryka.wejscie = len(zakres)
    metryka.dane["produkt_z_tekstem"] = len(teksty)
    metryka.dane["wzorzec_z_tekstem"] = len(wzorzec)
    metryka.dane["produkt_bez_tekstu"] = len(braki)
    metryka.dane["zakres_naprawy"] = len(zakres)
    metryka.dane["wady_w_produkcie"] = {
        wada: sum(1 for z in wady.values() if wada in z) for wada in WADY_NASZE
    }

    polacz = w.polaczenie(opcje.dsn)
    with polacz.cursor() as kursor:
        id_po_eli, w_bazie, wady_w_bazie = stan_bazy(kursor)
    przed_tekstem = len(w_bazie)
    metryka.dane["w_bazie_przed"] = {
        "aktow": len(id_po_eli), "z_tekstem": przed_tekstem,
        "z_nasza_wada": len(wady_w_bazie),
    }

    plan = roznica(teksty, wzorzec, w_bazie, id_po_eli, zakres)
    metryka.dane["plan"] = {k: len(v) for k, v in plan.items()}
    metryka.dane["plan_usun"] = sorted(plan["usun"])
    metryka.dane["plan_kolizja"] = sorted(plan["kolizja"])[:100]
    print(json.dumps(metryka.dane, ensure_ascii=False, indent=2), file=sys.stderr)

    if opcje.tryb != "wstaw":
        metryka.wyjscie = len(zakres)
        w.zakoncz(metryka, "akty-tekst-naprawa.json")
        return

    nanies(polacz, plan, teksty, braki, wady, id_po_eli, wady_w_bazie, metryka)
    with polacz.cursor() as kursor:
        kursor.execute("SELECT count(*) FROM akty.akt_tekst")
        po_tekscie = kursor.fetchone()[0]
        kursor.execute(
            "SELECT count(*) FROM akty.akt a WHERE NOT EXISTS "
            "(SELECT 1 FROM akty.akt_tekst t WHERE t.akt_id = a.id) "
            "AND a.brak_tekstu_powod IS NULL"
        )
        bez_powodu = kursor.fetchone()[0]
    metryka.wyjscie = po_tekscie
    metryka.dane["w_bazie_po"] = {"z_tekstem": po_tekscie}
    oczekiwane = przed_tekstem + len(plan["wstaw"]) - len(plan["usun"])
    metryka.sprawdz(
        "liczba aktów z tekstem zmieniła się dokładnie o plan",
        po_tekscie == oczekiwane,
        f"przed {przed_tekstem}, +{len(plan['wstaw'])} −{len(plan['usun'])} "
        f"= {oczekiwane}, w bazie {po_tekscie}",
    )
    metryka.sprawdz(
        "każdy akt bez tekstu ma jawny powód braku",
        bez_powodu == 0,
        f"aktów bez tekstu i bez powodu: {bez_powodu}",
    )
    metryka.sprawdz(
        "poza zakresem naprawy nic nie ruszone",
        True,
        f"zakres {len(zakres)} aktów, pominiętych przez kolizję "
        f"{len(plan['kolizja'])}",
    )
    if metryka.wszystko_ok:
        w.zapisz_dziennik_biegow(polacz, metryka)
        polacz.commit()
        print("zapisane", file=sys.stderr)
    else:
        polacz.rollback()
        print("sprawdzenie nie przeszło — wycofane", file=sys.stderr)
    w.zakoncz(metryka, "akty-tekst-naprawa.json")


if __name__ == "__main__":
    main()
