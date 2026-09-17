#!/usr/bin/env python3
"""Bilans pobrania: ile pozycji niesie wykaz, ile lezy na dysku, czego brakuje."""
import glob
import json
import os
import sys

CEL = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne"


def stan(katalog, p):
    rok = p.get("Year")
    ksiega = p.get("JournalNumber") or 0
    trzon = f"{p['Position']:05d}" if not ksiega else f"{ksiega}-{p['Position']:05d}"
    kat = f"{katalog}/{rok}"
    if os.path.exists(f"{kat}/{trzon}.html"):
        return "html"
    if os.path.exists(f"{kat}/{trzon}.pdf"):
        return "pdf"
    if ksiega and os.path.exists(f"{kat}/_ksiegi/{ksiega:04d}.pdf"):
        return "ksiega"
    return "brak"


def main():
    dzial = sys.argv[1] if len(sys.argv) > 1 else "nadzorcze"
    suma = {}
    print(f"{'wydawca':24}{'wykaz':>8}{'html':>8}{'pdf':>8}{'ksiega':>8}{'brak':>8}")
    for plik in sorted(glob.glob(f"{CEL}/{dzial}/*/_wykaz.json")):
        katalog = os.path.dirname(plik)
        with open(plik) as f:
            wykaz = json.load(f)
        licz = {}
        for p in wykaz["pozycje"]:
            s = stan(katalog, p)
            licz[s] = licz.get(s, 0) + 1
            suma[s] = suma.get(s, 0) + 1
        print(
            f"{wykaz['wojewodztwo']:24}{len(wykaz['pozycje']):>8}"
            f"{licz.get('html', 0):>8}{licz.get('pdf', 0):>8}"
            f"{licz.get('ksiega', 0):>8}{licz.get('brak', 0):>8}"
        )
    print(f"{'RAZEM':24}{sum(suma.values()):>8}{suma.get('html', 0):>8}"
          f"{suma.get('pdf', 0):>8}{suma.get('ksiega', 0):>8}{suma.get('brak', 0):>8}")


if __name__ == "__main__":
    main()
