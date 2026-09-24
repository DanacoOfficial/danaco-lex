#!/usr/bin/env python3
"""Paczki do tłumaczenia maszynowego tekstów obcych biblioteki — po 1000 dokumentów na pod.

Wejście: wykaz plików z tekstem obcym (kontrola `tozsamosc_plikow.py`, kody `jezyk-en|fr|de`).
Z każdego pliku bierze treść (po wierszu „Treść:”; w `pismiennictwo` cały plik), obcina doklejony
kod strony (skrypt Cloudflare, JavaScript), sprawdza, czy dokument nie ma już polskiej wersji
(wtedy go pomija i wypisuje), i tnie treść na fragmenty po akapitach, tak by każdy fragment
zmieścił się w jednym wywołaniu modelu razem z przekładem.

Biblioteki nie zmienia. Wynik: `<katalog>/paczka-NN.jsonl` (jeden dokument w wierszu), `SPIS.tsv`
(dokument → paczka, język, znaki, fragmenty) i `POMINIETE.tsv` (dokumenty z polską wersją).

    python-lex baza/tlumaczenie/przygotuj_paczki.py WYKAZ.tsv KATALOG [--na-paczke 1000]
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

BIBLIOTEKA = Path(__file__).resolve().parents[2] / "zrodla_biblioteka"
ZNAKOW_NA_FRAGMENT = 9_000
SLOWA = {
    "pl": {"się", "nie", "jest", "oraz", "przez", "dla", "lub", "który", "która", "które", "że",
           "na", "do", "od", "w", "z", "i", "sąd", "trybunał", "skarżący"},
    "en": {"the", "of", "and", "in", "is", "that", "for", "which", "by", "be", "this", "with",
           "was", "were", "applicant", "court"},
    "fr": {"le", "la", "les", "des", "et", "du", "une", "que", "dans", "est", "pour", "par", "qui",
           "aux", "sur", "requérant", "requérante"},
    "de": {"der", "die", "und", "das", "den", "von", "zu", "mit", "ist", "des", "nicht", "dem",
           "für", "auf"},
}
W_WYRAZ = re.compile(r"[a-ząćęłńóśźżäöüéèàâçêëîïôûùÿœæß]+")
# Doklejony na końcu kod strony HUDOC: skrypt wyzwania Cloudflare zaczyna się od „(function(){”.
W_SKRYPT = re.compile(r"\(function\(\)\{.*$", re.DOTALL)


def jezyki(tekst: str) -> Counter:
    licz: Counter = Counter()
    for w in W_WYRAZ.findall(tekst.lower()):
        for j, zbior in SLOWA.items():
            if w in zbior:
                licz[j] += 1
    return licz


def tresc_i_metryczka(sciezka: Path) -> tuple[str, str]:
    tekst = sciezka.read_text(encoding="utf-8", errors="replace")
    if sciezka.relative_to(BIBLIOTEKA).parts[0] == "pismiennictwo":
        return "", tekst
    poz = tekst.find("\nTreść:")
    if poz < 0:
        return "", tekst
    return tekst[:poz], tekst[poz + len("\nTreść:"):].lstrip("\n")


def _sklej(kawalki: list[str], lacznik: str) -> list[str]:
    """Skleja kolejne kawałki w porcje nie dłuższe od limitu (kawałek dłuższy zostaje sam)."""
    wynik, biezacy = [], ""
    for k in kawalki:
        if biezacy and len(biezacy) + len(lacznik) + len(k) > ZNAKOW_NA_FRAGMENT:
            wynik.append(biezacy)
            biezacy = k
        else:
            biezacy = k if not biezacy else biezacy + lacznik + k
    if biezacy:
        wynik.append(biezacy)
    return wynik


def fragmenty(tresc: str) -> list[str]:
    """Po akapitach; akapit dłuższy od limitu — po wierszach, wiersz dłuższy — po zdaniach.

    Kolejność tekstu zostaje, niczego się nie gubi: sklejenie fragmentów łącznikiem akapitu
    odtwarza treść z dokładnością do białych znaków na granicach.
    """
    jednostki: list[str] = []
    for akapit in re.split(r"\n\s*\n", tresc):
        if not akapit.strip():
            continue
        if len(akapit) <= ZNAKOW_NA_FRAGMENT:
            jednostki.append(akapit)
            continue
        wiersze: list[str] = []
        for wiersz in akapit.split("\n"):
            if len(wiersz) <= ZNAKOW_NA_FRAGMENT:
                wiersze.append(wiersz)
            else:
                wiersze.extend(_sklej(re.split(r"(?<=[.!?;])\s+", wiersz), " "))
        jednostki.extend(_sklej(wiersze, "\n"))
    return _sklej(jednostki, "\n\n")


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("wykaz", type=Path)
    a.add_argument("katalog", type=Path)
    a.add_argument("--na-paczke", type=int, default=1000)
    arg = a.parse_args()
    arg.katalog.mkdir(parents=True, exist_ok=True)
    dokumenty, pominiete = [], []
    for wiersz in arg.wykaz.read_text(encoding="utf-8").splitlines():
        wzgl = wiersz.split("\t")[0]
        sciezka = BIBLIOTEKA / wzgl
        if not sciezka.is_file():
            pominiete.append((wzgl, "brak-pliku"))
            continue
        _, tresc = tresc_i_metryczka(sciezka)
        tresc = W_SKRYPT.sub("", tresc).rstrip()
        licz = jezyki(tresc)
        obce = licz["en"] + licz["fr"] + licz["de"]
        # Dokument z polską wersją obok obcej (umowa dwujęzyczna, wyrok z tłumaczeniem MS):
        # polskich wyrazów funkcyjnych co najmniej 40 % obcych — przekładu nie potrzeba.
        if licz["pl"] >= 0.4 * max(obce, 1) and licz["pl"] >= 30:
            pominiete.append((wzgl, f"ma-polska-wersje pl={licz['pl']} obce={obce}"))
            continue
        jezyk = max(("en", "fr", "de"), key=lambda j: licz[j])
        dokumenty.append({"id": wzgl, "jezyk": jezyk, "znakow": len(tresc),
                          "fragmenty": fragmenty(tresc)})
    # Kolejność: najpierw orzeczenia i akty, potem piśmiennictwo; w obrębie — ścieżka.
    dokumenty.sort(key=lambda d: (d["id"].startswith("pismiennictwo"), d["id"]))
    spis = ["id\tpaczka\tjezyk\tznakow\tfragmentow"]
    for n in range(0, len(dokumenty), arg.na_paczke):
        nr = n // arg.na_paczke + 1
        with open(arg.katalog / f"paczka-{nr:02d}.jsonl", "w", encoding="utf-8") as f:
            for d in dokumenty[n:n + arg.na_paczke]:
                f.write(json.dumps(d, ensure_ascii=False) + "\n")
                spis.append(f"{d['id']}\t{nr}\t{d['jezyk']}\t{d['znakow']}\t{len(d['fragmenty'])}")
    (arg.katalog / "SPIS.tsv").write_text("\n".join(spis) + "\n", encoding="utf-8")
    (arg.katalog / "POMINIETE.tsv").write_text(
        "\n".join(f"{p}\t{w}" for p, w in pominiete) + "\n", encoding="utf-8")
    paczek = -(-len(dokumenty) // arg.na_paczke)
    print(f"dokumentów do tłumaczenia: {len(dokumenty)}, pominiętych: {len(pominiete)}, paczek: {paczek}")
    print("pominięte wg powodu:", Counter(w.split()[0] for _, w in pominiete))
    print("języki:", Counter(d["jezyk"] for d in dokumenty))
    print("fragmentów:", sum(len(d["fragmenty"]) for d in dokumenty),
          "znaków:", sum(d["znakow"] for d in dokumenty))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
