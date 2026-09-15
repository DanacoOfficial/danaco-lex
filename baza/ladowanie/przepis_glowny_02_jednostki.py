"""Rozdz. 8.2 — indeks jednostek redakcyjnych po kluczu naturalnym ``(eli, numer_kanon)``.

Jednostka dostanie ``id`` dopiero w bazie (IDENTITY), więc offline adresujemy ją
kluczem naturalnym i niesiemy obok ``artykul_id`` (pole ``id`` z ``artykuly``),
po którym ładowacz rozdz. 5 zna swoje wiersze.

Dwie postacie numeru, obie indeksowane jako alias tej samej jednostki:

* ``numer_kanon`` — postać kanoniczna z indeksem górnym (``398^9``), wypełniona
  w 18 494 z 982 284 wierszy, wyłącznie tam, gdzie indeks górny w ogóle jest;
* ``numer`` — postać spłaszczona (``3989``), zawsze wypełniona i to **ona**
  pojawia się w powołaniach i w polu ``norma`` tez.

Bez obu aliasów powołanie na art. 398(9) KPC nie trafiłoby w jednostkę.

Wejście
  zrodla/02-przepisy/artykuly/artykuly.000{1..5}.jsonl.zst   982 284
  baza/dane-posrednie/akt_oznaczenie.tsv

Wyjście
  baza/dane-posrednie/jednostka_klucz.tsv        eli, numer_kanon, artykul_id, uchylony
  baza/dane-posrednie/METRYKA-jednostka-klucz.json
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
    ZRODLA,
    czytaj_json_zst,
    dziennik,
    metryka,
    numer_kanon,
    postac_oznaczenia,
    rozwiaz_akt,
    wczytaj_oznaczenia,
)

ARTYKULY = sorted((ZRODLA / "02-przepisy" / "artykuly").glob("artykuly.000?.jsonl.zst"))


def main() -> None:
    oznaczenia = wczytaj_oznaczenia()

    # (eli, alias numeru) → (artykul_id, uchylony)
    indeks: dict[tuple[str, str], tuple[int, int, tuple]] = {}
    kolizje = 0
    bez_aktu: collections.Counter[str] = collections.Counter()
    bez_numeru = 0
    wierszy = 0
    jednostek = 0
    kanon_z_pola = 0

    for plik in ARTYKULY:
        for rek in czytaj_json_zst(plik):
            wierszy += 1
            skrot = rek.get("akt_skrot")
            eli = rozwiaz_akt(oznaczenia, skrot)
            if eli is None:
                bez_aktu[skrot or "<brak>"] += 1
                continue
            aliasy = []
            if rek.get("numer_kanon"):
                kanon_z_pola += 1
                aliasy.append(numer_kanon(rek["numer_kanon"]))
            aliasy.append(numer_kanon(rek.get("numer")))
            aliasy = [a for a in dict.fromkeys(aliasy) if a]
            if not aliasy:
                bez_numeru += 1
                continue
            jednostek += 1
            uchylony = int(rek.get("uchylony") or 0)
            # Ta sama jednostka wraca tyle razy, ile tekstów jednolitych aktu
            # zebrano (wszystkie zwinięte do aktu macierzystego). Bierzemy
            # jedno brzmienie i robimy to powtarzalnie: nieuchylone przed
            # uchylonym, tekst spod skrótu (bieżący) przed tekstem spod adresu
            # rejestru (historyczny), potem najniższe id.
            ranga = (
                uchylony,
                0 if postac_oznaczenia(skrot) == "skrot" else 1,
                rek["id"],
            )
            for alias in aliasy:
                klucz = (eli, alias)
                stary = indeks.get(klucz)
                if stary is None:
                    indeks[klucz] = (rek["id"], uchylony, ranga)
                else:
                    kolizje += 1
                    if ranga < stary[2]:
                        indeks[klucz] = (rek["id"], uchylony, ranga)

    wyjscie = ROBOCZE / "jednostka_klucz.tsv"
    with open(wyjscie, "w", encoding="utf-8") as wyj:
        wyj.write("eli\talias\tartykul_id\tuchylony\n")
        for (eli, kanon), (aid, uch, _r) in sorted(indeks.items()):
            wyj.write(f"{eli}\t{kanon}\t{aid}\t{uch}\n")

    aktow = len({e for e, _ in indeks})
    dane = {
        "wygenerowano": datetime.datetime.now(_strefa.utc).isoformat(timespec="seconds"),
        "rozdzial": "8.2",
        "wierszy_artykulow": wierszy,
        "aliasow_numeru": len(indeks),
        "jednostek_z_kluczem": jednostek,
        "jednostek_roznych": len({w[0] for w in indeks.values()}),
        "aktow_z_jednostkami": aktow,
        "kanon_z_pola_numer_kanon": kanon_z_pola,
        "kolizji_klucza_naturalnego": kolizje,
        "wierszy_bez_numeru": bez_numeru,
        "wierszy_ze_skrotem_bez_aktu": sum(bez_aktu.values()),
        "skrotow_bez_aktu_roznych": len(bez_aktu),
        "top_skrotow_bez_aktu": bez_aktu.most_common(40),
        "wyjscie": str(wyjscie),
    }
    metryka("METRYKA-jednostka-klucz.json", dane)
    dziennik(
        "przepis-glowny.log",
        f"[02] jednostki: {jednostek} z {wierszy} artykułów, {len(indeks)} aliasów; "
        f"{aktow} aktów; bez aktu {sum(bez_aktu.values())} "
        f"({len(bez_aktu)} skrótów); kolizji {kolizje}",
    )


if __name__ == "__main__":
    main()
