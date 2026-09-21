#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Odbudowa powiazan akt zmieniajacy -> akt zmieniany z rejestru ELI Sejmu.

Zrodlo: zrodla_biblioteka/akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json,
pole references. Zapis wylacznie addytywny, oba akty rozpoznane po ELI.

Tryby: probe (bez zapisu) | zaladuj
"""
import json, sys, os, collections
import psycopg

DSN = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
REJESTR = "/danaco/projekty/danaco-lex/zrodla_biblioteka/akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json"
BIEG = "powiazania-eli-2026-09-16"
BRAKI = "/danaco/projekty/danaco-lex/kontrola/brakujace-akty-zmieniajace.tsv"

# kategoria -> (rola, kierunek) ; kierunek 'wychodzi' = wlasciciel wpisu jest akt_id
KATEGORIE = {
    "Akty zmienione":            ("zmienia", "wychodzi"),
    "Akty zmieniające":          ("zmienia", "przychodzi"),
    "Tekst jednolity dla aktu":  ("tekst-jednolity", "wychodzi"),
    "Inf. o tekście jednolitym": ("tekst-jednolity", "przychodzi"),
}


def wczytaj_rejestr():
    with open(REJESTR, encoding="utf-8") as f:
        return json.load(f)


def mapy(cur):
    cur.execute("SELECT eli, id FROM akty.akt")
    eli2id = dict(cur.fetchall())
    cur.execute("SELECT eli, pozycje_lancucha FROM akty.akt WHERE pozycje_lancucha <> '[]'::jsonb")
    ogniwo2macierz = {}
    for eli, lan in cur.fetchall():
        macierz = None
        for it in lan:
            if it.get("rola") == "akt macierzysty":
                macierz = it.get("eli"); break
        macierz = macierz or eli
        for it in lan:
            e = it.get("eli")
            if e:
                ogniwo2macierz.setdefault(e, macierz)
        ogniwo2macierz.setdefault(eli, macierz)
    return eli2id, ogniwo2macierz


def main():
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    rej = wczytaj_rejestr()
    con = psycopg.connect(DSN)
    cur = con.cursor()
    eli2id, ogn = mapy(cur)

    # krawedzie logiczne: (eli_zmieniajacego, eli_celu_surowy, rola)
    kraw = set()
    for wlasciciel, meta in rej.items():
        for kat, lst in (meta.get("references") or {}).items():
            trafienie = KATEGORIE.get(kat)
            if not trafienie:
                continue
            rola, kier = trafienie
            for poz in lst:
                inny = poz.get("id")
                if not inny:
                    continue
                if kier == "wychodzi":
                    kraw.add((wlasciciel, inny, rola))
                else:
                    kraw.add((inny, wlasciciel, rola))

    cur.execute("SELECT akt_id, akt_macierzysty_id, rola FROM akty.powiazanie_aktu")
    istnieje = set(cur.fetchall())

    do_zapisu = []
    brak_zmieniajacego = collections.Counter()
    brak_celu = 0
    petle = 0
    watpliwe = []
    widziane = set()
    for eli_a, eli_b, rola in kraw:
        aid = eli2id.get(eli_a)
        if aid is None:
            brak_zmieniajacego[eli_a] += 1
            continue
        cel_eli = ogn.get(eli_b, eli_b)
        bid = eli2id.get(cel_eli) or eli2id.get(eli_b)
        if bid is None:
            brak_celu += 1
            continue
        if aid == bid:
            petle += 1
            watpliwe.append((eli_a, eli_b, rola))
            continue
        klucz = (aid, bid, rola)
        if klucz in istnieje or klucz in widziane:
            continue
        widziane.add(klucz)
        do_zapisu.append((aid, bid, rola, eli_b))

    print(f"krawedzi z rejestru: {len(kraw)}")
    print(f"do zapisu: {len(do_zapisu)}  juz w bazie/duplikaty: {len(kraw)-len(do_zapisu)-sum(brak_zmieniajacego.values())-brak_celu-petle}")
    print(f"brak aktu zmieniajacego w bazie: {sum(brak_zmieniajacego.values())} ({len(brak_zmieniajacego)} elid)")
    print(f"brak aktu celu w bazie: {brak_celu}  petle: {petle}")

    # lista brakujacych aktow zmieniajacych z metryka z rejestru
    with open(BRAKI, "w", encoding="utf-8") as f:
        f.write("eli\tpublikator\trok\tpozycja\ttyp\tstatus\ttytul\tkrawedzi\n")
        for eli, n in sorted(brak_zmieniajacego.items(), key=lambda x: -x[1]):
            m = rej.get(eli) or {}
            pub, rok, poz = (eli.split("/") + ["", "", ""])[:3]
            tyt = (m.get("title") or "").replace("\t", " ").replace("\n", " ")
            f.write(f"{eli}\t{pub}\t{rok}\t{poz}\t{m.get('type','')}\t{m.get('status','')}\t{tyt}\t{n}\n")
    print(f"lista brakow: {BRAKI}")

    if tryb != "zaladuj":
        return

    if watpliwe:
        cur.executemany(
            """INSERT INTO wspolne.kolejka_reczna (etap, schemat, tabela, powod, dane)
               VALUES ('powiazania-eli','akty','powiazanie_aktu',
                       'odeslanie wskazuje na wlasny lancuch aktu — kierunek nierozstrzygalny', %s)""",
            [(json.dumps({"eli_zrodla": a, "eli_celu": b, "rola": r}),) for a, b, r in watpliwe])
        con.commit()

    cur.execute("""INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, wejscie, metryka)
                   VALUES ('powiazania-eli','baza/ladowanie/powiazania_eli.py', now(), %s, %s)
                   RETURNING id""",
                (len(kraw), json.dumps({"bieg": BIEG, "zrodlo": "eli-rejestr-2026"})))
    bieg_id = cur.fetchone()[0]
    con.commit()

    zapisane = 0
    PARTIA = 5000
    for i in range(0, len(do_zapisu), PARTIA):
        part = do_zapisu[i:i + PARTIA]
        cur.executemany(
            """INSERT INTO akty.powiazanie_aktu
                 (akt_id, akt_macierzysty_id, rola, pewnosc, zrodlo_odnosnika, eli_odnosnika)
               VALUES (%s, %s, %s, 1.000, 'eli-rejestr:references', %s)
               ON CONFLICT (akt_id, akt_macierzysty_id, rola) DO NOTHING""",
            part)
        zapisane += cur.rowcount if cur.rowcount and cur.rowcount > 0 else len(part)
        con.commit()
        print(f"  partia {i//PARTIA+1}: {i+len(part)}/{len(do_zapisu)}", file=sys.stderr)

    cur.execute("""UPDATE wspolne.dziennik_biegow
                   SET koniec = now(), wyjscie = %s, odrzucone = %s, wynik = 'ok',
                       metryka = metryka || %s::jsonb
                   WHERE id = %s""",
                (len(do_zapisu), sum(brak_zmieniajacego.values()) + brak_celu + petle,
                 json.dumps({"cofniecie": "DELETE FROM akty.powiazanie_aktu WHERE zrodlo_odnosnika = 'eli-rejestr:references'",
                             "brak_zmieniajacego": sum(brak_zmieniajacego.values()),
                             "brak_celu": brak_celu, "petle": petle}),
                 bieg_id))
    con.commit()
    print(f"zapisano {len(do_zapisu)} powiazan, bieg {bieg_id}")


if __name__ == "__main__":
    main()
