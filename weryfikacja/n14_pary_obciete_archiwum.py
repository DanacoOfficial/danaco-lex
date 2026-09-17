#!/usr/bin/env python3
"""N14: 6 266 par uciętych zrzutów `archiwum-danaco` pozostawionych poza deduplikacją WSA/NSA.

Sprawdzamy wprost: czy krótsza treść jest dosłownym początkiem dłuższej. Jeżeli tak — para jest
duplikatem urwanego zrzutu i zostaje oznaczona; jeżeli nie — zostaje z powodem rozbieżności.
Bieg dwuprzebiegowy: najpierw skrót początku 256 znaków korpusu (kandydaci na prefiks muszą go
mieć identyczny), potem odczyt samych kandydatów i porównanie pełnych korpusów.
Wejście tylko do odczytu, wynik w naprawa/N14-v1/.
"""
import collections
import hashlib
import json
import multiprocessing
import os
import subprocess
import sys
import unicodedata

ORZECZENIA = "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/korpus"
WYNIK = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/N14-v1"
ORGANY = ["WSA", "NSA"]
PROG_PREFIKSU = 100                               # niżej prefiks niczego nie dowodzi (próg kadłubka)


def korpus(tekst):
    """Korpus liczony jak przy deduplikacji: od znacznika „Sentencja", bez nagłówka zrzutu."""
    t = tekst or ""
    i = t.find("Sentencja")
    if i >= 0:
        t = t[i + len("Sentencja"):]
    t = unicodedata.normalize("NFKC", t).lower()
    return "".join(z for z in t if z.isalnum())


def pliki():
    for organ in ORGANY:
        kat = os.path.join(ORZECZENIA, organ)
        for nazwa in sorted(os.listdir(kat)):
            if nazwa.endswith(".jsonl.zst"):
                yield organ, os.path.join(kat, nazwa)


def przebieg1(zadanie):
    organ, sciezka = zadanie
    wynik = []
    we = subprocess.Popen(["zstd", "-dcq", sciezka], stdout=subprocess.PIPE)
    for w in we.stdout:
        r = json.loads(w)
        k = korpus(r.get("tekst"))
        if len(k) < PROG_PREFIKSU:
            continue
        wynik.append((r.get("sygnatura_norm") or r.get("sygnatura") or "",
                      hashlib.blake2b(k[:256].encode(), digest_size=8).hexdigest(),
                      int(r.get("danaco_id") or 0), len(k), r.get("zrodlo"), organ,
                      os.path.basename(sciezka)))
    we.stdout.close()
    return wynik


def przebieg2(zadanie):
    organ, sciezka, chciane = zadanie
    wynik = {}
    we = subprocess.Popen(["zstd", "-dcq", sciezka], stdout=subprocess.PIPE)
    for w in we.stdout:
        r = json.loads(w)
        did = int(r.get("danaco_id") or 0)
        if did in chciane:
            wynik[did] = korpus(r.get("tekst"))
    we.stdout.close()
    return wynik


def main():
    os.makedirs(WYNIK, exist_ok=True)
    licz = collections.Counter()
    grupy = collections.defaultdict(list)
    with multiprocessing.Pool(6) as pula:
        for czesc in pula.imap_unordered(przebieg1, list(pliki())):
            for syg, skrot, did, dlugosc, zrodlo, organ, plik in czesc:
                licz["rekordow"] += 1
                grupy[(syg, skrot)].append((did, dlugosc, zrodlo, organ, plik))
    kandydaci = {k: v for k, v in grupy.items() if len(v) > 1 and len(set(d for d, *_ in v)) > 1}
    grupy.clear()
    chciane = collections.defaultdict(set)
    for wpisy in kandydaci.values():
        for did, _, _, organ, plik in wpisy:
            chciane[(organ, os.path.join(ORZECZENIA, organ, plik))].add(did)
    licz["grup-kandydatow"] = len(kandydaci)
    licz["rekordow-kandydatow"] = sum(len(v) for v in chciane.values())
    print(json.dumps(dict(licz), ensure_ascii=False), flush=True)

    teksty = {}
    with multiprocessing.Pool(6) as pula:
        for czesc in pula.imap_unordered(
                przebieg2, [(o, s, d) for (o, s), d in chciane.items()]):
            teksty.update(czesc)

    f = open(os.path.join(WYNIK, "pary-obciete-archiwum.jsonl"), "w", encoding="utf-8")
    rozklad = collections.Counter()
    for (syg, _), wpisy in kandydaci.items():
        wpisy = sorted(set(wpisy), key=lambda x: x[1])
        for i, (did_a, dl_a, zr_a, org_a, pl_a) in enumerate(wpisy):
            for did_b, dl_b, zr_b, org_b, pl_b in wpisy[i + 1:]:
                if did_a == did_b:
                    continue
                ta, tb = teksty.get(did_a, ""), teksty.get(did_b, "")
                if not ta or not tb:
                    continue
                licz["par-sprawdzonych"] += 1
                if ta == tb:
                    ocena = "tresc-identyczna"
                elif tb.startswith(ta):
                    ocena = "krotsza-jest-prefiksem-dluzszej"
                else:
                    ocena = "rozbiezne-poza-poczatkiem"
                archiwum = "archiwum-danaco" in (str(zr_a), str(zr_b))
                rozklad[ocena + "|" + ("archiwum-danaco" if archiwum else "inne-kanaly")] += 1
                if ocena == "rozbiezne-poza-poczatkiem":
                    continue
                f.write(json.dumps({
                    "sygnatura_norm": syg,
                    "danaco_id_krotszy": did_a, "znakow_krotszy": dl_a, "zrodlo_krotszy": zr_a,
                    "danaco_id_dluzszy": did_b, "znakow_dluzszy": dl_b, "zrodlo_dluzszy": zr_b,
                    "organ": org_a, "plik_krotszy": pl_a, "plik_dluzszy": pl_b,
                    "ocena": ocena,
                    "oznaczenie": "duplikat-obciety-zrzut",
                    "duplikat_do": did_b,
                }, ensure_ascii=False) + "\n")
                licz["par-oznaczonych-duplikatem"] += 1
    f.close()
    json.dump({
        "opis": "N14 — pary uciętych zrzutów: krótsza treść jako dosłowny początek dłuższej",
        "uwaga": "korpus od znacznika „Sentencja", NFKC, małe litery, same znaki alfanumeryczne; "
                 "grupowanie po sygnaturze znormalizowanej i skrócie pierwszych 256 znaków korpusu",
        "prog_dlugosci_korpusu": PROG_PREFIKSU,
        "liczniki": dict(licz), "rozklad_ocen": dict(rozklad),
    }, open(os.path.join(WYNIK, "METRYKA-N14-pary-obciete.json"), "w", encoding="utf-8"),
        ensure_ascii=False, indent=1)
    print(json.dumps(dict(licz), ensure_ascii=False))
    print(json.dumps(dict(rozklad), ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
