#!/usr/bin/env python3
"""Odzysk jednostek zgubionych przez deduplikację etykiet v2.

Co się stało
------------
`buduj_etykiety_v2.py` grupuje wpisy po **treści etykiety** (`etykieta.lower()`)
i z każdej grupy zostawia jeden wpis — ten o najkrótszym `akt_skrot`. Klucz jest
dobry na to, po co go wprowadzono (ten sam akt zapisany dwoma skrótami), ale
zderza też jednostki **dwóch różnych aktów**, bo:

1. `nazwa_aktu()` zdejmuje formułę identyfikacyjną („Rozporządzenie Ministra
   Sprawiedliwości z dnia 21 maja 2025 r.”), a data jest jedyną rzeczą, która
   odróżnia kolejne wydania rozporządzenia o tej samej nazwie „w sprawie …”;
2. nowe wydanie przepisuje treść jednostki słowo w słowo, więc człon 3 też jest
   identyczny, a człon 1 to po prostu „§ 1”.

W v1 kolizji nie było, bo v1 rozwiązywał nazwę aktu wyłącznie przez
`skrot-eli.json` i adres `DU/…` wprost — zapisy w rodzaju `DU2026.519` nie
dostawały nazwy i wypadały jako `bez_nazwy_aktu`. v2 dołożył `akty_zrodlo`,
nowsze wydanie **dostało** etykietę, zderzyło się ze starszym i wygrało
dedup, bo jego skrót jest o znak krótszy (`DU2026.519` vs `DU/2025/668`).
Kryterium „krótszy skrót” jest przypadkowe — rozstrzyga zapis, nie treść.

Czego **nie** wolno odzyskać
----------------------------
Nie każda grupa o dwóch różnych `eli` to dwa różne akty. Skrót `PRAWO-BANKOWE`
rozwiązuje się przez `akty_zrodlo` na **uchyloną** ustawę z 1975 r.
(`DU/1975/108`), choć jednostki pod tym skrótem to Prawo bankowe z 1997 r.
(`DU/1997/939`, w kolekcji pod skrótem `PrBank`) — widać to po art. 4a
„Decyzje Komisji Nadzoru Finansowego”, bo KNF powstała w 2006 r.
`popraw_imiennika` tego nie naprawiła, bo wymaga **dokładnie jednego** aktu
w mocy o tej nazwie, a rejestr trzyma jako obowiązujące dwa: `DU/1989/21`
i `DU/1997/939`. To ten sam przepis pod dwoma zapisami skrótu — czyli dokładnie
to, po co dedup wprowadzono. 453 takie wpisy zostają usunięte.

Odzyskuje się więc tylko wpis, którego `akt_skrot` **sam wskazuje akt**: adres
publikacyjny (`DU/2025/668`, `DU2026.721`) albo wersalik z datą aktu
(`USTAWA-Z-DNIA-23-LISTOPADA-2002-R-O-SADZIE-NAJWYZSZYM-A56`). Skrót będący samą
nazwą (`PRAWO-BANKOWE`, `PrBank`) nie rozstrzyga, o które wydanie chodzi.

Naprawa
-------
Dedup zostaje, ale grupuje się **w obrębie jednego aktu**: z grupy o tej samej
etykiecie zostaje po jednym wpisie na każde odrębne `eli` — o ile skrót tego
wpisu wskazuje akt. Odzyskanym wpisom dokłada się numer aktu jako osobny człon,
żeby etykieta była rozróżnialna także dla czytelnika i dla wektora:

    § 1 · DU/2025/668 · wynagrodzenia zasadniczego asystentów … · Rozporządzenie określa …

Nic nie nadpisuje. Pisze plik dopełniający obok:
`etykiety-przepisy-v2-uzupelnienie.jsonl` + `METRYKA-uzupelnienie-v2.json`.

    python3 katalogowanie/odzyskaj_etykiety_v2.py
"""
from __future__ import annotations

import collections
import glob
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from buduj_etykiety_v2 import (
    ARTYKULY,
    NORM,
    RXTRESC_ZM,
    RXWEJSCIE,
    RXZM,
    Rozwiazywacz,
    czlon1,
    nazwa_aktu,
    skroc,
    wiersze_zst,
)

KORZEN = Path(__file__).resolve().parents[1]
W = KORZEN / "zrodla" / "wyciag" / "wektory"
V2 = W / "etykiety-przepisy-v2.jsonl"
V1 = W / "etykiety-przepisy.jsonl"
CEL = W / "etykiety-przepisy-v2-uzupelnienie.jsonl"
METRYKA = W / "METRYKA-uzupelnienie-v2.json"


# skrót, który sam wskazuje akt: adres publikacyjny albo wersalik z datą aktu
RXADRES = re.compile(r"^(?:DU|MP)(?:/|\d{4}\.)")
RXZDATA = re.compile(r"-Z-DNIA-\d")


def jest_par(oznaczenie: str | None) -> bool:
    return (oznaczenie or "").lstrip().startswith("§")


def skrot_wskazuje_akt(skrot: str) -> bool:
    return bool(RXADRES.match(skrot or "") or RXZDATA.search(skrot or ""))


def zbierz(r: Rozwiazywacz) -> tuple[list[dict], collections.Counter]:
    """Dokładnie pętla zbierająca z `buduj_przepisy`, bez dedup i bez zapisu."""
    st: collections.Counter = collections.Counter()
    zebrane: list[dict] = []
    for plik in sorted(glob.glob(ARTYKULY)):
        for rek in wiersze_zst(plik):
            skrot = rek.get("akt_skrot") or ""
            tytul_j = (rek.get("tytul") or "").strip()
            par = jest_par(rek.get("oznaczenie"))
            st["wierszy"] += 1
            st["par_wierszy"] += par
            if not tytul_j:
                st["bez_tytulu"] += 1
                st["par_bez_tytulu"] += par
                continue
            st["par_kandydatow"] += par
            tekst = rek.get("tekst") or ""
            eli, droga = r.rozwiaz(skrot)
            if not eli:
                st["bez_aktu"] += 1
                st["par_bez_aktu"] += par
                continue
            akt = r.akt[eli]
            typ = akt.get("typ") or "?"
            tytul_a = (akt.get("tytul") or "").strip()
            if RXZM.search(tytul_a) or RXTRESC_ZM.search(tekst) or RXWEJSCIE.search(tekst[:400]):
                st["nowelizacyjne"] += 1
                st["par_nowelizacyjne"] += par
                continue
            if typ not in NORM:
                st["nienormatywne"] += 1
                st["par_nienormatywne"] += par
                continue
            nazwa = nazwa_aktu(tytul_a, typ)
            if not nazwa:
                st["bez_nazwy_aktu"] += 1
                st["par_bez_nazwy_aktu"] += par
                continue
            etykieta = f"{czlon1(rek.get('oznaczenie'), rek.get('numer'), skrot)} · {nazwa} · {skroc(tytul_j)}"
            zebrane.append({
                "id": rek.get("id"), "akt": skrot, "eli": eli,
                "oznaczenie": rek.get("oznaczenie"), "numer_kanon": rek.get("numer_kanon"),
                "uchylony": rek.get("uchylony"), "etykieta": etykieta,
                "znakow": len(etykieta), "nazwa_aktu": nazwa, "droga_nazwy": droga,
                "_par": par, "_czlon1": czlon1(rek.get("oznaczenie"), rek.get("numer"), skrot),
                "_czlon3": skroc(tytul_j),
            })
    return zebrane, st


def main() -> int:
    r = Rozwiazywacz.wczytaj()
    print("rozwiązywacz gotów", flush=True)
    zebrane, st = zbierz(r)
    print(f"zebrane przed dedup: {len(zebrane)}", flush=True)

    grupy: dict[str, list[dict]] = {}
    for w in zebrane:
        grupy.setdefault(w["etykieta"].lower(), []).append(w)

    zostaw_v2: list[dict] = []          # to, co robi dziś buduj_etykiety_v2
    zostaw_naprawa: list[dict] = []     # dedup w obrębie aktu
    kolizje: list[dict] = []            # grupy zderzające różne akty — do odzysku
    niejednoznaczne: list[dict] = []    # różne eli, ale skrót nie wskazuje aktu
    duble_tego_aktu = 0
    odrzucone_niejednoznaczne = 0
    for wpisy in grupy.values():
        wpisy.sort(key=lambda x: (len(x.get("akt") or ""), x["id"] if x["id"] is not None else 0))
        kanon = wpisy[0]
        zostaw_v2.append(kanon)
        po_eli: dict[str, dict] = {}
        for w in wpisy:
            po_eli.setdefault(w["eli"], w)
        duble_tego_aktu += len(wpisy) - len(po_eli)
        # kanon zostaje zawsze; pozostałe eli tylko wtedy, gdy ich skrót wskazuje akt
        trzymane = [kanon]
        for w in po_eli.values():
            if w is kanon:
                continue
            if skrot_wskazuje_akt(w.get("akt") or ""):
                trzymane.append(w)
            else:
                odrzucone_niejednoznaczne += 1
        zostaw_naprawa.extend(trzymane)
        opis = {"etykieta": kanon["etykieta"],
                "akty": [{"eli": w["eli"], "akt": w["akt"], "id": w["id"]} for w in po_eli.values()]}
        if len(trzymane) > 1:
            kolizje.append(opis)
        elif len(po_eli) > 1:
            niejednoznaczne.append(opis)

    id_v2 = {w["id"] for w in zostaw_v2}
    # kontrola: czy odtwarzamy dokładnie dzisiejszy plik v2
    id_pliku = set()
    with V2.open(encoding="utf-8") as f:
        for linia in f:
            if linia.strip():
                id_pliku.add(json.loads(linia)["id"])
    zgodnosc = id_v2 == id_pliku

    odzyskane = [w for w in zostaw_naprawa if w["id"] not in id_pliku]
    odzyskane.sort(key=lambda x: x["id"] if x["id"] is not None else 0)

    # v1 — co stało w kolekcji przed v2
    id_v1, par_v1 = set(), 0
    with V1.open(encoding="utf-8") as f:
        for linia in f:
            if not linia.strip():
                continue
            w = json.loads(linia)
            id_v1.add(w["id"])
            par_v1 += jest_par(w.get("oznaczenie"))
    par_v2_plik = 0
    with V2.open(encoding="utf-8") as f:
        for linia in f:
            if linia.strip():
                par_v2_plik += jest_par(json.loads(linia).get("oznaczenie"))
    z_v1_wypadlo = id_v1 - id_pliku
    par_z_v1_wypadlo = sum(1 for w in zebrane if w["id"] in z_v1_wypadlo and w["_par"])

    with CEL.open("w", encoding="utf-8") as wy:
        for w in odzyskane:
            # decyzja 38: nazwy się nie tnie; numer aktu jako osobny człon,
            # żeby dwa wydania tego samego rozporządzenia dały różne wektory
            etykieta = f"{w['_czlon1']} · {w['eli']} · {w['nazwa_aktu']} · {w['_czlon3']}"
            wy.write(json.dumps({
                "id": w["id"], "akt": w["akt"], "eli": w["eli"],
                "oznaczenie": w["oznaczenie"], "numer_kanon": w["numer_kanon"],
                "uchylony": w["uchylony"], "etykieta": etykieta,
                "znakow": len(etykieta), "nazwa_aktu": w["nazwa_aktu"],
                "droga_nazwy": w["droga_nazwy"], "zrodlo": "uzupelnienie-po-dedup",
            }, ensure_ascii=False) + "\n")

    metryka = {
        "zbierane": {k: int(v) for k, v in sorted(st.items())},
        "dedup": {
            "przed_dedup": len(zebrane),
            "v2_po_dedup": len(zostaw_v2),
            "v2_usunietych": len(zebrane) - len(zostaw_v2),
            "z_tego_duble_tego_samego_aktu": duble_tego_aktu,
            "z_tego_kolizje_miedzy_aktami": len(zebrane) - len(zostaw_v2) - duble_tego_aktu,
            "z_tego_kolizje_odzyskiwalne": len(zebrane) - len(zostaw_v2) - duble_tego_aktu
                                           - odrzucone_niejednoznaczne,
            "z_tego_kolizje_skrot_niejednoznaczny": odrzucone_niejednoznaczne,
            "grup_kolidujacych_aktow": len(kolizje),
            "grup_skrot_niejednoznaczny": len(niejednoznaczne),
            "po_naprawie": len(zostaw_naprawa),
            "odzyskanych": len(odzyskane),
            "odzyskanych_par": sum(1 for w in odzyskane if w["_par"]),
            "odtworzenie_pliku_v2_zgodne": zgodnosc,
        },
        "par": {
            "w_zrodle_wierszy": int(st["par_wierszy"]),
            "w_zrodle_z_tytulem": int(st["par_kandydatow"]),
            "w_v1": par_v1,
            "w_v2": par_v2_plik,
            "brak_w_v2_wobec_v1": par_z_v1_wypadlo,
            "brak_w_v2_wobec_zrodla": int(st["par_kandydatow"]) - par_v2_plik,
            "po_uzupelnieniu": par_v2_plik + sum(1 for w in odzyskane if w["_par"]),
        },
        "wszystkie_jednostki": {
            "w_v1": len(id_v1),
            "w_v2": len(id_pliku),
            "z_v1_wypadlo_w_v2": len(z_v1_wypadlo),
        },
        "przyklady_kolizji": kolizje[:20],
        "przyklady_skrot_niejednoznaczny": niejednoznaczne[:10],
    }
    METRYKA.write_text(json.dumps(metryka, ensure_ascii=False, indent=1), encoding="utf-8")
    metryka.pop("przyklady_kolizji")
    metryka.pop("przyklady_skrot_niejednoznaczny")
    print(json.dumps(metryka, ensure_ascii=False, indent=1), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
