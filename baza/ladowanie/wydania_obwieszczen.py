#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Wprowadzenie do akty.akt aktow obecnych w rejestrze ELI, a nieobecnych w bazie
jako wlasne wiersze (obwieszczenia o tekscie jednolitym i kilka rozporzadzen).

Dotad istnialy wylacznie jako pozycje w akty.akt.pozycje_lancucha akt macierzystego,
wiec nie dalo sie ich odnalezc ani pobrac jako samodzielnych dokumentow.

Zapis addytywny. Cofniecie: DELETE opisany w metryce biegu.
Tryby: probe | zaladuj
"""
import json, os, sys, subprocess
import psycopg

DSN = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
KOREN = "/danaco/projekty/danaco-lex"
REJESTR = f"{KOREN}/zrodla_biblioteka/akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json"
LISTA = f"{KOREN}/kontrola/brakujace-akty-zmieniajace.lst"
SKLAD = f"{KOREN}/zrodla/teksty"
HTMLD = f"{KOREN}/zrodla_biblioteka/akty-prawne/eli-html-wydania"
BIEG = "wydania-obwieszczen-2026-09-16"
PARTIA = 500


def sciezka_tekstu(eli):
    pub, rok, poz = eli.split("/")
    # Skrot w skladzie: Dziennik Ustaw urzedowo "Dz.U." -> DzU. ELI zostaje bez zmian.
    skrot = "DzU" if pub == "DU" else pub
    return f"{SKLAD}/{skrot}/{rok}/{skrot}_{rok}_{poz}.txt"


def ma_tresc(eli):
    p = sciezka_tekstu(eli)
    return os.path.exists(p) and os.path.getsize(p) > 500


def sciezka_html(eli):
    pub, rok, poz = eli.split("/")
    return f"{HTMLD}/{pub}/{rok}/{poz}.html"


def html_na_tekst(eli):
    """Zwraca liczbe znakow zapisanego pliku albo 0. Nie nadpisuje cudzej pracy."""
    cel = sciezka_tekstu(eli)
    if os.path.exists(cel) and os.path.getsize(cel) > 500:
        return 0
    zrodlo = sciezka_html(eli)
    if not os.path.exists(zrodlo) or os.path.getsize(zrodlo) < 1000:
        return 0
    try:
        wynik = subprocess.run(["pandoc", "-f", "html", "-t", "plain", "--wrap=none", zrodlo],
                               capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return 0
    tekst = wynik.stdout.decode("utf-8", "replace").strip()
    if len(tekst) < 500:
        return 0
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    if os.path.exists(cel) and os.path.getsize(cel) > 500:
        return 0
    tmp = cel + f".tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(tekst + "\n")
    os.replace(tmp, cel)
    return len(tekst)


def main():
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    rej = json.load(open(REJESTR, encoding="utf-8"))
    lista = [l.strip() for l in open(LISTA) if l.strip()]

    con = psycopg.connect(DSN)
    cur = con.cursor()
    cur.execute("SELECT eli FROM akty.akt")
    juz = set(e for (e,) in cur.fetchall())
    do_wstawienia = [e for e in lista if e not in juz and e in rej]
    print(f"kandydatow: {len(lista)}  do wstawienia: {len(do_wstawienia)}")

    # uzupelnienie skladu z pobranych postaci HTML
    dopisane_teksty = 0
    for eli in do_wstawienia:
        if html_na_tekst(eli):
            dopisane_teksty += 1
    ma_tekst = sum(1 for e in do_wstawienia
                   if os.path.exists(sciezka_tekstu(e)) and os.path.getsize(sciezka_tekstu(e)) > 500)
    print(f"teksty dopisane do skladu z HTML: {dopisane_teksty}; z tekstem lacznie: {ma_tekst}")

    if tryb != "zaladuj":
        return

    cur.execute("""INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, wejscie, metryka)
                   VALUES ('wydania-obwieszczen','baza/ladowanie/wydania_obwieszczen.py', now(), %s, %s)
                   RETURNING id""",
                (len(do_wstawienia), json.dumps({"bieg": BIEG, "zrodlo": "eli-rejestr-2026 + api.sejm.gov.pl"})))
    bieg_id = cur.fetchone()[0]
    con.commit()

    wstawione = 0
    z_tekstem = 0
    for i in range(0, len(do_wstawienia), PARTIA):
        part = do_wstawienia[i:i + PARTIA]
        cur.execute("SELECT nextval('wspolne.danacolex_nr_seq') FROM generate_series(1,%s)", (len(part),))
        nry = [n for (n,) in cur.fetchall()]

        wiersze_indeks, wiersze_akt = [], []
        for eli, nr in zip(part, nry):
            m = rej[eli]
            pub, rok, poz = eli.split("/")
            wiersze_indeks.append((nr, "akt", "akty", "akt", nr, f"/akty/{eli}"))
            ref = m.get("references") or {}
            wiersze_akt.append((
                eli, pub, int(rok), int(poz), m.get("displayAddress"), m.get("title") or eli,
                m.get("type"), m.get("status"), m.get("inForce") == "IN_FORCE",
                m.get("announcementDate"), m.get("entryIntoForce"), m.get("validFrom"),
                bool(ref.get("Akty zmieniające")), len(ref.get("Akty zmieniające") or []), nr,
                None if ma_tresc(eli) else ("tylko-skan" if int(rok) < 2002 else "brak-w-eli")))

        cur.executemany("""INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
                           VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""", wiersze_indeks)
        cur.executemany("""INSERT INTO akty.akt
              (eli, publikator, rok, pozycja, adres_publikacyjny, tytul, typ, status, w_mocy,
               data_aktu, wejscie_w_zycie, wazny_od, czy_nowelizowany, aktow_zmieniajacych, nr,
               brak_tekstu_powod)
              VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
              ON CONFLICT (eli) DO NOTHING""", wiersze_akt)
        cur.execute("""UPDATE wspolne.indeks i SET klucz = a.id
                       FROM akty.akt a WHERE a.nr = i.nr AND i.nr = ANY(%s)""", (nry,))
        con.commit()

        cur.execute("SELECT eli, id FROM akty.akt WHERE eli = ANY(%s)", (part,))
        eli2id = dict(cur.fetchall())
        wstawione += len(eli2id)

        teksty = []
        for eli, aid in eli2id.items():
            p = sciezka_tekstu(eli)
            if not (os.path.exists(p) and os.path.getsize(p) > 500):
                continue
            with open(p, encoding="utf-8") as f:
                tresc = f.read()
            teksty.append((aid, "tekst ogloszony", tresc, os.path.relpath(p, KOREN), True,
                           "tekst wlasny dokumentu w postaci ogloszonej — dokument nie podlega nowelizacji",
                           "pandoc z postaci HTML API ELI"))
        if teksty:
            cur.executemany("""INSERT INTO akty.akt_tekst
                  (akt_id, postac, tekst, zrodlo_plik, odpowiada_stanowi_biezacemu, powod_oceny, sposob_wydobycia)
                  VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT (akt_id) DO NOTHING""", teksty)
            z_tekstem += len(teksty)
            con.commit()
        print(f"  partia {i//PARTIA+1}: {i+len(part)}/{len(do_wstawienia)}", file=sys.stderr)

    cofniecie = (f"DELETE FROM akty.akt_tekst WHERE akt_id IN (SELECT id FROM akty.akt WHERE nr IN "
                 f"(SELECT nr FROM wspolne.indeks WHERE rodzaj='akt' AND nadano >= (SELECT start FROM wspolne.dziennik_biegow WHERE id={bieg_id}))); "
                 f"DELETE FROM akty.powiazanie_aktu WHERE akt_id IN (...); "
                 f"DELETE FROM akty.akt WHERE nr IN (SELECT nr FROM wspolne.indeks WHERE rodzaj='akt' AND nadano >= (SELECT start FROM wspolne.dziennik_biegow WHERE id={bieg_id})); "
                 f"DELETE FROM wspolne.indeks WHERE rodzaj='akt' AND nadano >= (SELECT start FROM wspolne.dziennik_biegow WHERE id={bieg_id})")
    cur.execute("""UPDATE wspolne.dziennik_biegow SET koniec=now(), wyjscie=%s, wynik='ok',
                   metryka = metryka || %s::jsonb WHERE id=%s""",
                (wstawione, json.dumps({"wstawione": wstawione, "z_tekstem": z_tekstem,
                                        "teksty_dopisane_do_skladu": dopisane_teksty,
                                        "cofniecie": cofniecie}), bieg_id))
    con.commit()
    print(f"wstawiono {wstawione} aktow, {z_tekstem} z tekstem; bieg {bieg_id}")


if __name__ == "__main__":
    main()
