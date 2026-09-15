"""Liczby rekordów uzupełnień P13 i pokrycie e-mail/telefon w wykazie 2026-09-14 przed i po uzupełnieniu."""
import csv
import json
import os
import sys
from collections import Counter

from wspolne import WYJSCIE

WYKAZ = "/danaco/projekty/danaco-lex/zrodla/instytucje/wykazy-20260914"
csv.field_size_limit(sys.maxsize)


def jsonl(plik):
    p = os.path.join(WYJSCIE, plik)
    return [json.loads(l) for l in open(p, encoding="utf-8")] if os.path.exists(p) else []


def main():
    for plik in sorted(os.listdir(WYJSCIE)):
        print(f"{plik}: {sum(1 for _ in open(os.path.join(WYJSCIE, plik)))}")
    adw = jsonl("adwokaci.jsonl")
    print(f"adwokaci karty: {len(adw)}, z e-mailem {sum(1 for a in adw if a.get('email'))}, "
          f"z telefonem {sum(1 for a in adw if any(m['telefony'] for m in a['miejsca_wykonywania']))}")
    bip = {}
    for r in jsonl("emaile_z_bip.jsonl"):
        if r.get("email"):
            bip[r["klucz_rekordu"]] = r
    razem = Counter()
    for plik in ("jednostki.tsv", "urzedy.tsv"):
        for r in csv.DictReader(open(f"{WYKAZ}/{plik}", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
            razem["n"] += 1
            razem["email_przed"] += bool(r["email"])
            razem["email_po"] += bool(r["email"]) or f"{plik}:{r['id']}" in bip
            razem["tel_przed"] += bool(r["telefon"])
    print(json.dumps(razem))
    print("e-mail z BIP wg rodzaju:", dict(Counter(r["rodzaj"] for r in bip.values()).most_common(15)))


if __name__ == "__main__":
    main()
