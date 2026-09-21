"""Rozdz. 8.2 — słownik oznaczeń aktu (offline odpowiednik ``akty.akt_oznaczenie``).

Buduje odwzorowanie ``oznaczenie → eli`` z czterech postaci, w jakich powołania
wskazują akt: skrót, tytuł wersalikami, adres publikatora, adres ISAP.

Wejście
  zrodla/wyciag/wektory/skrot-eli.json         287 skrótów rozstrzygniętych
  zrodla_biblioteka/akty-prawne/wykaz/akty-wykaz.jsonl 155 039 aktów rejestru ELI

Wyjście
  baza/dane-posrednie/akt_oznaczenie.tsv   oznaczenie, rodzaj, eli
  baza/dane-posrednie/METRYKA-akt-oznaczenie.json
"""

from __future__ import annotations

import collections
import json
import re
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))

from wspolne_89 import (
    ROBOCZE,
    WYCIAG,
    ZRODLA,
    czytaj_json_zst,
    czytaj_jsonl,
    dziennik,
    metryka,
    norm_wersaliki,
    tytul_zmieniajacy,
    warianty_tytulu,
)

WYKAZ_AKTOW = ZRODLA / "akty-prawne" / "wykaz" / "akty-wykaz.jsonl"
SKROT_ELI = WYCIAG / "wektory" / "skrot-eli.json"
ARTYKULY = sorted(
    (ZRODLA / "przepisy" / "artykuly").glob("artykuly.000?.jsonl.zst")
)

RE_ADRES = re.compile(r"nr\s+(\d+)\s+poz\.\s*(\d+)", re.IGNORECASE)


def adres_isap(rekord: dict) -> str | None:
    """``Dz.U. 1964 nr 16 poz. 93`` → ``WDU19640160093``."""
    adres = rekord.get("adres_publikacyjny") or ""
    dop = RE_ADRES.search(adres)
    if not dop:
        return None
    numer, pozycja = int(dop.group(1)), int(dop.group(2))
    return f"W{rekord['publikator']}{rekord['rok']:04d}{numer:03d}{pozycja:04d}"


def main() -> None:
    # oznaczenie → {eli}; wieloznaczne odpadają (klucz główny zabrania dwóch aktów)
    kandydaci: dict[tuple[str, str], set[str]] = collections.defaultdict(set)
    eli_znane: set[str] = set()
    aktow = 0
    skrocone: dict[str, list[tuple[str, bool]]] = collections.defaultdict(list)

    ogniw_lancucha = 0
    for rek in czytaj_jsonl(WYKAZ_AKTOW):
        aktow += 1
        eli = rek["eli"]
        eli_znane.add(eli)
        kandydaci[(eli, "adres-rejestru")].add(eli)
        isap = adres_isap(rek)
        if isap:
            kandydaci[(isap, "adres-isap")].add(eli)
        tytul = rek.get("tytul") or ""
        if tytul:
            kandydaci[(norm_wersaliki(tytul), "tytul-wersalikami")].add(eli)
            # Powołania skracają tytuł: zdejmują datę, czasem zostawiają sam
            # człon po myślniku. Akt zmieniający nosi tytuł aktu zmienianego,
            # więc do postaci skróconych go nie dopuszczamy.
            if not tytul_zmieniajacy(tytul):
                for wariant in warianty_tytulu(tytul)[1:]:
                    skrocone[wariant].append((eli, bool(rek.get("w_mocy"))))
        # Tekst jednolity jest wersją aktu, nie osobnym aktem (architektura 4.3):
        # każdy adres z łańcucha wskazuje akt macierzysty.
        for ogniwo in rek.get("pozycje_lancucha") or []:
            adres = ogniwo.get("eli")
            if adres and adres != eli:
                kandydaci[(adres, "adres-rejestru")].add(eli)
                ogniw_lancucha += 1

    # adres dowolnego ogniwa (także tekstu jednolitego) → akt macierzysty
    lancuch = {
        oznaczenie: next(iter(zbior))
        for (oznaczenie, rodzaj), zbior in kandydaci.items()
        if rodzaj == "adres-rejestru" and len(zbior) == 1
    }

    skroty = json.loads(SKROT_ELI.read_text(encoding="utf-8"))
    skrotow_bez_aktu = []
    for skrot, eli in skroty.items():
        if eli not in eli_znane:
            skrotow_bez_aktu.append((skrot, eli))
        kandydaci[(skrot, "skrot")].add(lancuch.get(eli, eli))

    # Skróty potwierdzone w jednostkach: pole ``eli_zrodlo`` w ``artykuly``
    # wiąże skrót z adresem rejestru, z którego wzięto tekst jednostki.
    skrotow_z_jednostek: collections.Counter[str] = collections.Counter()
    z_jednostek: dict[str, collections.Counter] = collections.defaultdict(
        collections.Counter
    )
    for plik in ARTYKULY:
        for rek in czytaj_json_zst(plik):
            adres = rek.get("eli_zrodlo")
            skrot = rek.get("akt_skrot")
            if adres and skrot:
                z_jednostek[skrot][lancuch.get(adres, adres)] += 1
    for skrot, licznik in z_jednostek.items():
        # skrót niesie akt, na który wskazuje przeważająca większość jednostek
        (eli, ile), = licznik.most_common(1)
        if ile / sum(licznik.values()) >= 0.9:
            kandydaci[(skrot, "skrot")] = {eli}
            skrotow_z_jednostek[skrot] = ile

    # Postacie skrócone tytułu: przyjmujemy tylko jednoznaczne, a przy kilku
    # kandydatach ten jeden, który jest w mocy. Inaczej — kolejka ręczna.
    skroconych_przyjetych = 0
    skroconych_wieloznacznych = 0
    for wariant, lista in skrocone.items():
        if (wariant, "tytul-wersalikami") in kandydaci:
            continue
        akty = {e for e, _ in lista}
        if len(akty) == 1:
            wybrany = next(iter(akty))
        else:
            w_mocy = {e for e, m in lista if m}
            if len(w_mocy) != 1:
                skroconych_wieloznacznych += 1
                continue
            wybrany = next(iter(w_mocy))
        kandydaci[(wariant, "tytul-wersalikami-skrocony")] = {wybrany}
        skroconych_przyjetych += 1

    wieloznaczne = {k: sorted(v) for k, v in kandydaci.items() if len(v) > 1}

    wiersze = []
    for (oznaczenie, rodzaj), zbior in kandydaci.items():
        if len(zbior) != 1:
            continue
        wiersze.append((oznaczenie, rodzaj, next(iter(zbior))))
    wiersze.sort()

    wyjscie = ROBOCZE / "akt_oznaczenie.tsv"
    with open(wyjscie, "w", encoding="utf-8") as plik:
        plik.write("oznaczenie\trodzaj\teli\n")
        plik.writelines("\t".join(w) + "\n" for w in wiersze)

    wg_rodzaju = collections.Counter(r for _, r, _ in wiersze)
    dane = {
        "wygenerowano": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat(timespec="seconds"),
        "rozdzial": "8.2",
        "aktow_w_rejestrze": aktow,
        "ogniw_lancucha_tekstow_jednolitych": ogniw_lancucha,
        "oznaczen_jednoznacznych": len(wiersze),
        "wg_rodzaju": dict(wg_rodzaju),
        "oznaczen_wieloznacznych_odrzuconych": len(wieloznaczne),
        "przyklady_wieloznacznych": [
            {"oznaczenie": k[0], "rodzaj": k[1], "akty": v}
            for k, v in list(wieloznaczne.items())[:20]
        ],
        "skrotow_wskazujacych_akt_spoza_rejestru": skrotow_bez_aktu,
        "skrotow_potwierdzonych_jednostkami": len(skrotow_z_jednostek),
        "tytulow_skroconych_przyjetych": skroconych_przyjetych,
        "tytulow_skroconych_wieloznacznych": skroconych_wieloznacznych,
        "wejscie": {
            "akty-wykaz.jsonl": str(WYKAZ_AKTOW),
            "skrot-eli.json": str(SKROT_ELI),
        },
        "wyjscie": str(wyjscie),
    }
    metryka("METRYKA-akt-oznaczenie.json", dane)
    dziennik(
        "przepis-glowny.log",
        f"[01] oznaczenia: {len(wiersze)} jednoznacznych "
        f"({dict(wg_rodzaju)}), wieloznacznych odrzuconych {len(wieloznaczne)}",
    )


if __name__ == "__main__":
    main()
