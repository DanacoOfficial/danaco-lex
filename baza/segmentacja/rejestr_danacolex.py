#!/usr/bin/env python3
"""Rejestr numerów DanacoLex policzony z plików źródłowych, bez PostgreSQL.

Plan rozdz. 10.2 wymaga kolejności powtarzalnej — akty po `eli`, jednostki po
`(eli, pozycja w akcie)`, tezy po numerze orzeczenia, linie po `id`, komentarze po
`(jednostka, publikacja)` — więc numery są takie same niezależnie od tego, czy nadaje
je sekwencja bazy, czy ten skrypt. Dzięki temu etap 10 nie czeka na bazę: wynik jest
gotowy do `COPY` do `wspolne.indeks`.

Orzeczenia zachowują `danaco_id` z wykazu v4 (zakres 100 001 – 170 381 446).
Pozostałe byty dostają numery od 170 512 181 wzwyż, w kolejności z planu.
Wyjście: zrodla/wyciag/indeks-danacolex.tsv  (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
"""
import glob
import json
import subprocess
import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
WYCIAG = KORZEN / "zrodla_biblioteka" / "wyciag"
WYJSCIE = WYCIAG / "indeks-danacolex.tsv"
START = 170_512_181


def czytaj_zst(sciezka: Path):
    proc = subprocess.Popen(["zstdcat", str(sciezka)], stdout=subprocess.PIPE)
    for bajty in proc.stdout:
        if bajty.strip():
            yield json.loads(bajty)
    proc.wait()


def czytaj_jsonl(sciezka: Path):
    with sciezka.open(encoding="utf-8") as f:
        for linia in f:
            if linia.strip():
                yield json.loads(linia)


def main() -> int:
    wiersze = []
    stat = {}

    # 1. Orzeczenia — numer zachowany z wykazu v4, bez zmian.
    n = 0
    for r in czytaj_jsonl(WYCIAG / "orzeczenia-wykaz-v4.jsonl"):
        nr = r.get("danaco_id")
        if nr is None:
            continue
        wiersze.append((int(nr), "orzeczenie", "orzecznictwo", "orzeczenie", int(nr), f"/orzeczenia/{nr}"))
        n += 1
    stat["orzeczenie"] = n
    print(f"orzeczenia: {n}", flush=True)

    nastepny = START

    def nadaj(rodzaj, schemat, tabela, klucz, adres):
        nonlocal nastepny
        wiersze.append((nastepny, rodzaj, schemat, tabela, klucz, adres))
        nastepny += 1

    # 2. Akty — kolejność po `eli`.
    akty = [r for r in czytaj_jsonl(WYCIAG / "akty-wykaz.jsonl") if r.get("eli")]
    akty.sort(key=lambda r: r["eli"])
    for i, r in enumerate(akty):
        nadaj("akt", "akty", "akt", i + 1, f"/akty/{r['eli']}")
    stat["akt"] = len(akty)
    print(f"akty: {len(akty)}", flush=True)

    # 3. Jednostki — kolejność po (eli aktu, pozycja w akcie).
    #
    # UWAGA — `klucz` jednostki to identyfikator **z pliku źródłowego**
    # (`artykuly.*.jsonl.zst`), a nie `akty.jednostka.id`. Ten drugi powstaje
    # dopiero przy `COPY` jako `GENERATED ALWAYS AS IDENTITY`, w porządku
    # `(eli, numer_kanon)`. Oba zbiory są gęste od 1 w górę, więc blok
    # `przejmij-jednostka` z `baza/indeksy/10-numer-nadanie.sql` zestawi je bez
    # jednego nietrafionego wiersza — i przypisze każdej jednostce cudzy adres.
    # Tak powstała wada z 15.09: 365 480 z 374 584 adresów wskazywało inny akt
    # (poz. 20 w STAN-BUDOWY.md). Akty tej wady nie mają, bo ich `klucz` liczy
    # się po `eli`, czyli w tym samym porządku, w jakim baza nadaje `akt.id`.
    #
    # Wniosek: gdy `akty.jednostka` jest już wczytana, źródłem adresu jest baza,
    # nie ten plik. Przeliczenie adresów robi `baza/napraw_adresy_jednostek.py`.
    skrot_eli = {}
    p = WYCIAG / "wektory" / "skrot-eli.json"
    if p.exists():
        skrot_eli = json.loads(p.read_text(encoding="utf-8"))
    jedn = []
    for plik in sorted(glob.glob(str(WYCIAG / "artykuly" / "artykuly.000[1-5].jsonl.zst"))):
        for r in czytaj_zst(Path(plik)):
            skrot = r.get("akt_skrot") or ""
            eli = skrot if skrot.startswith("DU/") else skrot_eli.get(skrot, skrot)
            jedn.append((eli or "~", int(r.get("pozycja") or 0), int(r["id"]),
                         (r.get("numer_kanon") or r.get("numer") or "")))
    jedn.sort(key=lambda t: (t[0], t[1], t[2]))
    # Adres trwały musi rozwiązywać się do jednego bytu. Ten sam (akt, numer artykułu)
    # potrafi wystąpić wiele razy — ta sama ustawa pod dwoma zapisami skrótu, wersje aktu,
    # powtórzone jednostki. Pierwsze wystąpienie dostaje adres czysty, kolejne z kluczem
    # jednostki; kolejność jest posortowana, więc przypisanie jest powtarzalne.
    widziane: dict[str, int] = {}
    for eli, _, jid, numer in jedn:
        podstawa = f"/akty/{eli}/art-{numer}" if numer else f"/akty/{eli}/jednostka-{jid}"
        widziane[podstawa] = widziane.get(podstawa, 0) + 1
        adres = podstawa if widziane[podstawa] == 1 else f"{podstawa}/j-{jid}"
        nadaj("jednostka", "akty", "jednostka", jid, adres)
    stat["jednostka"] = len(jedn)
    print(f"jednostki: {len(jedn)}", flush=True)

    # 4. Tezy — kolejność po numerze orzeczenia, potem po teza_id.
    tezy = []
    for r in czytaj_jsonl(WYCIAG / "naprawa" / "tezy-zebrane.jsonl"):
        tezy.append((int(r.get("danaco_id") or 0), str(r.get("teza_id") or "")))
    tezy.sort()
    for i, (orz, tid) in enumerate(tezy):
        nadaj("teza", "pismiennictwo", "teza", i + 1, f"/tezy/{nastepny}")
    stat["teza"] = len(tezy)
    print(f"tezy: {len(tezy)}", flush=True)

    # 5. Autotezy z podów — tylko publikowane (decyzja 35: wstrzymane nie wchodzą).
    auto = []
    p = WYCIAG / "naprawa" / "autotezy-komplet-20260915.jsonl"
    if p.exists():
        for r in czytaj_jsonl(p):
            if r.get("do_ponownej_ekstrakcji") is True:
                continue
            auto.append(int(r.get("danaco_id") or 0))
    auto.sort()
    for i, orz in enumerate(auto):
        nadaj("autoteza", "pismiennictwo", "autoteza", i + 1, f"/autotezy/{nastepny}")
    stat["autoteza"] = len(auto)
    print(f"autotezy: {len(auto)}", flush=True)

    # 6. Linie — kolejność po id źródłowym.
    linie = sorted(int(r.get("id") or 0) for r in czytaj_zst(WYCIAG / "pismiennictwo" / "linie.0001.jsonl.zst"))
    for lid in linie:
        nadaj("linia", "pismiennictwo", "linia", lid, f"/linie/{nastepny}")
    stat["linia"] = len(linie)
    print(f"linie: {len(linie)}", flush=True)

    # 7. Komentarze — stara baza i zakup 2026, kolejność po (kodeks, artykuł, publikacja).
    kom = []
    for nazwa in ("komentarze.0001.jsonl.zst", "komentarze-zakup-2026.jsonl.zst"):
        p = WYCIAG / "pismiennictwo" / nazwa
        if not p.exists():
            continue
        for r in czytaj_zst(p):
            kom.append((str(r.get("kodeks") or ""), str(r.get("numer_artykulu") or ""),
                        str(r.get("publikacja") or ""), str(r.get("id") or "")))
    kom.sort()
    for i, _ in enumerate(kom):
        nadaj("komentarz", "pismiennictwo", "komentarz", i + 1, f"/komentarze/{nastepny}")
    stat["komentarz"] = len(kom)
    print(f"komentarze: {len(kom)}", flush=True)

    with WYJSCIE.open("w", encoding="utf-8") as f:
        f.write("nr\trodzaj\tschemat\ttabela\tklucz\tadres_trwaly\n")
        for w in wiersze:
            f.write("\t".join(str(x) for x in w) + "\n")
    nry = {w[0] for w in wiersze}
    adr = {w[5] for w in wiersze}
    metryka = {"bytow": len(wiersze), "unikalnych_nr": len(nry), "kolizji": len(wiersze) - len(nry),
               "unikalnych_adresow": len(adr), "kolizji_adresu": len(wiersze) - len(adr),
               "min_nr": min(nry), "max_nr": max(nry), "per_rodzaj": stat,
               "pierwszy_nadany": START, "ostatni_nadany": nastepny - 1, "wyjscie": str(WYJSCIE)}
    (WYCIAG / "METRYKA-indeks-danacolex.json").write_text(
        json.dumps(metryka, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(metryka, ensure_ascii=False, indent=1), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
