#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Wczytanie do akty.akt_tekst treści aktów leżących już w składzie tekstowym.

Materiał jest na dysku — brakuje wyłącznie wczytania. Postać urzędową rozstrzyga
wykaz pochodzenia (zrodla/00-tekst-jednolity/POCHODZENIE.tsv) po katalogu źródłowym:
eli-T → tekst jednolity, reszta → tekst ogłoszony. Materiał eli-U to tekst
ujednolicony rejestru ELI — nikt go nie ogłosił, więc do `akty.akt_tekst` nie
wchodzi (dokumentacja/POSTACIE-TEKSTU.md) i bieg go pomija.
Gdy pliku nie ma w wykazie, przyjmowana jest postać domyślna pozycji dziennika,
czyli tekst ogłoszony.

Zapis addytywny, partiami z commitem. Tryby: probe | zaladuj
"""
import json, os, sys, collections
import psycopg

DSN = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
KOREN = "/danaco/projekty/danaco-lex"
SKLAD = f"{KOREN}/zrodla/00-tekst-jednolity"
POCHODZENIE = f"{SKLAD}/POCHODZENIE.tsv"
BIEG = "teksty-ze-skladu-2026-09-16"
PARTIA = 300

POSTAC_KATALOG = {"eli-T": "tekst jednolity"}
# Materiał tych katalogów nie jest tekstem ogłoszonym pod pozycją dziennika.
KATALOGI_POZA_SKLADEM = ("eli-U",)
NARZEDZIE = {"kopia": "kopia gotowego tekstu z API ELI",
             "pandoc": "pandoc z postaci HTML API ELI",
             "pdftotext": "pdftotext z postaci PDF API ELI",
             "soffice": "soffice"}


def sciezka(eli):
    pub, rok, poz = eli.split("/")
    kat = "DzU" if pub == "DU" else pub
    return f"{SKLAD}/{kat}/{rok}/{kat}_{rok}_{poz}.txt"


def wykaz_pochodzenia():
    """nazwa pliku -> (postac, sposob_wydobycia)"""
    mapa = {}
    if not os.path.exists(POCHODZENIE):
        return mapa
    with open(POCHODZENIE, encoding="utf-8", errors="replace") as f:
        for wiersz in f:
            czesci = wiersz.rstrip("\n").split("\t")
            if len(czesci) < 3 or not czesci[0].startswith(("DzU_", "MP_")):
                continue
            nazwa, zrodlo, narzedzie = czesci[0], czesci[1], czesci[2]
            if any(f"/{k}/" in zrodlo for k in KATALOGI_POZA_SKLADEM):
                mapa[nazwa] = (None, None)
                continue
            postac = "tekst ogloszony"
            sposob = NARZEDZIE.get(narzedzie, narzedzie or None)
            for znacznik, nazwa_postaci in POSTAC_KATALOG.items():
                if f"/{znacznik}/" in zrodlo:
                    postac = nazwa_postaci
                    break
            if "/eli-O-ocr/" in zrodlo:
                sposob = "ocr"
            mapa[nazwa] = (postac, sposob)
    return mapa


def main():
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    poch = wykaz_pochodzenia()
    con = psycopg.connect(DSN)
    cur = con.cursor()
    cur.execute("""SELECT a.id, a.eli FROM akty.akt a
                   LEFT JOIN akty.akt_tekst t ON t.akt_id = a.id
                   WHERE t.akt_id IS NULL""")
    brak = cur.fetchall()

    z_plikiem, bez_pliku = [], []
    for aid, eli in brak:
        p = sciezka(eli)
        (z_plikiem if os.path.exists(p) and os.path.getsize(p) > 0 else bez_pliku).append((aid, eli, p))

    rozklad = collections.Counter(
        poch.get(os.path.basename(p), ("tekst ogloszony", None))[0] for _, _, p in z_plikiem)
    z_wykazu = sum(1 for _, _, p in z_plikiem if os.path.basename(p) in poch)
    print(f"aktow bez wiersza w akty.akt_tekst: {len(brak)}")
    print(f"  z plikiem w skladzie: {len(z_plikiem)}   bez pliku: {len(bez_pliku)}")
    print(f"  rozstrzygnietych wykazem pochodzenia: {z_wykazu}, "
          f"postac domyslna z braku wpisu: {len(z_plikiem) - z_wykazu}")
    print(f"  rozklad postaci: {dict(rozklad)}")

    with open(f"{KOREN}/kontrola/akty-bez-tekstu-w-skladzie.tsv", "w", encoding="utf-8") as f:
        f.write("eli\toczekiwana_sciezka\n")
        for _, eli, p in bez_pliku:
            f.write(f"{eli}\t{os.path.relpath(p, KOREN)}\n")

    if tryb != "zaladuj":
        return

    cur.execute("""INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, wejscie, metryka)
                   VALUES ('teksty-ze-skladu','baza/ladowanie/teksty_ze_skladu.py', now(), %s, %s)
                   RETURNING id""",
                (len(z_plikiem), json.dumps({"bieg": BIEG, "zrodlo": "zrodla/00-tekst-jednolity"})))
    bieg_id = cur.fetchone()[0]
    con.commit()

    wczytane = 0
    puste = 0
    poza_skladem = 0
    for i in range(0, len(z_plikiem), PARTIA):
        wiersze = []
        for aid, eli, p in z_plikiem[i:i + PARTIA]:
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    tresc = f.read()
            except OSError:
                continue
            if len(tresc.strip()) < 20:
                puste += 1
                continue
            postac, sposob = poch.get(os.path.basename(p), ("tekst ogloszony", None))
            if postac is None:
                poza_skladem += 1
                continue
            wiersze.append((aid, postac, tresc, os.path.relpath(p, KOREN), False,
                            "tekst wydania ogloszonego — stan biezacy rozstrzyga lancuch nowelizacji",
                            sposob))
        if wiersze:
            cur.executemany(
                """INSERT INTO akty.akt_tekst
                     (akt_id, postac, tekst, zrodlo_plik, odpowiada_stanowi_biezacemu,
                      powod_oceny, sposob_wydobycia)
                   VALUES (%s,%s,%s,%s,%s,%s,%s)
                   ON CONFLICT (akt_id) DO NOTHING""", wiersze)
            con.commit()
            wczytane += len(wiersze)
        if (i // PARTIA) % 20 == 0:
            print(f"  {i + PARTIA}/{len(z_plikiem)}", file=sys.stderr)

    cofniecie = ("DELETE FROM akty.akt_tekst WHERE powod_oceny = "
                 "'tekst wydania ogloszonego — stan biezacy rozstrzyga lancuch nowelizacji'")
    cur.execute("""UPDATE wspolne.dziennik_biegow SET koniec=now(), wyjscie=%s, odrzucone=%s,
                   wynik='ok', metryka = metryka || %s::jsonb WHERE id=%s""",
                (wczytane, len(bez_pliku) + puste,
                 json.dumps({"wczytane": wczytane, "bez_pliku": len(bez_pliku), "puste": puste,
                             "rozstrzygniete_wykazem": z_wykazu,
                             "postac_domyslna": len(z_plikiem) - z_wykazu,
                             "cofniecie": cofniecie}), bieg_id))
    con.commit()
    print(f"wczytano {wczytane} tekstow; pustych pominieto {puste}; bieg {bieg_id}")


if __name__ == "__main__":
    main()
