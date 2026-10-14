#!/usr/bin/env python3
"""Rozbior aktow centralnych (DU/MP) na jednostki redakcyjne z HTML-a ELI.

Zrodlem struktury sa klasy znacznika rejestru ELI (`unit_arti`, `unit_pass`,
`unit_pint`, `unit_lett`, `unit_para`), wiec hierarchia jest czytana wprost,
a nie zgadywana z ukladu tekstu. Tor tekstowy (`baza/naprawy/16_*`) zostaje
dla aktow bez HTML-a.

Poziomy zapisywane do bazy: art, par, ust, pkt, lit — te same piec, ktore
wystepuja w calej zastanej `akty.jednostka`. Dzialy i rozdzialy sluza tu
wylacznie do kontroli hierarchii; nie zakladamy dla nich nowego poziomu,
bo zadna z 681 tys. zastanych jednostek go nie uzywa.

Konwencja (zgodna z zastana baza):
    numer_kanon  '12', '12_ust1', '12_ust1_pkt3', '12_pkt2_lita'
    sciezka      art.12.ust.1.pkt.3
    oznaczenie   'art. 12', 'ust. 1', 'pkt 3', 'lit. a'
    pozycja      kolejnosc w obrebie jednostki nadrzednej

Zapis wylacznie addytywny: nowe wiersze `akty.jednostka`, `wspolne.indeks`
i `akty.brzmienie`, plus rejestr cofniecia `naprawy.podjednostki_wstawione`.

    python3 baza/segmentacja/akty_centralne_jednostki.py --na-sucho [--probka N]
    python3 baza/segmentacja/akty_centralne_jednostki.py --sprawdzian N
    python3 baza/segmentacja/akty_centralne_jednostki.py --wczytaj [--partia N]
"""
from __future__ import annotations

import argparse
import html as _html
import importlib.util
import json
import os
import random
import re
import time
from pathlib import Path

import psycopg

KORZEN = Path(__file__).resolve().parents[2]
_spec_m = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec_m)
_spec_m.loader.exec_module(miejsca)
DSN = os.environ.get("LEX_DSN") or "host=127.0.0.1 dbname=lex user=lex_budowa"
# Metryki biegu idą do katalogu biegów poza projektem, jak wyniki pozostałych biegów.
DZIENNIK = miejsca.katalog_roboczy("segmentacja")
PEWNOSC = "eli-html"
ETAP = "segmentacja-aktow-centralnych-html"

# ranga rosnie w glab; kontenery (czesc..oddzial) nie sa jednostkami zapisu
RANGA = {"part": 1, "book": 2, "titl": 3, "bran": 4, "chpt": 5, "schp": 6,
         "arti": 7, "para": 8, "pass": 9, "pint": 10, "lett": 11, "slet": 12}
KONTENERY = {"part", "book", "titl", "bran", "chpt", "schp"}
POZIOM = {"arti": "art", "para": "par", "pass": "ust", "pint": "pkt", "lett": "lit"}
CZLON = {"art": "art", "par": "par", "ust": "ust", "pkt": "pkt", "lit": "lit"}
# Rozbior na przepisy ma sens tylko dla aktu normatywnego. Orzeczenie Trybunalu,
# oswiadczenie rzadowe czy komunikat maja wlasna numeracje ustepow, ale to nie sa
# przepisy — trafily by do bazy jako pozorne jednostki.
TYPY_NORMATYWNE = ["Ustawa", "Dekret", "Rozporządzenie", "Zarządzenie",
                   "Uchwała", "Obwieszczenie"]

RE_UNIT = re.compile(r'<div class="(unit unit_(\w+)[^"]*)"([^>]*)>')
# Numer jednostki stoi w `data-id` ("arti_11a", "pass_2", "pint_1", "lett_b").
# To zrodlo pewniejsze niz naglowek `<h3>`, bo w naglowku miedzy numerem
# a nawiasem zamykajacym siedzi przypis redakcyjny (`<a class="gloss-link">`
# z pelna trescia noty), ktory po oczyszczeniu znacznikow sklejal sie z numerem
# w "1 1) W brzmieniu ustalonym przez art. 52...".
RE_DATA_ID = re.compile(r'data-id="(\w+)_([^"]+)"')
RE_GLOSS = re.compile(r'<a class="gloss-link.*?</a>', re.DOTALL | re.IGNORECASE)
RE_TAG = re.compile(r"<[^>]+>")
RE_LITERY = re.compile(r"[A-Za-zĄąĆćĘꣳŃńÓóŚśŻżŹź]")
GORNE = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")

RE_NUMER = {
    "art": re.compile(r"^\s*Art\.\s*(\d{1,4}[a-z]?(?:\d{1,3})?)\s*\.?", re.IGNORECASE),
    "par": re.compile(r"^\s*§\s*(\d{1,4}[a-z]?(?:\d{1,3})?)\s*\.?"),
    "ust": re.compile(r"^\s*(\d{1,4}[a-z]?)\s*\."),
    "pkt": re.compile(r"^\s*(\d{1,4}[a-z]?)\s*\)"),
    "lit": re.compile(r"^\s*([a-z]{1,2})\s*\)", re.IGNORECASE),
}


class Odrzut(Exception):
    def __init__(self, powod: str):
        self.powod = powod


def czysty(fragment: str) -> str:
    t = RE_TAG.sub(" ", fragment)
    t = _html.unescape(t).replace("\xa0", " ")
    return re.sub(r"\s+", " ", t).strip()


def czytaj_bloki(surowy: str) -> list[dict]:
    """Jednostki wlasne aktu w kolejnosci wystapienia.

    Oznaczenie stoi w naglowku `<h3>` przed `unit-inner`, nie w tresci — dlatego
    numeru nie da sie wyczytac z samego `unit-inner`. Klasa `pro-cite-text`
    znaczy przepis CUDZEGO aktu cytowany w nowelizacji; taka jednostka nie
    nalezy do aktu i jest pomijana, ale jej tresc zostaje w tekscie jednostki
    nadrzednej, bo tam jest czescia przepisu.
    """
    trafienia = []
    for m in RE_UNIT.finditer(surowy):
        klasa, rodzaj, atrybuty = m.group(1), m.group(2), m.group(3)
        d = RE_DATA_ID.search(atrybuty)
        trafienia.append({"rodzaj": rodzaj, "ranga": RANGA.get(rodzaj, 99),
                          "numer_id": d.group(2).lower() if d else None,
                          "cytat": "cite" in klasa, "po": m.end(), "przed": m.start()})
    bloki = []
    for i, t in enumerate(trafienia):
        if t["cytat"]:
            continue
        # Przypis redakcyjny ("W brzmieniu ustalonym przez art. 52 pkt 1...")
        # siedzi w tresci jednostki jako dymek `gloss-link`. Nie jest przepisem,
        # wiec nie moze trafic do brzmienia.
        nastepny = trafienia[i + 1]["przed"] if i + 1 < len(trafienia) else len(surowy)
        wlasny_html = RE_GLOSS.sub("", surowy[t["po"]:nastepny])
        koniec = len(surowy)
        for t2 in trafienia[i + 1:]:
            if not t2["cytat"] and t2["ranga"] <= t["ranga"]:
                koniec = t2["przed"]
                break
        naglowek = re.search(r"<h3[^>]*>(.*?)</h3>", wlasny_html, re.DOTALL | re.IGNORECASE)
        wn = re.search(r'<div class="unit-inner"[^>]*>(.*)$', wlasny_html, re.DOTALL)
        bloki.append({
            "rodzaj": t["rodzaj"], "ranga": t["ranga"], "numer_id": t["numer_id"],
            "oznaczenie_surowe": czysty(naglowek.group(1)) if naglowek else "",
            "wlasny": czysty(wn.group(1) if wn else wlasny_html),
            "pelny": czysty(RE_GLOSS.sub("", surowy[t["po"]:koniec])),
        })
    return bloki


def numer(poziom: str, tekst: str) -> str | None:
    m = RE_NUMER[poziom].match(tekst.translate(GORNE))
    if not m:
        return None
    return m.group(1).lower()


def zbuduj(sciezka_pliku: Path) -> list[dict]:
    """Jednostki aktu z hierarchia. Rzuca Odrzut, gdy budowa niejednoznaczna."""
    surowy = sciezka_pliku.read_text(encoding="utf-8", errors="replace")
    bloki = czytaj_bloki(surowy)
    if not bloki:
        raise Odrzut("brak-znacznikow-unit")
    if all(b["rodzaj"] not in POZIOM for b in bloki):
        raise Odrzut("same-kontenery-bez-jednostek")
    if sum(1 for b in bloki if b["rodzaj"] == "none") > len(bloki) / 2:
        raise Odrzut("przewaga-unit-none")

    jednostki: list[dict] = []
    stos: list[dict] = []          # aktywni przodkowie (tylko poziomy zapisu)
    licznik: dict[str, int] = {}   # klucz rodzica -> licznik pozycji
    for b in bloki:
        rodzaj = b["rodzaj"]
        if rodzaj in KONTENERY:
            while stos and stos[-1]["ranga"] >= b["ranga"]:
                stos.pop()
            continue
        poziom = POZIOM.get(rodzaj)
        if poziom is None:
            # unit_none / unit_slet — nie zapisujemy, ale i nie psujemy stosu
            continue
        num = b["numer_id"] or numer(poziom, b["oznaczenie_surowe"])
        if num is None:
            if not b["oznaczenie_surowe"] and not b["wlasny"]:
                continue
            if b["wlasny"].lower().startswith("(uchylon"):
                continue
            raise Odrzut(f"brak-numeru-{poziom}")
        while stos and stos[-1]["ranga"] >= b["ranga"]:
            stos.pop()
        rodzic = stos[-1] if stos else None
        # Ustep albo punkt bez artykulu to poprawna budowa aktu krotkiego
        # (dekret z szescioma ustepami, obwieszczenie z wykazem punktow), wiec
        # taka jednostka staje sie poziomem najwyzszym. Litera bez punktu nad
        # soba to natomiast znak rozsypanej budowy — odrzut.
        if poziom == "lit" and rodzic is None:
            raise Odrzut("litera-bez-jednostki-nadrzednej")
        if poziom == "par" and rodzic is not None and rodzic["poziom"] != "art":
            raise Odrzut("paragraf-pod-nieartykulem")
        kanon = (f"{rodzic['numer_kanon']}_{CZLON[poziom]}{num}" if rodzic else num)
        ltree_num = re.sub(r"[^a-z0-9]", "", num)
        sciezka = ((rodzic["sciezka"] + ".") if rodzic else "") + f"{CZLON[poziom]}.{ltree_num}"
        klucz_rodzica = rodzic["numer_kanon"] if rodzic else ""
        licznik[klucz_rodzica] = licznik.get(klucz_rodzica, 0) + 1
        wpis = {
            "poziom": poziom, "ranga": b["ranga"], "numer_kanon": kanon,
            "sciezka": sciezka, "pozycja": licznik[klucz_rodzica],
            "oznaczenie": (f"art. {num}" if poziom == "art" else
                           f"§ {num}" if poziom == "par" else
                           f"ust. {num}" if poziom == "ust" else
                           f"pkt {num}" if poziom == "pkt" else f"lit. {num}"),
            "tekst": b["pelny"] or b["wlasny"],
            "uchylony": b["wlasny"].lower().startswith("(uchylon"),
            "num": num,
        }
        jednostki.append(wpis)
        stos.append(wpis)
    return jednostki


def bez_preambuly_obwieszczenia(jednostki: list[dict]) -> list[dict]:
    """Zdejmuje wlasne ustepy obwieszczenia, zostawia zalaczony tekst jednolity.

    Plik obwieszczenia niesie dwa akty: krotka czesc wlasna ("1. Na podstawie
    art. 16 ust. 1 ... oglasza sie ...", "2. Podany w zalaczniku tekst ...")
    i pod nia zalaczony tekst jednolity ustawy albo rozporzadzenia. Przepisami
    sa jednostki tekstu jednolitego; czesc wlasna to metryka ogloszenia i jej
    numeracja zderza sie z numeracja aktu (oba maja jednostke nr 1).
    """
    for i, j in enumerate(jednostki):
        if j["poziom"] in ("art", "par") and "_" not in j["numer_kanon"]:
            return jednostki[i:] if i else jednostki
    return jednostki


def sprawdz_bramki(jednostki: list[dict]) -> None:
    if len(jednostki) < 2:
        raise Odrzut("mniej-niz-dwie-jednostki")
    kanony = [j["numer_kanon"] for j in jednostki]
    if len(set(kanony)) != len(kanony):
        raise Odrzut("powtorzony-numer-kanoniczny")
    gora = [j for j in jednostki if "_" not in j["numer_kanon"]]
    if not gora:
        raise Odrzut("brak-poziomu-najwyzszego")
    poziomy_gory = {j["poziom"] for j in gora}
    if poziomy_gory - {"art", "par", "ust", "pkt"}:
        raise Odrzut("poziom-najwyzszy-niedopuszczalny")
    if len(poziomy_gory) > 1:
        raise Odrzut("mieszany-poziom-najwyzszy")
    # numeracja poziomu najwyzszego: start od 1, bazy rosna o 1, litery po bazie
    baza_prev = 0
    lit_prev = ""
    for j in gora:
        # Tekst jednolity laczy uchylone przepisy w jedna pozycje ("Art. 9-13
        # (uchylone)"), wiec numer poziomu najwyzszego bywa zakresem. Zakres
        # liczy sie jak jedna jednostka, a numeracje prowadzi jego gorny koniec.
        m = re.match(r"^(\d+)([a-z]*)(?:-(\d+)([a-z]*))?$", j["num"])
        if not m:
            raise Odrzut("numer-najwyzszy-nieliczbowy")
        b, lit = int(m.group(1)), m.group(2)
        koniec_zakresu = int(m.group(3)) if m.group(3) else None
        if koniec_zakresu is not None and koniec_zakresu < b:
            raise Odrzut("zakres-odwrocony")
        if b == baza_prev:
            if not lit or lit <= lit_prev:
                raise Odrzut("numeracja-nierosnaca")
        elif b == baza_prev + 1:
            pass
        else:
            raise Odrzut("numeracja-nieciagla" if b > baza_prev else "numeracja-restart")
        baza_prev, lit_prev = (koniec_zakresu or b), ("" if koniec_zakresu else lit)
    if gora[0]["num"] != "1":
        raise Odrzut("pierwszy-nie-jest-1")
    for j in jednostki:
        if not j["uchylony"] and not RE_LITERY.search(j["tekst"]):
            raise Odrzut("jednostka-bez-tresci")
    # dzieci musza sie zaczynac od 1 i biec ciagiem w obrebie rodzica
    wg_rodzica: dict[str, list[dict]] = {}
    for j in jednostki:
        rodzic = j["numer_kanon"].rsplit("_", 1)[0] if "_" in j["numer_kanon"] else ""
        wg_rodzica.setdefault(rodzic, []).append(j)
    for rodzic, dzieci in wg_rodzica.items():
        if not rodzic:
            continue
        nums = [d["num"] for d in dzieci]
        if dzieci[0]["poziom"] == "lit":
            # Litery musza biec ciagiem od "a". Dziura ("a, c, d") znaczy, ze
            # litera posrednia zginela przy wydobyciu albo zostala uchylona bez
            # znacznika — budowa jest wtedy niepewna i akt idzie do kolejki.
            if nums[0] != "a":
                raise Odrzut("litery-nie-od-a")
            oczekiwane = [chr(ord("a") + i) for i in range(len(nums))]
            if [n for n in nums if len(n) == 1] != [o for o, n in zip(oczekiwane, nums)
                                                    if len(n) == 1]:
                raise Odrzut("litery-z-dziura")
            continue
        m = re.match(r"^(\d+)", nums[0] or "")
        if not m or m.group(1) != "1":
            raise Odrzut("podjednostki-nie-od-1")


def kandydaci(pol, probka: int = 0, reszta: int | None = None, modul: int = 1):
    limit = f"LIMIT {int(probka)}" if probka else ""
    paczka = "" if reszta is None else f"AND a.id %% {modul} = {reszta}"
    with pol.cursor(name="kand") as k:
        k.itersize = 500
        k.execute(f"""
            SELECT a.id, a.eli, a.typ, a.w_mocy, h.sciezka,
                   coalesce(a.wejscie_w_zycie, a.data_aktu) AS od,
                   a.data_uchylenia AS do_
              FROM akty.akt a JOIN naprawy.html_eli h ON h.eli = a.eli
             WHERE NOT EXISTS (SELECT 1 FROM akty.jednostka j WHERE j.akt_id = a.id)
               AND a.typ = ANY(%(typy)s)
               {paczka}
             ORDER BY a.id {limit}
        """, {"typy": TYPY_NORMATYWNE})
        kolumny = [c.name for c in k.description]
        for r in k:
            yield dict(zip(kolumny, r))


def zbadaj(row: dict) -> tuple[list[dict] | None, str | None]:
    # Kolumna `sciezka` niesie adres z czasu, gdy materiał leżał w katalogach
    # roboczych. Materiału tego nie ma; plik bierze się z biblioteki.
    plik = KORZEN / "zrodla_biblioteka" / "akty" / row["sciezka"]
    if not plik.exists():
        return None, "brak-pliku-html"
    try:
        jedn = zbuduj(plik)
        if row["typ"] == "Obwieszczenie":
            # Obwieszczenie bierzemy wylacznie wtedy, gdy oglasza tekst jednolity,
            # czyli po zdjeciu czesci wlasnej zostaje akt z artykulami albo
            # paragrafami. Obwieszczenie prostujace bledy ma wlasne punkty, ale
            # to nie sa przepisy — wykaz sprostowan cudzych aktow.
            jedn = bez_preambuly_obwieszczenia(jedn)
            if not any(j["poziom"] in ("art", "par") and "_" not in j["numer_kanon"]
                       for j in jedn):
                return None, "obwieszczenie-bez-tekstu-jednolitego"
            for kolejnosc, j in enumerate(jedn, start=1):
                if "_" not in j["numer_kanon"]:
                    j["pozycja"] = kolejnosc
        sprawdz_bramki(jedn)
    except Odrzut as o:
        return None, o.powod
    od, do_ = row["od"], row["do_"]
    if od is None:
        return None, "brak-daty-poczatkowej"
    if do_ is not None and do_ <= od:
        return None, "uchylenie-nie-pozniej-niz-wejscie"
    return jedn, None


CTE = """
  WITH nowe AS (
    INSERT INTO akty.jednostka
      (akt_id, numer_kanon, oznaczenie, sciezka, uchylony, poziom, pozycja, nr)
    SELECT akt_id, numer_kanon, oznaczenie, sciezka::ltree, uchylony, poziom, pozycja,
           nextval('wspolne.danacolex_nr_seq')
      FROM wsad
    ON CONFLICT (akt_id, numer_kanon) DO NOTHING
    RETURNING id, nr, akt_id, numer_kanon, poziom
  ), adresy AS (
    SELECT n.id, n.nr, w.eli, w.od, w.do_, w.tekst, w.zrodlo,
           '/akty/' || w.eli || '/' || wspolne.adres_segment(n.poziom, n.numer_kanon) AS podstawa
      FROM nowe n JOIN wsad w ON w.akt_id = n.akt_id AND w.numer_kanon = n.numer_kanon
  ), ii AS (
    INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)
    SELECT a.nr, 'jednostka', 'akty', 'jednostka', a.id,
           CASE WHEN EXISTS (SELECT 1 FROM wspolne.indeks i WHERE i.adres_trwaly = a.podstawa)
                  OR count(*) OVER (PARTITION BY a.podstawa) > 1
                THEN a.podstawa || '/j-' || a.id ELSE a.podstawa END
      FROM adresy a
    RETURNING nr
  ), ib AS (
    INSERT INTO akty.brzmienie (jednostka_id, obowiazuje, tekst, zrodlo, pewnosc, akt_zmieniajacy)
    SELECT a.id, daterange(a.od, a.do_, '[)'), a.tekst, a.zrodlo, %(pewnosc)s, '{}'
      FROM adresy a
    RETURNING jednostka_id
  )
  INSERT INTO naprawy.podjednostki_wstawione (id, nr, rodzaj, bieg)
  SELECT a.id, a.nr, 'jednostka', %(bieg)s FROM adresy a
"""


def wiersze_aktu(row: dict, jedn: list[dict]) -> list[tuple]:
    zrodlo = "biezace" if (row["w_mocy"] and row["do_"] is None) else "historyczne"
    return [(row["id"], j["numer_kanon"], j["oznaczenie"], j["sciezka"],
             j["uchylony"], j["poziom"], j["pozycja"], row["eli"],
             row["od"], row["do_"], j["tekst"], zrodlo) for j in jedn]


def przygotuj_rejestr(pol) -> None:
    with pol.cursor() as k:
        k.execute("CREATE SCHEMA IF NOT EXISTS naprawy")
        k.execute("""CREATE TABLE IF NOT EXISTS naprawy.podjednostki_wstawione (
                       id bigint, nr bigint, rodzaj text, bieg text,
                       wstawiono timestamptz default now())""")
    pol.commit()


def na_sucho(pol, probka: int) -> int:
    t0 = time.time()
    pol.execute("SET default_transaction_read_only = on")
    licz = {"kandydatow": 0, "przepuszczonych": 0, "jednostek": 0}
    odrzuty: dict[str, int] = {}
    per_poziom: dict[str, int] = {}
    przyklady: list[dict] = []
    for row in kandydaci(pol, probka):
        licz["kandydatow"] += 1
        jedn, powod = zbadaj(row)
        if jedn is None:
            odrzuty[powod] = odrzuty.get(powod, 0) + 1
            continue
        licz["przepuszczonych"] += 1
        licz["jednostek"] += len(jedn)
        for j in jedn:
            per_poziom[j["poziom"]] = per_poziom.get(j["poziom"], 0) + 1
        if len(przyklady) < 20:
            przyklady.append({"eli": row["eli"], "jednostek": len(jedn),
                              "pierwsze": [f'{j["numer_kanon"]} | {j["tekst"][:60]}'
                                           for j in jedn[:4]]})
    metr = {"tryb": "na-sucho", "probka": probka or "wszystkie", **licz,
            "jednostek_per_poziom": per_poziom,
            "odrzuty_per_powod": dict(sorted(odrzuty.items(), key=lambda x: -x[1])),
            "sekund": round(time.time() - t0, 1)}
    DZIENNIK.mkdir(parents=True, exist_ok=True)
    (DZIENNIK / "METRYKA-akty-centralne-jednostki-sucho.json").write_text(
        json.dumps({**metr, "przyklady": przyklady}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8")
    print(json.dumps(metr, ensure_ascii=False, indent=1))
    return 0


def sprawdzian(pol, ile: int) -> int:
    """Wyklada do obejrzenia pelny rozbior N losowych przepuszczonych aktow."""
    pol.execute("SET default_transaction_read_only = on")
    random.seed(16)
    wynik = []
    for row in kandydaci(pol, 0):
        jedn, powod = zbadaj(row)
        if jedn is None:
            continue
        wynik.append({"eli": row["eli"], "typ": row["typ"], "jednostek": len(jedn),
                      "jedn": [{"k": j["numer_kanon"], "p": j["poziom"],
                                "s": j["sciezka"], "t": j["tekst"][:160]} for j in jedn]})
        if len(wynik) >= ile * 3:
            break
    random.shuffle(wynik)
    wynik = wynik[:ile]
    DZIENNIK.mkdir(parents=True, exist_ok=True)
    plik = DZIENNIK / "SPRAWDZIAN-akty-centralne-jednostki.json"
    plik.write_text(json.dumps(wynik, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"probka {len(wynik)} aktow -> {plik}")
    return 0


def wczytaj(pol, partia: int, maks: int) -> int:
    bieg = "centralne-html-" + time.strftime("%Y%m%dT%H%M%S")
    przygotuj_rejestr(pol)
    zebrane, do_kolejki = [], []
    for row in kandydaci(pol, 0):
        jedn, powod = zbadaj(row)
        if jedn is None:
            do_kolejki.append((row["id"], powod, {"eli": row["eli"], "typ": row["typ"]}))
        else:
            zebrane.append((row, jedn))
    if maks:
        zebrane = zebrane[:maks]
    print(f"aktow do wstawienia: {len(zebrane)}, do kolejki: {len(do_kolejki)}", flush=True)
    with pol.cursor() as k:
        k.execute("""INSERT INTO wspolne.dziennik_biegow
                       (etap, skrypt, start, wejscie, metryka)
                     VALUES (%s, %s, now(), %s, %s) RETURNING id""",
                  (ETAP, "baza/segmentacja/akty_centralne_jednostki.py",
                   len(zebrane) + len(do_kolejki),
                   json.dumps({"bieg": bieg, "zrodlo": "eli-html",
                               "rejestr_cofniecia":
                               "naprawy.podjednostki_wstawione WHERE bieg='%s'" % bieg},
                              ensure_ascii=False)))
        bieg_id = k.fetchone()[0]
    pol.commit()
    wstawionych = 0
    for i in range(0, len(zebrane), partia):
        blok = zebrane[i:i + partia]
        wiersze = [w for row, jedn in blok for w in wiersze_aktu(row, jedn)]
        with pol.cursor() as k:
            k.execute("""CREATE TEMP TABLE wsad (
                           akt_id bigint, numer_kanon text, oznaczenie text,
                           sciezka text, uchylony boolean, poziom text, pozycja int,
                           eli text, od date, do_ date, tekst text, zrodlo text)
                         ON COMMIT DROP""")
            with k.copy("COPY wsad FROM STDIN") as kopia:
                for w in wiersze:
                    kopia.write_row(w)
            k.execute("ANALYZE wsad")
            k.execute(CTE, {"pewnosc": PEWNOSC, "bieg": bieg})
            k.execute("SELECT count(*) FROM naprawy.podjednostki_wstawione WHERE bieg=%s", (bieg,))
            wstawionych = k.fetchone()[0]
        pol.commit()
        print(f"partia {i // partia + 1}/{(len(zebrane) + partia - 1) // partia}: "
              f"lacznie {wstawionych} jednostek", flush=True)
    with pol.cursor() as k:
        for akt_id, powod, dane in do_kolejki:
            k.execute("""INSERT INTO wspolne.kolejka_reczna (etap, schemat, tabela, klucz, powod, dane)
                         SELECT %s, 'akty', 'akt', %s, %s, %s
                          WHERE NOT EXISTS (SELECT 1 FROM wspolne.kolejka_reczna q
                                             WHERE q.etap=%s AND q.klucz=%s AND q.powod=%s)""",
                      (ETAP, akt_id, powod, json.dumps(dane, ensure_ascii=False),
                       ETAP, akt_id, powod))
    pol.commit()
    dane = {"bieg": bieg, "bieg_id": bieg_id, "aktow_rozebranych": len(zebrane),
            "jednostek_wstawionych": wstawionych, "aktow_do_kolejki": len(do_kolejki)}
    with pol.cursor() as k:
        k.execute("""UPDATE wspolne.dziennik_biegow
                        SET koniec = now(), wyjscie = %s, odrzucone = %s,
                            wynik = 'ok',
                            metryka = metryka || %s::jsonb
                      WHERE id = %s""",
                  (wstawionych, len(do_kolejki),
                   json.dumps(dane, ensure_ascii=False), bieg_id))
    pol.commit()
    (DZIENNIK / "METRYKA-akty-centralne-jednostki.json").write_text(
        json.dumps(dane, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(dane, ensure_ascii=False))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--na-sucho", action="store_true")
    ap.add_argument("--sprawdzian", type=int, default=0)
    ap.add_argument("--wczytaj", action="store_true")
    ap.add_argument("--probka", type=int, default=0)
    ap.add_argument("--partia", type=int, default=300)
    ap.add_argument("--maks-aktow", type=int, default=0)
    a = ap.parse_args()
    pol = psycopg.connect(DSN)
    pol.execute("SET statement_timeout = 0")
    if a.sprawdzian:
        return sprawdzian(pol, a.sprawdzian)
    if a.wczytaj:
        return wczytaj(pol, a.partia, a.maks_aktow)
    return na_sucho(pol, a.probka)


if __name__ == "__main__":
    raise SystemExit(main())
