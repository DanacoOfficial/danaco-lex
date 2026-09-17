#!/usr/bin/env python3
"""Danaco LEX — jeden przebieg po wyciagu orzeczen.

Wyciag orzeczen wazy 9,5 GB w 432 plikach zst i rozpakowany nie miesci sie
w pamieci, a potrzebny jest trzem zadaniom naraz: indeksowi do dopasowania
powiazan linii orzeczniczych, tezom z bazy zastanej i tekstom orzeczen dla
bramki cytatu autotez GPU. Dlatego jeden przebieg liczy wszystko trzy razy
na raz — kazdy dodatkowy przebieg to kolejne 9,5 GB odczytu z dysku.

Wynik:
  idx-orz.sqlite      metryka kazdego orzeczenia (bez tresci)
  tezy-baza.jsonl     tezy zastane, po jednej linii na orzeczenie
  teksty-gpu.jsonl    tresc orzeczen, ktorych dotycza autotezy GPU
"""
from __future__ import annotations

import glob
import json
import multiprocessing as mp
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

PROJEKT = Path("/danaco/projekty/danaco-lex")
WYCIAG_ORZ = PROJEKT / "zrodla/03-orzecznictwo/korpus"
AUTOTEZY_GPU = PROJEKT / "zrodla/04-tezy/autotezy-gpu"
ROBOCZY = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/danaco-przebieg")


def id_gpu() -> set[int]:
    """Identyfikatory orzeczen, dla ktorych istnieja autotezy GPU.

    Nazwa pliku md to danaco_id — katalogi posrednie to tylko kubelki
    po pierwszych cyfrach, wiec czytamy same nazwy, nie zawartosc.
    """
    out: set[int] = set()
    for sciezka in AUTOTEZY_GPU.rglob("*.md"):
        trzon = sciezka.stem
        if trzon.isdigit():
            out.add(int(trzon))
    return out


def przetworz(zadanie: tuple[str, int, str]) -> tuple[int, int, int]:
    plik, nr, katalog_roboczy = zadanie
    gpu = ZBIOR_GPU
    rob = Path(katalog_roboczy)
    organ = Path(plik).parent.name

    con = sqlite3.connect(rob / f"idx-{nr:04d}.sqlite")
    con.execute("PRAGMA journal_mode=OFF")
    con.execute("PRAGMA synchronous=OFF")
    con.execute(
        "CREATE TABLE orz (danaco_id INTEGER, id_bazy INTEGER, lex_nr TEXT,"
        " sygnatura TEXT, sygnatura_norm TEXT, organ TEXT, sad_typ TEXT,"
        " sad_norm TEXT, dziedzina TEXT, rodzaj TEXT, data_wyroku TEXT,"
        " znakow_tekstu INTEGER, ma_teze INTEGER)"
    )
    bufor = []
    n = nt = ng = 0

    with open(rob / f"tezy-{nr:04d}.jsonl", "w", encoding="utf-8") as ft, \
         open(rob / f"teksty-gpu-{nr:04d}.jsonl", "w", encoding="utf-8") as fg:
        proc = subprocess.Popen(["zstd", "-dc", plik], stdout=subprocess.PIPE)
        # czytamy strumieniowo linia po linii; podzial na wiersze robi sam
        # iterator pliku po b"\n", wiec U+0085 i U+2028 w tresci orzeczenia
        # nie rozrywaja rekordu JSON tak, jak zrobilby to splitlines()
        for surowa in proc.stdout:
            if not surowa.strip():
                continue
            d = json.loads(surowa.decode("utf-8"))
            n += 1
            danaco_id = d.get("danaco_id")
            tekst = d.get("tekst") or ""
            teza = (d.get("teza") or "").strip()
            bufor.append((
                danaco_id, d.get("id"), d.get("lex_nr"), d.get("sygnatura"),
                d.get("sygnatura_norm"), organ, d.get("sad_typ"),
                d.get("sad_norm"), d.get("dziedzina"), d.get("rodzaj"),
                d.get("data_wyroku"), len(tekst), 1 if teza else 0,
            ))
            if len(bufor) >= 5000:
                con.executemany(
                    "INSERT INTO orz VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", bufor)
                bufor.clear()
            if teza:
                nt += 1
                ft.write(json.dumps({
                    "danaco_id": danaco_id, "id_bazy": d.get("id"),
                    "lex_nr": d.get("lex_nr"), "sygnatura": d.get("sygnatura"),
                    "sygnatura_norm": d.get("sygnatura_norm"),
                    "organ": organ, "sad_typ": d.get("sad_typ"),
                    "sad_norm": d.get("sad_norm"),
                    "dziedzina": d.get("dziedzina"),
                    "rodzaj": d.get("rodzaj"),
                    "data_wyroku": d.get("data_wyroku"),
                    "tytul": d.get("tytul"),
                    "teza": teza,
                    "teza_pochodna": d.get("teza_pochodna"),
                    "zrodlo": d.get("zrodlo"),
                    "znakow_tekstu": len(tekst),
                }, ensure_ascii=False) + "\n")
            if danaco_id in gpu and tekst:
                ng += 1
                fg.write(json.dumps({
                    "danaco_id": danaco_id, "sygnatura": d.get("sygnatura"),
                    "tekst": tekst,
                }, ensure_ascii=False) + "\n")
        proc.stdout.close()
        proc.wait()

    if bufor:
        con.executemany("INSERT INTO orz VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", bufor)
    con.commit()
    con.close()
    return n, nt, ng


ZBIOR_GPU: set[int] = set()


def start(gpu: set[int]) -> None:
    global ZBIOR_GPU
    ZBIOR_GPU = gpu


def main() -> None:
    ROBOCZY.mkdir(parents=True, exist_ok=True)
    gpu = id_gpu()
    print(f"orzeczen z autotezami GPU: {len(gpu)}", flush=True)

    pliki = sorted(glob.glob(str(WYCIAG_ORZ / "*" / "*.jsonl.zst")))
    print(f"plikow wyciagu: {len(pliki)}", flush=True)
    zadania = [(p, i, str(ROBOCZY)) for i, p in enumerate(pliki)]

    n = nt = ng = 0
    with mp.Pool(8, initializer=start, initargs=(gpu,)) as pula:
        for i, (a, b, c) in enumerate(pula.imap_unordered(przetworz, zadania)):
            n += a; nt += b; ng += c
            if i % 25 == 0:
                print(f"  {i}/{len(pliki)} orzeczen={n} tez={nt} tekstow={ng}",
                      flush=True)

    print(f"scalanie: orzeczen={n} tez={nt} tekstow_gpu={ng}", flush=True)

    # scalenie indeksow w jeden plik — dopasowanie powiazan linii wymaga
    # wyszukiwania po lex_nr i sygnaturze w calym zbiorze, nie w kawalku
    cel = ROBOCZY / "idx-orz.sqlite"
    if cel.exists():
        cel.unlink()
    con = sqlite3.connect(cel)
    con.execute("PRAGMA journal_mode=OFF")
    con.execute("PRAGMA synchronous=OFF")
    con.execute(
        "CREATE TABLE orz (danaco_id INTEGER, id_bazy INTEGER, lex_nr TEXT,"
        " sygnatura TEXT, sygnatura_norm TEXT, organ TEXT, sad_typ TEXT,"
        " sad_norm TEXT, dziedzina TEXT, rodzaj TEXT, data_wyroku TEXT,"
        " znakow_tekstu INTEGER, ma_teze INTEGER)"
    )
    for czesc in sorted(ROBOCZY.glob("idx-[0-9]*.sqlite")):
        con.execute("ATTACH DATABASE ? AS cz", (str(czesc),))
        con.execute("INSERT INTO orz SELECT * FROM cz.orz")
        con.commit()
        con.execute("DETACH DATABASE cz")
        czesc.unlink()
    con.execute("CREATE INDEX i_lex ON orz(lex_nr)")
    con.execute("CREATE INDEX i_syg ON orz(sygnatura_norm)")
    con.execute("CREATE INDEX i_syg2 ON orz(sygnatura)")
    con.execute("CREATE INDEX i_dan ON orz(danaco_id)")
    con.commit()
    print("indeks gotowy:", con.execute("SELECT COUNT(*) FROM orz").fetchone()[0],
          flush=True)
    con.close()

    for wzor, cel_nazwa in (("tezy-[0-9]*.jsonl", "tezy-baza.jsonl"),
                            ("teksty-gpu-[0-9]*.jsonl", "teksty-gpu.jsonl")):
        with open(ROBOCZY / cel_nazwa, "w", encoding="utf-8") as w:
            for czesc in sorted(ROBOCZY.glob(wzor)):
                with open(czesc, encoding="utf-8") as r:
                    for linia in r:
                        w.write(linia)
                czesc.unlink()
    print("koniec", flush=True)


if __name__ == "__main__":
    main()
