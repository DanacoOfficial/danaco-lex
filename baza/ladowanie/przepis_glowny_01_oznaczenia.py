"""Rozdz. 8.2 — słownik oznaczeń aktu (offline odpowiednik ``akty.akt_oznaczenie``).

Buduje odwzorowanie ``oznaczenie → eli`` z czterech postaci, w jakich powołania
wskazują akt: skrót, tytuł wersalikami, adres publikatora, adres ISAP.

Wejście
  zrodla/wyciag/wektory/skrot-eli.json         287 skrótów rozstrzygniętych
  zrodla/01-akty-prawne/wykaz/akty-wykaz.jsonl 155 039 aktów rejestru ELI

Wyjście
  bazy/robocze/akt_oznaczenie.tsv   oznaczenie, rodzaj, eli
  bazy/robocze/METRYKA-akt-oznaczenie.json
"""

from __future__ import annotations

import collections
import json
import re
import sys

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))

from wspolne import (  # noqa: E402
    ROBOCZE,
    WYCIAG,
    ZRODLA,
    czytaj_jsonl,
    dziennik,
    metryka,
    norm_wersaliki,
)

WYKAZ_AKTOW = ZRODLA / "01-akty-prawne" / "wykaz" / "akty-wykaz.jsonl"
SKROT_ELI = WYCIAG / "wektory" / "skrot-eli.json"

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

    skroty = json.loads(SKROT_ELI.read_text(encoding="utf-8"))
    skrotow_bez_aktu = []
    for skrot, eli in skroty.items():
        if eli not in eli_znane:
            skrotow_bez_aktu.append((skrot, eli))
        kandydaci[(skrot, "skrot")].add(eli)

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
        for w in wiersze:
            plik.write("\t".join(w) + "\n")

    wg_rodzaju = collections.Counter(r for _, r, _ in wiersze)
    dane = {
        "wygenerowano": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
        "rozdzial": "8.2",
        "aktow_w_rejestrze": aktow,
        "oznaczen_jednoznacznych": len(wiersze),
        "wg_rodzaju": dict(wg_rodzaju),
        "oznaczen_wieloznacznych_odrzuconych": len(wieloznaczne),
        "przyklady_wieloznacznych": [
            {"oznaczenie": k[0], "rodzaj": k[1], "akty": v}
            for k, v in list(wieloznaczne.items())[:20]
        ],
        "skrotow_wskazujacych_akt_spoza_rejestru": skrotow_bez_aktu,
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
