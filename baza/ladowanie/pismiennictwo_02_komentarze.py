"""Rozdz. 9.3 — komentarze przypięte do przepisu.

Dwa wejścia, jedna tabela ``pismiennictwo.komentarz``:

* ``pismiennictwo/komentarze.0001.jsonl.zst``      — 3 378 pozycji starej bazy
* ``pismiennictwo/komentarze-zakup-2026.jsonl.zst`` — 4 671 pozycji z ksiąg
  zakupionych w 2026 (36 publikacji)

Odwzorowanie: ``kodeks`` → oznaczenie aktu, ``numer_artykulu`` → jednostka.
Gdy skrót kodeksu nie rozstrzyga aktu, próbujemy tytułu publikacji — księga
„Ordynacja podatkowa. Orzecznictwo, piśmiennictwo" niesie nazwę aktu wprost.
Brak rozwiązania → kolejka ``komentarz-bez-przepisu``.

Publikacja dostaje własny wiersz rejestru: klucz naturalny to
(tytuł publikacji, wydawnictwo, rok), a gdy tytułu brak — człon ścieżki
źródłowej, bo to on oddziela księgi w materiale.

Wyjście
  baza/dane-posrednie/komentarz.tsv.zst   id_zrodlowe, artykul_id, eli, numer, publikacja_id,
                                   kodeks, numer_artykulu, stan_prawny, kompletnosc,
                                   licencja, znakow, zrodlo
  baza/dane-posrednie/publikacja.tsv
  baza/dane-posrednie/kolejka-komentarz.tsv
  baza/dane-posrednie/METRYKA-komentarze.json
"""

from __future__ import annotations

import collections
import datetime
import sys
from datetime import timezone as _strefa
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from wspolne_89 import (
    ROBOCZE,
    WYCIAG,
    czytaj_json_zst,
    dziennik,
    metryka,
    numer_kanon,
    oznaczenia_aktu_z_normy,
    rozbierz_norme,
    rozwiaz_jednostke,
    wczytaj_jednostki,
    wczytaj_oznaczenia,
    zapisz_zst,
)

ZRODLA_KOMENTARZY = {
    "stara-baza": WYCIAG / "pismiennictwo" / "komentarze.0001.jsonl.zst",
    "zakup-2026": WYCIAG / "pismiennictwo" / "komentarze-zakup-2026.jsonl.zst",
}


def klucz_publikacji(rek: dict, zrodlo: str) -> tuple[str, str, str]:
    tytul = (rek.get("publikacja") or "").strip()
    if not tytul:
        sciezka = (rek.get("sciezka") or "").split("/")
        tytul = sciezka[2] if len(sciezka) > 2 else (rek.get("autor") or "bez-tytulu")
    return (
        tytul,
        (rek.get("wydawnictwo") or "").strip(),
        str(rek.get("rok_wydania") or "").strip(),
    )


def main() -> None:
    start = datetime.datetime.now(_strefa.utc)
    oznaczenia = wczytaj_oznaczenia()
    jednostki = wczytaj_jednostki()

    publikacje: dict[tuple[str, str, str], int] = {}
    wiersze: list[str] = []
    kolejka: list[tuple[str, int, str]] = []
    licz: collections.Counter[str] = collections.Counter()
    kodeksy_bez_aktu: collections.Counter[str] = collections.Counter()
    jednostki_trafione: set[int] = set()

    for zrodlo, sciezka in ZRODLA_KOMENTARZY.items():
        for rek in czytaj_json_zst(sciezka):
            licz[f"{zrodlo}-wierszy"] += 1
            klucz = klucz_publikacji(rek, zrodlo)
            publikacja_id = publikacje.setdefault(klucz, len(publikacje) + 1)

            numer = rek.get("numer_artykulu")
            if not numer:
                licz[f"{zrodlo}-bez-numeru-artykulu"] += 1
                kolejka.append((zrodlo, rek["id"], "komentarz-bez-przepisu"))
                continue

            # ``numer_artykulu`` bywa samym numerem, bywa całym „art. 415".
            rozbior = rozbierz_norme(str(numer))
            if rozbior is None:
                aliasy = [numer_kanon(str(numer))]
                ogon, sklejona = "", None
            else:
                aliasy, ogon, sklejona = rozbior
            aliasy = [a for a in aliasy if a]

            postacie = []
            if rek.get("kodeks"):
                postacie.append(rek["kodeks"])
            postacie.extend(oznaczenia_aktu_z_normy(ogon, sklejona))
            if rek.get("publikacja"):
                # tytuł księgi niesie nazwę aktu, gdy skrót jej nie niesie
                postacie.extend(
                    oznaczenia_aktu_z_normy(str(rek["publikacja"]).split(".")[0])
                )

            trafienie = rozwiaz_jednostke(oznaczenia, jednostki, postacie, aliasy)
            if trafienie is None:
                licz[f"{zrodlo}-bez-przepisu"] += 1
                kodeksy_bez_aktu[str(rek.get("kodeks"))] += 1
                kolejka.append((zrodlo, rek["id"], "komentarz-bez-przepisu"))
                continue

            eli, alias, artykul_id = trafienie
            jednostki_trafione.add(artykul_id)
            licz[f"{zrodlo}-przypietych"] += 1
            wiersze.append(
                "\t".join(
                    [
                        str(rek["id"]),
                        str(artykul_id),
                        eli,
                        alias,
                        str(publikacja_id),
                        str(rek.get("kodeks") or ""),
                        str(numer),
                        str(rek.get("stan_prawny") or ""),
                        str(rek.get("kompletnosc") or ""),
                        str(rek.get("licencja") or ""),
                        str(rek.get("liczba_znakow") or 0),
                        zrodlo,
                    ]
                )
            )

    plik_kom = ROBOCZE / "komentarz.tsv.zst"
    zapisz_zst(plik_kom, iter(wiersze))

    plik_pub = ROBOCZE / "publikacja.tsv"
    with open(plik_pub, "w", encoding="utf-8") as wyj:
        wyj.write("publikacja_id\ttytul\twydawnictwo\trok\n")
        wyj.writelines(f"{pid}\t{tytul}\t{wyd}\t{rok}\n" for (tytul, wyd, rok), pid in sorted(publikacje.items(), key=lambda p: p[1]))

    plik_kolejka = ROBOCZE / "kolejka-komentarz.tsv"
    with open(plik_kolejka, "w", encoding="utf-8") as wyj:
        wyj.write("zrodlo\tkomentarz_id\tetap\tpowod\n")
        for zrodlo, kid, powod in kolejka:
            wyj.write(f"{zrodlo}\t{kid}\tkomentarz\t{powod}\n")

    dane = {
        "wygenerowano": start.isoformat(timespec="seconds"),
        "rozdzial": "9.3",
        "komentarzy_wejscia": sum(
            v for k, v in licz.items() if k.endswith("-wierszy")
        ),
        "komentarzy_przypietych": len(wiersze),
        "publikacji": len(publikacje),
        "jednostek_z_komentarzem": len(jednostki_trafione),
        "w_kolejce": len(kolejka),
        "liczniki": dict(licz),
        "kodeksy_bez_aktu": kodeksy_bez_aktu.most_common(30),
        "wyjscie": {
            "komentarze": str(plik_kom),
            "publikacje": str(plik_pub),
            "kolejka": str(plik_kolejka),
        },
        "sekund": (datetime.datetime.now(_strefa.utc) - start).total_seconds(),
    }
    metryka("METRYKA-komentarze.json", dane)
    dziennik(
        "pismiennictwo.log",
        f"[komentarze] wejście {dane['komentarzy_wejscia']}, "
        f"przypiętych {len(wiersze)}, publikacji {len(publikacje)}, "
        f"kolejka {len(kolejka)}",
    )


if __name__ == "__main__":
    main()
