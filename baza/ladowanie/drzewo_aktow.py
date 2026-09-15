#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Budowa drzewa aktów: klasyfikacja macierzysty/satelita, wydobycie odnośnika
Dz.U. z treści, mapowanie adres->ELI->akt macierzysty, zapis krawędzi.

Tryby:
  probe   -- próbka, pomiar precyzji parsera po dacie odnośnika, bez zapisu
  zaladuj -- pełny przebieg, klasyfikacja + krawędzie do akty.powiazanie_aktu
"""
import re, sys, os
import psycopg

DSN = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"

MIES = {"stycznia":1,"lutego":2,"marca":3,"kwietnia":4,"maja":5,"czerwca":6,
        "lipca":7,"sierpnia":8,"września":9,"wrzesnia":9,"października":10,
        "pazdziernika":10,"listopada":11,"grudnia":12}

# Klasyfikacja po tytule/typie.
RE_ZMIEN_USTAWA = re.compile(r"\bo\s+zmianie\s+ustaw", re.I)
RE_ZMIEN_ROZP   = re.compile(r"\bzmieniaj\w*\s+rozporz", re.I)
RE_ZMIEN_ZARZ   = re.compile(r"\bzmieniaj\w*\s+zarz", re.I)
RE_TJ_TYT       = re.compile(r"ogłoszenia\s+jednolit\w+\s+tekst", re.I)
RE_SPROST       = re.compile(r"\bo\s+sprostowaniu\b", re.I)

DATA = r"(\d{1,2})\s+(\w+)\s+(\d{4})\s*r"
# Odnośnik strukturalny: data aktu ... (Dz. U. ...)
RE_ZMIENIA = re.compile(r"W\s+ustaw\w+\s+z\s+dnia\s+"+DATA+r".{0,220}?\(\s*Dz\.?\s*U\.?(.{0,120}?)\)", re.I|re.S)
RE_PODSTAWA= re.compile(r"Na\s+podstawie\b.{0,200}?ustaw\w+\s+z\s+dnia\s+"+DATA+r".{0,220}?\(\s*Dz\.?\s*U\.?(.{0,120}?)\)", re.I|re.S)
RE_TJ_TRESC= re.compile(r"jednolit\w+\s+tekst\w*\s+ustaw\w+\s+z\s+dnia\s+"+DATA+r".{0,260}?\(\s*Dz\.?\s*U\.?(.{0,120}?)\)", re.I|re.S)

RE_ROK  = re.compile(r"z\s*(\d{4})\s*r", re.I)
RE_POZ  = re.compile(r"poz\.?\s*(\d+)", re.I)


def norm(t):
    if not t: return ""
    t = t.replace("­", "")
    t = re.sub(r"-\s*\n\s*", "", t)     # łączenie przeniesień
    t = re.sub(r"\s+", " ", t)
    return t


def data_z(d, m, r):
    mm = MIES.get(m.lower())
    if not mm: return None
    try: return (int(r), mm, int(d))
    except: return None


def parse_adres(blob, rok_daty):
    """blob = zawartość po 'Dz. U.' do ')'. Zwraca (rok, poz, pewnosc, surowy)."""
    rok_m = RE_ROK.search(blob)
    poz_m = RE_POZ.search(blob)
    if not poz_m:
        return None
    poz = int(poz_m.group(1))
    if rok_m:
        return (int(rok_m.group(1)), poz, 1.0, blob.strip())
    if rok_daty:
        return (rok_daty, poz, 0.6, blob.strip())   # rok z daty aktu, niższa pewność
    return None


def wydobadz(tekst, rola):
    t = norm(tekst)[:4000]
    rx = {"zmienia":RE_ZMIENIA, "wydany-na-podstawie":RE_PODSTAWA,
          "tekst-jednolity":RE_TJ_TRESC}[rola]
    m = rx.search(t)
    if not m:
        return None
    dd, mm, rr, blob = m.group(1), m.group(2), m.group(3), m.group(4)
    data = data_z(dd, mm, rr)
    adr = parse_adres(blob, data[0] if data else None)
    if not adr:
        return None
    rok, poz, pew, sur = adr
    return {"data_odnosnika":data, "rok":rok, "poz":poz, "pewnosc":pew,
            "adres_surowy":("Dz. U."+sur)}


def klasyfikuj(typ, tytul):
    """Zwraca (klasa, rola_lub_None)."""
    ty = tytul or ""
    if typ == "Ustawa" or typ == "Dekret":
        if RE_ZMIEN_USTAWA.search(ty):
            return ("satelita", "zmienia")
        return ("macierzysty", None)
    if typ == "Rozporządzenie":
        if RE_ZMIEN_ROZP.search(ty):
            return ("satelita", "zmienia")
        return ("satelita", "wydany-na-podstawie")
    if typ == "Zarządzenie":
        if RE_ZMIEN_ZARZ.search(ty):
            return ("satelita", "zmienia")
        return ("satelita", "wydany-na-podstawie")
    if typ == "Obwieszczenie":
        if RE_TJ_TYT.search(ty):
            return ("satelita", "tekst-jednolity")
        if RE_SPROST.search(ty):
            return ("satelita", "dotyczy")
        return ("satelita", "dotyczy")
    if typ in ("Kodeks", "Konstytucja", "Umowa międzynarodowa", "Konwencja",
               "Traktat", "Układ", "Umowa", "Statut", "Karta"):
        return ("macierzysty", None)
    # domyślnie akty własne z przedmiotem
    return ("macierzysty", None)


def zaladuj_mapy(cur):
    cur.execute("SELECT eli, id FROM akty.akt")
    eli2id = {e:i for e,i in cur.fetchall()}
    # ELI (dowolne ogniwo) -> ELI macierzysty
    cur.execute("""SELECT eli, pozycje_lancucha FROM akty.akt
                   WHERE pozycje_lancucha IS NOT NULL""")
    ogniwo2macierz = {}
    for eli, lan in cur.fetchall():
        if not lan: continue
        macierz = None
        for it in lan:
            if it.get("rola") == "akt macierzysty":
                macierz = it.get("eli"); break
        if not macierz:
            macierz = eli
        for it in lan:
            e = it.get("eli")
            if e: ogniwo2macierz.setdefault(e, macierz)
        ogniwo2macierz.setdefault(eli, macierz)
    return eli2id, ogniwo2macierz


def eli_na_macierz_id(rok, poz, eli2id, ogniwo2macierz):
    eli = f"DU/{rok}/{poz}"
    macierz = ogniwo2macierz.get(eli, eli)
    return eli, eli2id.get(macierz), macierz


def teksty(cur, akt_ids):
    """Najlepszy tekst na akt: bieżący stan albo najdłuższy. Zapytanie po id."""
    best = {}
    ids = list(akt_ids)
    for i in range(0, len(ids), 2000):
        chunk = ids[i:i+2000]
        cur.execute("""SELECT akt_id, tekst, odpowiada_stanowi_biezacemu, znakow
                       FROM akty.akt_tekst
                       WHERE tekst IS NOT NULL AND akt_id = ANY(%s)""", (chunk,))
        for aid, tk, biez, zn in cur.fetchall():
            score = (1 if biez else 0, zn or 0)
            cb = best.get(aid)
            if not cb or score > cb[0]:
                best[aid] = (score, tk)
    return {k:v[1] for k,v in best.items()}


def main():
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probe"
    con = psycopg.connect(DSN)
    cur = con.cursor()
    print("mapy...", file=sys.stderr)
    eli2id, ogniwo2macierz = zaladuj_mapy(cur)
    print(f"  eli2id={len(eli2id)} ogniw={len(ogniwo2macierz)}", file=sys.stderr)

    cur.execute("""SELECT id, eli, typ, tytul, data_aktu FROM akty.akt
                   WHERE w_mocy = true""")
    akty = cur.fetchall()
    id2data = {a[0]:a[4] for a in akty}
    akt_ids = set(a[0] for a in akty)

    # klasyfikacja
    klas = {}
    satelity = []
    for aid, eli, typ, tytul, dat in akty:
        kl, rola = klasyfikuj(typ, tytul)
        klas[aid] = (kl, rola)
        if kl == "satelita" and rola in ("zmienia","wydany-na-podstawie","tekst-jednolity"):
            satelity.append((aid, eli, typ, tytul, rola))

    if tryb == "probe":
        import random; random.seed(7)
        random.shuffle(satelity)
        satelity = satelity[:600]
    print(f"teksty dla {len(satelity)} satelitów...", file=sys.stderr)
    sat_ids = set(s[0] for s in satelity)
    txt = teksty(cur, sat_ids)

    # parsowanie odnośników
    kraw = []       # (akt_id, macierz_id, rola, pewnosc, zrodlo, adres, eli_odn)
    trafione = 0; pusto = 0; data_ok = 0; data_zla = 0; brak_macierz = 0
    for aid, eli, typ, tytul, rola in satelity:
        tk = txt.get(aid)
        if not tk:
            pusto += 1; continue
        w = wydobadz(tk, rola)
        if not w:
            pusto += 1; continue
        eli_odn, macierz_id, macierz_eli = eli_na_macierz_id(w["rok"], w["poz"], eli2id, ogniwo2macierz)
        if not macierz_id:
            brak_macierz += 1; continue
        if macierz_id == aid:
            brak_macierz += 1; continue
        trafione += 1
        # samosprawdzenie: rok/mc/dzien odnośnika == data_aktu macierzystego
        pew = w["pewnosc"]
        md = id2data.get(macierz_id)
        do = w["data_odnosnika"]
        if md and do:
            if (md.year, md.month, md.day) == do:
                data_ok += 1
            else:
                # data odnośnika przeczy dacie macierzystego -> błąd parsera, odrzuć
                data_zla += 1
                trafione -= 1
                continue
        kraw.append((aid, macierz_id, rola, round(pew,3),
                     f"tresc:{rola}", w["adres_surowy"][:400], eli_odn))

    mianownik = data_ok + data_zla
    prec = (data_ok/mianownik) if mianownik else 0.0
    print(f"\n=== POMIAR ({tryb}) ===")
    print(f"satelitów-kandydatów (zmienia/podstawa/tj): {len(satelity)}")
    print(f"odnośnik wydobyty i zmapowany na macierzysty: {trafione}")
    print(f"bez odnośnika/nieparsowalny: {pusto}")
    print(f"ELI odnośnika bez aktu w bazie / autoreferencja: {brak_macierz}")
    print(f"samosprawdzenie po dacie: zgodne={data_ok} niezgodne={data_zla} "
          f"PRECYZJA={prec:.3f} (n={mianownik})")

    if tryb == "probe":
        con.close(); return

    # ==== KRAWĘDZIE Z brzmienie.akt_zmieniajacy (bez treści, wysoka pewność) ====
    print("\nkrawędzie z brzmienia...", file=sys.stderr)
    cur.execute("""
        SELECT DISTINCT j.akt_id AS macierz, unnest(b.akt_zmieniajacy) AS zmien_eli
        FROM akty.brzmienie b JOIN akty.jednostka j ON j.id=b.jednostka_id
        WHERE b.akt_zmieniajacy IS NOT NULL AND array_length(b.akt_zmieniajacy,1)>0""")
    kraw_brz = []
    for macierz_id, zmien_eli in cur.fetchall():
        sat_id = eli2id.get(zmien_eli)
        if not sat_id or sat_id == macierz_id:
            continue
        if macierz_id not in akt_ids:      # macierzysty musi być w mocy
            continue
        kraw_brz.append((sat_id, macierz_id, "zmienia", 1.0,
                         "brzmienie.akt_zmieniajacy", None, zmien_eli))

    # ==== ZAPIS ====
    print("zapis klasyfikacji...", file=sys.stderr)
    with con.transaction():
        for aid,(kl,rola) in klas.items():
            cur.execute("UPDATE akty.akt SET drzewo_klasa=%s, drzewo_rola=%s WHERE id=%s",
                        (kl, rola, aid))
    print("zapis krawędzi...", file=sys.stderr)
    with con.transaction():
        for row in kraw + kraw_brz:
            cur.execute("""INSERT INTO akty.powiazanie_aktu
                (akt_id, akt_macierzysty_id, rola, pewnosc, zrodlo_odnosnika, adres_surowy, eli_odnosnika)
                VALUES (%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (akt_id, akt_macierzysty_id, rola) DO NOTHING""", row)
    con.commit()
    print(f"krawędzi z treści: {len(kraw)}, z brzmienia: {len(kraw_brz)}")

    # ==== DZIEDZINA: macierzyste z sygnałów, satelity dziedziczą ====
    print("przypisanie dziedziny...", file=sys.stderr)
    with con.transaction():
        # macierzyste po sygnale (dziedzina_akt_sygnal.akt_skrot = akt.skrot)
        cur.execute("""
            UPDATE akty.akt a SET drzewo_dziedzina_kod = s.dziedzina_kod
            FROM (SELECT DISTINCT ON (akt_skrot) akt_skrot, dziedzina_kod
                  FROM wspolne.dziedzina_akt_sygnal
                  ORDER BY akt_skrot, orzeczen_powolujacych DESC NULLS LAST) s
            WHERE a.skrot = s.akt_skrot AND a.drzewo_klasa='macierzysty'
              AND a.drzewo_dziedzina_kod IS NULL""")
        n_syg = cur.rowcount
        # satelity dziedziczą po macierzystym (najpewniejsza krawędź)
        cur.execute("""
            UPDATE akty.akt sat SET drzewo_dziedzina_kod = m.drzewo_dziedzina_kod
            FROM akty.powiazanie_aktu p JOIN akty.akt m ON m.id=p.akt_macierzysty_id
            WHERE sat.id = p.akt_id AND m.drzewo_dziedzina_kod IS NOT NULL
              AND sat.drzewo_dziedzina_kod IS NULL""")
        n_dz = cur.rowcount
    con.commit()
    print(f"dziedzina: macierzystym z sygnału={n_syg}, satelitom odziedziczono={n_dz}")
    con.close()


if __name__ == "__main__":
    main()
