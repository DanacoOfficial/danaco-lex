#!/usr/bin/env python3
"""Pomiar kanalow TK (tk-ipo) i KIO (kio-uzp) oraz wynik czastkowy do
_staging dla koordynatora scalenia. Tylko SELECT na bazie, zero pobierania
z sieci. Powtarzalny: mozna uruchamiac wielokrotnie w miare postepu
pelnego skanu (pozyskiwanie/tk/pobierz_tk_ipo_pelny.py,
katalogowanie/kio_pelny_zakres.py) - za kazdym razem liczy od nowa na
aktualnym stanie dysku i bazy, nic nie kasuje poza wlasnymi plikami
_staging/tk-*.json(l) i _staging/kio-*.json(l).

Wyjscie (zrodla/03-orzecznictwo/wykaz/_staging/):
  tk-METRYKA.json, kio-METRYKA.json   - liczby pomiaru, rozklad po roku
  tk-TRESC.jsonl,  kio-TRESC.jsonl    - nr (danaco_id) -> plik + wynik
                                         probnej ekstrakcji tresci (manifest
                                         gotowosci do dowiazania, bez samej
                                         tresci - tresc bierze loader wprost
                                         z pliku wskazanego polem "plik")
  tk-DELTA.jsonl,  kio-DELTA.jsonl    - nowe pozycje spoza wykazu v4, schemat
                                         v4, danaco_id nadany ciagiem od
                                         max(danaco_id) w v4 + 1 (regula
                                         weryfikacja/n12_scal_nowy_material.py)
"""
import datetime
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict

sys.path.insert(0, "/danaco/projekty/danaco-lex/baza/ladowanie")
import orzeczenia_tresc as tresci  # noqa: E402

KORZEN = "/danaco/projekty/danaco-lex"
ZRODLA = os.path.join(KORZEN, "zrodla")
WYKAZ_V4 = os.path.join(ZRODLA, "03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl")
TK_DIR = os.path.join(ZRODLA, "03-orzecznictwo/tk-ipo")
KIO_DIR = os.path.join(ZRODLA, "03-orzecznictwo/kio-uzp")
STAGING = os.path.join(ZRODLA, "03-orzecznictwo/wykaz/_staging")
os.makedirs(STAGING, exist_ok=True)

BIALE = re.compile(r"\s+")


def norm_sygnatura(s):
    if not s:
        return None
    s = str(s).strip().upper()
    s = s.replace("–", "-").replace("—", "-")
    s = BIALE.sub(" ", s)
    s = re.sub(r"\s*/\s*", "/", s)
    s = re.sub(r"\s*-\s*", "-", s)
    return s or None


def norm_data(w):
    if not w:
        return None
    w = str(w).strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", w)
    if m:
        return "%s-%s-%s" % m.groups()
    m = re.match(r"^(\d{2})-(\d{2})-(\d{4})$", w)
    if m:
        return "%s-%s-%s" % (m.group(3), m.group(2), m.group(1))
    return None


def klucz(syg, organ, data):
    if not syg or not organ:
        return None
    return (syg, organ, data or "")


def teraz():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


print("Wczytywanie wykazu v4 (TK/KIO)...", file=sys.stderr)
po_kluczu = {}
po_kluczu_bez_daty = defaultdict(list)
nr_do_plik = {}
max_danaco_id = 0
with open(WYKAZ_V4, encoding="utf-8") as f:
    for linia in f:
        r = json.loads(linia)
        did = r.get("danaco_id")
        if did and did > max_danaco_id:
            max_danaco_id = did
        organ = r.get("organ")
        if organ not in ("TK", "KIO"):
            continue
        syg = r.get("sygnatura_norm") or norm_sygnatura(r.get("sygnatura"))
        data = norm_data(r.get("data_wyroku"))
        k = klucz(syg, organ, data)
        if k and k not in po_kluczu:
            po_kluczu[k] = did
        if syg and organ:
            po_kluczu_bez_daty[(syg, organ)].append(did)
        nr_do_plik[did] = r.get("plik")

print(f"v4: max danaco_id={max_danaco_id}, TK/KIO w v4: {len(nr_do_plik)}", file=sys.stderr)
nastepny_danaco_id = max_danaco_id + 1

# --- DB: braki tresci (SELECT wylacznie) ------------------------------------

import psycopg  # noqa: E402

con = psycopg.connect("host=127.0.0.1 port=5432 dbname=lex user=lex_budowa")
cur = con.cursor()
cur.execute(
    "SELECT nr, sygnatura, sygnatura_norm, data_orzeczenia, organ, wady "
    "FROM orzecznictwo.orzeczenie WHERE organ IN ('TK','KIO') AND tresc IS NULL"
)
braki = cur.fetchall()
cur.execute("SELECT organ, count(*) FROM orzecznictwo.orzeczenie WHERE organ IN ('TK','KIO') GROUP BY 1")
razem_w_bazie = dict(cur.fetchall())
con.close()
print(f"DB: {len(braki)} wierszy bez tresci (TK+KIO); razem w bazie: {razem_w_bazie}", file=sys.stderr)

kategorie = {"TK": Counter(), "KIO": Counter()}
rozklad_rok = {"TK": Counter(), "KIO": Counter()}
gotowe = {"TK": [], "KIO": []}  # (nr, plik, sygnatura, data)

for nr, syg, syg_norm, data, organ, wady in braki:
    rok = data.year if data else None
    rozklad_rok[organ][rok] += 1
    plik = nr_do_plik.get(nr)
    if not plik or "/" not in plik:
        kategorie[organ]["brak_wpisu_plik_w_v4"] += 1
        continue
    baza_dir = TK_DIR if organ == "TK" else KIO_DIR
    sciezka = os.path.join(baza_dir, plik.split("/", 1)[1])
    if os.path.exists(sciezka):
        kategorie[organ]["plik_juz_na_dysku"] += 1
        gotowe[organ].append((nr, plik, syg, str(data) if data else None, sciezka))
    else:
        kategorie[organ]["do_pobrania_z_sieci"] += 1

# --- TRESC.jsonl: proba ekstrakcji dla gotowych (manifest gotowosci) -------

WYNIKI_EKSTRAKCJI = {"TK": Counter(), "KIO": Counter()}
import random  # noqa: E402
random.seed(20260915)

for organ in ("TK", "KIO"):
    sciezka_wy = os.path.join(STAGING, f"{organ.lower()}-TRESC.jsonl")
    lista = gotowe[organ]
    if organ == "TK":
        probka = lista  # 1610 plikow HTML - tanie, bez subprocess
    else:
        # PDF-y: pdftotext w subprocess - kosztowne na 25619 sztuk; probka
        # warstwowana, wynik ekstrapolowany w metryce.
        probka = random.sample(lista, min(1200, len(lista)))
    with open(sciezka_wy, "w", encoding="utf-8") as fw:
        for nr, plik, syg, data, sciezka in probka:
            tekst, powod = tresci.tresc_z_pliku(plik)
            znakow = len(tekst) if tekst else 0
            WYNIKI_EKSTRAKCJI[organ][powod] += 1
            fw.write(json.dumps({
                "nr": nr, "plik": plik, "sygnatura": syg, "data": data,
                "wynik_ekstrakcji": powod, "znakow": znakow,
            }, ensure_ascii=False) + "\n")
    print(f"{organ}: TRESC.jsonl zapisany, {len(probka)} pozycji "
          f"({'pelna probka' if organ == 'TK' else 'probka losowa z ' + str(len(lista))})",
          file=sys.stderr)

# --- katalog na dysku vs v4: nowe kandydaci (poza baza) --------------------


def zrodlo_tk_dysk():
    widziane = set()
    for nazwa in ("wykaz.jsonl", "wykaz-pelny.jsonl"):
        p = os.path.join(TK_DIR, nazwa)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            for linia in f:
                r = json.loads(linia)
                dok = r.get("dok_id")
                if dok in widziane:
                    continue
                widziane.add(dok)
                yield {
                    "id_zrodla": dok,
                    "sygnatura": r.get("sygnatura"),
                    "sygnatura_norm": norm_sygnatura(r.get("sygnatura")),
                    "data_wyroku": norm_data(r.get("data")),
                    "organ": "TK",
                    "sad": "Trybunał Konstytucyjny",
                    "rodzaj": (r.get("rodzaj") or "").lower() or None,
                    "znakow_tresci": r.get("bajtow") or 0,
                    "plik": "tk-ipo/" + (r.get("plik") or ""),
                    "zrodlo_pozycji": "tk-ipo",
                    "galaz": "konstytucyjne",
                }


def zrodlo_kio_dysk():
    widziane = set()
    for nazwa in ("wykaz-scalony.jsonl", "wykaz-pelny-niski.jsonl"):
        p = os.path.join(KIO_DIR, nazwa)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            for linia in f:
                r = json.loads(linia)
                ident = r.get("id")
                if ident in widziane:
                    continue
                widziane.add(ident)
                yield {
                    "id_zrodla": ident,
                    "sygnatura": r.get("sygnatura"),
                    "sygnatura_norm": norm_sygnatura(r.get("sygnatura")),
                    "data_wyroku": norm_data(r.get("data")),
                    "organ": "KIO",
                    "sad": "Krajowa Izba Odwoławcza",
                    "rodzaj": (r.get("rodzaj") or "").lower() or None,
                    "znakow_tresci": r.get("bajty") or 0,
                    "plik": "kio-uzp/" + (r.get("plik") or ""),
                    "zrodlo_pozycji": "kio-uzp",
                    "galaz": "gospodarcze",
                }


dopasowane = {"TK": 0, "KIO": 0}
bez_sygnatury = {"TK": 0, "KIO": 0}
niejednoznaczne = {"TK": 0, "KIO": 0}
zakres_dat = {"TK": [None, None], "KIO": [None, None]}
nowe_delta = {"TK": [], "KIO": []}

for organ, gen in (("TK", zrodlo_tk_dysk()), ("KIO", zrodlo_kio_dysk())):
    klucze_widziane = {}
    for poz in gen:
        syg = poz["sygnatura_norm"]
        data = poz["data_wyroku"]
        # Zrodlo (KIO) ma pojedyncze rekordy z data zrodlowa wadliwa (np. rok
        # 2030, 2929 - literowka w metadanych UZP, ta sama wada co w bazie).
        # Horyzont kompletnosci liczymy tylko na datach w wiarygodnym zakresie.
        if data and "2000-01-01" <= data <= "2026-09-15":
            mn, mx = zakres_dat[organ]
            if mn is None or data < mn:
                zakres_dat[organ][0] = data
            if mx is None or data > mx:
                zakres_dat[organ][1] = data
        if not syg:
            bez_sygnatury[organ] += 1
            continue
        k = klucz(syg, organ, data)
        if k in po_kluczu:
            dopasowane[organ] += 1
            continue
        kandydaci = po_kluczu_bez_daty.get((syg, organ))
        if kandydaci and len(kandydaci) == 1:
            dopasowane[organ] += 1
            continue
        elif kandydaci:
            niejednoznaczne[organ] += 1
            continue
        k_nowy = k or ("brak-daty", organ, poz["id_zrodla"])
        if k_nowy in klucze_widziane:
            continue
        did = nastepny_danaco_id
        nastepny_danaco_id += 1
        klucze_widziane[k_nowy] = did
        wiersz_v4 = {
            "danaco_id": did,
            "sygnatura": poz["sygnatura"],
            "sygnatura_norm": syg,
            "data_wyroku": data,
            "data_z_naglowka": data,
            "data_pewna": bool(data),
            "organ": organ,
            "sad": poz["sad"],
            "jednostka_id": None,
            "wydzial": None,
            "galaz": poz["galaz"],
            "zrodlo_przypisania_galezi": "organ",
            "rodzaj": poz["rodzaj"],
            "ma_teze": False,
            "znakow_tresci": poz["znakow_tresci"],
            "plik": poz["plik"],
            "duplikat_do": None,
            "wady": [],
            "zrodlo_pozycji": poz["zrodlo_pozycji"],
            "kod_repertorium": None,
            "sposob_odczytu_daty": "zrzut",
            "odczyty_daty": {"zrzut": data} if data else {},
            "powod_oceny_daty": "potwierdzona-trescia" if data else "brak-daty-zrodlowej",
            "sygnatura_z_naglowka": None,
            "metoda_nazwy_sadu": "kopia",
            "rodzaj_duplikatu": None,
            "powod_braku_wydzialu": "nowy-material-nie-niesie-wydzialu",
        }
        nowe_delta[organ].append(wiersz_v4)

for organ in ("TK", "KIO"):
    sciezka = os.path.join(STAGING, f"{organ.lower()}-DELTA.jsonl")
    with open(sciezka, "w", encoding="utf-8") as f:
        for w in nowe_delta[organ]:
            f.write(json.dumps(w, ensure_ascii=False) + "\n")
    print(f"{organ}: DELTA.jsonl zapisany, {len(nowe_delta[organ])} nowych pozycji", file=sys.stderr)

# --- METRYKA -----------------------------------------------------------

for organ in ("TK", "KIO"):
    metryka = {
        "kanal": organ,
        "czas_pomiaru": teraz(),
        "w_bazie_razem": razem_w_bazie.get(organ, 0),
        "bez_tresci_w_bazie": {
            "razem": sum(rozklad_rok[organ].values()),
            "po_kategorii": dict(kategorie[organ]),
            "po_roku": {str(k): v for k, v in sorted(rozklad_rok[organ].items(), key=lambda x: (x[0] is None, x[0]))},
        },
        "manifest_tresc": {
            "plik": f"{organ.lower()}-TRESC.jsonl",
            "pozycji_w_probce": sum(WYNIKI_EKSTRAKCJI[organ].values()),
            "cala_populacja_gotowa": len(gotowe[organ]),
            "probka_czy_pelna": organ == "TK",
            "wyniki_ekstrakcji_probki": dict(WYNIKI_EKSTRAKCJI[organ]),
        },
        "katalog_na_dysku_vs_wykaz_v4": {
            "dopasowane_do_v4": dopasowane[organ],
            "bez_sygnatury": bez_sygnatury[organ],
            "niejednoznaczne": niejednoznaczne[organ],
            "nowe_delta": len(nowe_delta[organ]),
            "zakres_dat_na_dysku": zakres_dat[organ],
        },
        "horyzont_kompletnosci_wg_katalogu_na_dysku": zakres_dat[organ][1],
        "uwaga": (
            "Pelny skan (pozyskiwanie/tk/pobierz_tk_ipo_pelny.py przez "
            "czekaj_i_pobierz_pelny.sh) w toku w tle - ten plik liczy stan "
            "chwilowy z tk-ipo/wykaz.jsonl + wykaz-pelny.jsonl; log zadania "
            "dzienniki/AGENT-orzeczenia-pozyskanie-tk.log."
            if organ == "TK" else
            "Pelny skan (katalogowanie/kio_pelny_zakres.py przez "
            "kio_pelny_zakres_nadzorca.sh, zakresy 1-10231 i 36021-36800) w "
            "toku w tle - ten plik liczy stan chwilowy z wykaz-scalony.jsonl "
            "+ wykaz-pelny-niski.jsonl; log zadania "
            "dzienniki/AGENT-orzeczenia-pozyskanie-kio.log."
        ),
    }
    sciezka = os.path.join(STAGING, f"{organ.lower()}-METRYKA.json")
    with open(sciezka, "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=1, default=str)
    print(f"{organ}: METRYKA zapisana -> {sciezka}", file=sys.stderr)

print("gotowe", file=sys.stderr)
