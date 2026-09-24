#!/usr/bin/env python3
"""Sprawdza przekłady z podów i wstawia je do biblioteki — przekład jako `Treść:`, oryginał pod nim.

Wejście: `wyniki/wynik-NN.jsonl` (przekład fragment po fragmencie) i `paczki/paczka-NN.jsonl`
(fragmenty oryginału). Każdy dokument przechodzi sprawdziany bez udziału modelu:

- tyle samo fragmentów przekładu co oryginału, żaden pusty;
- długość przekładu wobec oryginału w granicach (przekład ETPCz na polski ma zwykle 0,9–1,0
  długości oryginału) — za krótki znaczy pominięty kawałek, za długi — dopisany albo zapętlony;
- liczby oryginału (numery skarg, paragrafów, daty, kwoty) są w przekładzie;
- liczba akapitów się zgadza;
- w przekładzie nie ma pisma chińskiego ani japońskiego, znaczników rozumowania modelu
  i nieprzetłumaczonych zdań w języku oryginału;
- stałe formuły orzeczeń (termin trzech miesięcy, stopa kredytu marginalnego EBC, strzeżony
  ośrodek dla cudzoziemców) są oddane poprawnie, a „Rząd” nie jest przekręcony.

Dokument, który przejdzie, dostaje nowy plik: metryczka bez zmian plus `Język oryginału:`
i `Tłumaczenie: maszynowe, nieurzędowe (…)`, pod `Treść:` przekład, a pod wierszem
`Treść oryginalna (<język>):` oryginał bez zmian — tekst urzędowy zostaje w bibliotece.
Plik sprzed wstawienia schodzi do katalogu zdjętych (zasada 7 opisu biblioteki). Dokument,
którego treść zmieniła się od zbudowania paczki (inna naprawa ruszyła plik), albo który nie
przeszedł sprawdzianów, trafia do wykazu do ponownego tłumaczenia — nie do biblioteki.

    python-lex baza/tlumaczenie/wstaw_tlumaczenia.py --paczki 61-75 [--tylko orzeczenia/] [--wykonaj]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import TextIO
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pody
import przygotuj_paczki as pp

BIBLIOTEKA = pp.BIBLIOTEKA
KATALOG = pody.KATALOG
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete") / "20260924-tlumaczenia"
MAPOWANIA = [Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-etpcz-metryczki/MAPOWANIE-NAZW.tsv")]
NAZWY_JEZYKOW = {"en": "angielski", "fr": "francuski", "de": "niemiecki"}
ZNACZNIK_ORYGINALU = "Treść oryginalna"
W_LICZBA = re.compile(r"\d+")
# Separator tysięcy różni się między językami (1,000 / 1 000 / 1.000) — przed porównaniem znika.
W_TYSIACE = re.compile(r"(?<=\d)[,\s.](?=\d{3}\b)")
W_CJK = re.compile(r"[぀-ヿ㐀-鿿가-힯]")
W_WYRAZ = re.compile(r"[^\W\d_]+")
# Formuły, które w orzeczeniach ETPCz powtarzają się tysiące razy: gdy stoją w oryginale,
# przekład musi oddać je w znanym brzmieniu (błąd tu zmienia treść rozstrzygnięcia).
KOTWICE = [
    (re.compile(r"\bthree months\b|\btrois mois\b", re.IGNORECASE), re.compile(r"trz\w* miesi", re.IGNORECASE),
     "trzy-miesiace"),
    (re.compile(r"marginal lending rate|taux d.int[ée]r[êe]t de la facilit[ée] de pr[êe]t marginal", re.IGNORECASE),
     re.compile(r"marginaln", re.IGNORECASE), "stopa-marginalna"),
    (re.compile(r"guarded centre", re.IGNORECASE), re.compile(r"strzeżon", re.IGNORECASE), "strzezony-osrodek"),
]
W_ZLY_RZAD = re.compile(r"\bRz(?:ę|a)d(?:u|owi|em|zie|y|ów)?\b")


def liczby(tekst: str) -> set[str]:
    return set(W_LICZBA.findall(W_TYSIACE.sub("", tekst)))


def udzial_obcych(tekst: str, jezyk: str, okno: int = 200) -> float:
    """Największy udział wyrazów funkcyjnych języka oryginału w oknie 200 wyrazów.

    Okno, nie cały fragment: nieprzetłumaczony akapit ginie w średniej długiego fragmentu,
    a wykaz adresów czy nazw urzędów w oryginale (zostają nietłumaczone) ma tych wyrazów mało.
    Proza angielska ma ich 25–30 %.
    """
    wyrazy = [w for w in W_WYRAZ.findall(tekst.lower()) if len(w) > 1]
    if len(wyrazy) < 40:
        return 0.0
    obce = pp.SLOWA.get(jezyk, set()) - pp.SLOWA["pl"]
    trafienia = [w in obce for w in wyrazy]
    if len(trafienia) <= okno:
        return sum(trafienia) / len(trafienia)
    return max(sum(trafienia[i:i + okno]) / okno for i in range(0, len(trafienia) - okno + 1, okno // 2))


def sprawdz_fragment(zrodlo: str, przeklad: str, jezyk: str, pismiennictwo: bool) -> list[str]:
    wady = []
    if not przeklad.strip():
        return ["pusty"]
    if W_CJK.search(przeklad):
        wady.append("pismo-cjk")
    if "<think>" in przeklad or "</think>" in przeklad:
        wady.append("znacznik-rozumowania")
    if len(zrodlo) >= 300:
        stosunek = len(przeklad) / len(zrodlo)
        if stosunek < 0.75:
            wady.append(f"za-krotki {stosunek:.2f}")
        elif stosunek > 1.9:
            wady.append(f"za-dlugi {stosunek:.2f}")
    # Liczba z oryginału, której w przekładzie nie ma wcale — pominięty kawałek albo zmieniona
    # data, kwota, numer. Powtórzenia się nie liczą: model opuszcza czasem wiersz nagłówka strony.
    lz, lp = liczby(zrodlo), liczby(przeklad)
    brak = lz - lp
    if len(brak) >= 2 and len(brak) >= 0.1 * len(lz):
        wady.append(f"liczby -{len(brak)}/{len(lz)}")
    # Liczba wierszy — tylko w tekście, w którym wiersz jest akapitem. Tekst łamany sztywno
    # (stare decyzje Komisji, teksty wyjęte z PDF) model składa w akapity i to nie jest wada.
    wiersze = [w.strip() for w in zrodlo.split("\n") if w.strip()]
    lamany = bool(wiersze) and sum(not w.endswith((".", ":", ";", "!", "?")) for w in wiersze) > 0.5 * len(wiersze) \
        and sum(map(len, wiersze)) / len(wiersze) < 100
    az = len(wiersze)
    ap = sum(1 for w in przeklad.split("\n") if w.strip())
    if not pismiennictwo and not lamany and az >= 10 and not 0.7 <= ap / az <= 1.45:
        wady.append(f"akapity {ap}/{az}")
    # W piśmiennictwie przypisy i bibliografia zostają w oryginale (zasada przekładu) — próg wyższy.
    if udzial_obcych(przeklad, jezyk) > (0.2 if pismiennictwo else 0.16):
        wady.append("nieprzetlumaczone")
    for w_zrodla, w_przekladu, nazwa in KOTWICE:
        if w_zrodla.search(zrodlo) and not w_przekladu.search(przeklad):
            wady.append(f"formula-{nazwa}")
    if W_ZLY_RZAD.search(przeklad):
        wady.append("przekrecony-rzad")
    return wady


def wczytaj_mapowanie() -> dict[str, str]:
    mapa: dict[str, str] = {}
    for plik in MAPOWANIA:
        if plik.exists():
            for w in plik.read_text(encoding="utf-8").splitlines():
                czesci = w.split("\t")
                if len(czesci) >= 2 and czesci[0].endswith(".txt"):
                    mapa[czesci[0]] = czesci[1]
    return mapa


def oczysc(przeklad: str) -> str:
    """Model dopisuje czasem spacje na końcu wierszy (łamanie z Markdownu) — tekst ich nie niesie."""
    return "\n".join(w.rstrip() for w in przeklad.strip().split("\n"))


def nowa_postac(tekst: str, tresc: str, przeklad: str, jezyk: str, model: str, pismiennictwo: bool) -> str:
    nazwa = NAZWY_JEZYKOW.get(jezyk, jezyk)
    dzis = datetime.now(ZoneInfo("Europe/Warsaw"))
    naglowek = (f"Język oryginału: {nazwa}\n"
                f"Tłumaczenie: maszynowe, nieurzędowe ({model}, {dzis:%d.%m.%Y})")
    oryginal = f"\n\n{ZNACZNIK_ORYGINALU} ({nazwa}):\n{tresc}\n"
    if pismiennictwo or "\nTreść:" not in tekst:
        return f"{naglowek}\n\nTreść:\n{przeklad}{oryginal}"
    metryczka_i_tezy = tekst[:tekst.find("\nTreść:")]
    koniec_metryczki = metryczka_i_tezy.find("\n\n")
    if koniec_metryczki < 0:
        koniec_metryczki = len(metryczka_i_tezy)
    return (metryczka_i_tezy[:koniec_metryczki] + "\n" + naglowek + metryczka_i_tezy[koniec_metryczki:]
            + f"\nTreść:\n{przeklad}{oryginal}")


def przetworz_paczke(nr: int, wykonaj: bool, mapa: dict[str, str], manifest: TextIO, ponownie: TextIO,
                     licz: Counter, wady_licz: Counter, tylko: str = "") -> None:
    wyniki_plik = KATALOG / "wyniki" / f"wynik-{nr:02d}.jsonl"
    if not wyniki_plik.exists():
        return
    zrodla = {}
    for w in (KATALOG / "paczki" / f"paczka-{nr:02d}.jsonl").read_text(encoding="utf-8").splitlines():
        if w.strip():
            d = json.loads(w)
            zrodla[d["id"]] = d
    # Przekład poprawiony (baza/tlumaczenie/poprawki.py) zastępuje pierwotny tego samego dokumentu.
    wyniki: dict[str, dict] = {}
    for plik in (wyniki_plik, KATALOG / "wyniki" / f"poprawki-{nr:02d}.jsonl"):
        if plik.exists():
            for w in plik.read_text(encoding="utf-8").splitlines():
                if w.strip():
                    d = json.loads(w)
                    wyniki[d["id"]] = d
    for wynik in wyniki.values():
        dok = zrodla[wynik["id"]]
        zrodlowe = wynik.get("fragmenty_zrodla", dok["fragmenty"])
        wzgl = mapa.get(dok["id"], dok["id"])
        if tylko and not wzgl.startswith(tylko):
            continue
        sciezka = BIBLIOTEKA / wzgl
        pism = wzgl.startswith("pismiennictwo/")
        if not sciezka.is_file():
            licz["brak-pliku"] += 1
            ponownie.write(f"{dok['id']}\t{nr}\tbrak-pliku\n")
            continue
        tekst = sciezka.read_text(encoding="utf-8", errors="replace")
        if f"\n{ZNACZNIK_ORYGINALU} (" in tekst:
            licz["juz-wstawiony"] += 1
            continue
        _, tresc = pp.tresc_i_metryczka(sciezka)
        # Skrypt Cloudflare zdjęła naprawa wad orzeczeń; gdyby jakiś został, jego wycięcie
        # zabrałoby wszystko, co stoi za nim (np. przekład urzędowy z kanału HUDOC) — taki
        # plik nie wchodzi bez przejrzenia.
        if pp.W_SKRYPT.search(tresc):
            licz["skrypt-w-tresci"] += 1
            ponownie.write(f"{dok['id']}\t{nr}\tskrypt-w-tresci\n")
            continue
        tresc = tresc.rstrip()
        if pp.fragmenty(tresc) != zrodlowe:
            licz["tresc-zmieniona"] += 1
            ponownie.write(f"{dok['id']}\t{nr}\ttresc-zmieniona\n")
            continue
        if len(wynik["fragmenty_pl"]) != len(zrodlowe):
            licz["liczba-fragmentow"] += 1
            ponownie.write(f"{dok['id']}\t{nr}\tliczba-fragmentow\n")
            continue
        wady = []
        for i, (zr, pl) in enumerate(zip(zrodlowe, wynik["fragmenty_pl"])):
            for wada in sprawdz_fragment(zr, pl, dok["jezyk"], pism):
                wady.append(f"{i}:{wada}")
                wady_licz[wada.split()[0]] += 1
        if wady:
            licz["wadliwy"] += 1
            ponownie.write(f"{dok['id']}\t{nr}\t{' '.join(wady)}\n")
            continue
        licz["dobry"] += 1
        if not wykonaj:
            continue
        przeklad = "\n\n".join(oczysc(p) for p in wynik["fragmenty_pl"])
        nowy = nowa_postac(tekst, tresc, przeklad, dok["jezyk"], wynik["model"], pism)
        cel = ZDJETE / wzgl
        cel.parent.mkdir(parents=True, exist_ok=True)
        tymczasowy = ZDJETE.parent / f".tlumaczenie-{os.getpid()}.tmp"
        tymczasowy.write_text(nowy, encoding="utf-8")
        if not cel.exists():
            os.link(sciezka, cel)
        os.replace(tymczasowy, sciezka)
        manifest.write(f"tlumaczenie\t{wzgl}\t{cel}\t{wzgl}\tprzeklad {dok['jezyk']}->pl, paczka {nr}\n")
        licz["wstawiony"] += 1


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--paczki", default="61-75")
    a.add_argument("--tylko", default="", help="tylko dokumenty spod tej ścieżki biblioteki")
    a.add_argument("--wykonaj", action="store_true", help="bez tego tylko sprawdza i liczy")
    arg = a.parse_args()
    mapa = wczytaj_mapowanie()
    ZDJETE.mkdir(parents=True, exist_ok=True)
    licz: Counter = Counter()
    wady_licz: Counter = Counter()
    with open(ZDJETE / "MANIFEST.tsv", "a", encoding="utf-8") as manifest, \
            open(KATALOG / "DO-PONOWNEGO.tsv", "w", encoding="utf-8") as ponownie:
        for nr in pody.zakres(arg.paczki):
            przetworz_paczke(nr, arg.wykonaj, mapa, manifest, ponownie, licz, wady_licz, arg.tylko)
    print("dokumenty:", dict(licz))
    print("wady fragmentów:", dict(wady_licz))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
