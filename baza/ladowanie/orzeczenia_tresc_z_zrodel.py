#!/usr/bin/env python3
"""Treść orzeczeń „po kluczu" (sygnatura_norm + data) dla wierszy z wadą
brak-u-zrodla — domknięcie luki treści z czterech torów spoza wyciągu starej bazy.

DZIURA
------
2 711 702 wiersze orzecznictwo.orzeczenie mają `znakow_tresci = 0`, pustą `tresc`
i wadę `brak-u-zrodla` (treści nie było w wyciągu, nie że nie ma jej nigdzie).
W `zrodla/orzecznictwo/` leży treść w czterech torach. Ten ładowacz przypina
ją do wiersza po kluczu `upper(sygnatura_norm) | data_orzeczenia` i zdejmuje wadę.

TORY (priorytet malejąco — przy tym samym kluczu wygrywa mocniejszy tor)
  0 sn-z-bazy   standardyprawa-z-bazy/**/*.txt  — nagłówek Sygnatura:/Data:, blok po „TRESC\\n----"
  1 standardyprawa standardyprawa/.../wchloniete/*.jsonl — pola sygnatura_norm, data_wyroku, tekst
  2 portal        portal-ms-tresc/*.jsonl — klucz z <signature>/<date> w `szczegoly`, treść z_xpart(tresc)
  3 bez-pliku     bez-pliku-zrodlowego/**/*.txt — jak tor 0, z odsianiem interpretacji (Zrodlo: eureka)
Przy remisie w obrębie toru wygrywa dłuższy oczyszczony tekst. Portal: gdy jeden
klucz ma kilka rekordów (części SENTENCE/REASON tej samej sprawy) — sklejamy je
w stałej kolejności typu, nie traktujemy jako konfliktu.

BRAMKA PRECYZJI (zero fałszywego przypięcia)
  Wypełniamy TYLKO klucze krotności = 1 (dokładnie jeden wiersz-dziura na klucz).
  Krotność > 1 pomijamy i liczymy — na (sygnatura+data) kolidują różne sądy/sprawy,
  a sąd nie rozstrzyga (część wierszy ma sad_id NULL). UPDATE ma warunek
  `coalesce(znakow_tresci,0)=0` — idempotentny, nie nadpisuje istniejącej treści.

TRYBY
  --na-sucho (domyślny) — próba 500–2000 dopasowań; raport, próbka UPDATE-ów i plik
     kontrolny do oględzin. ZERO zapisu do bazy.
  --wykonaj (koordynator) — realny load partiami: COPY dopasowań c=1 do TEMP, jeden
     UPDATE...FROM po nr, w transakcji na partię (nie blokuje :8713/:8761). Idempotentny
     i wznawialny (powtórka trafia w warunek znakow=0). Embeddingów/Qdranta NIE rusza.

Zasięg tych czterech torów to ~24,8 % dziury z kluczem, bezpiecznie (c=1) ~14,6 % —
nie 90 %. Resztę domyka tor korpus/`plik` (orzeczenia_tresc.py). To narzędzie zdejmuje
tylko brak-u-zrodla z kluczy jednokrotnych.

KOMENDY
  LEX_DSN="host=127.0.0.1 dbname=lex user=lex_budowa" \\
  /danaco/programy/srodowiska/lex/bin/python3 baza/ladowanie/orzeczenia_tresc_z_zrodel.py --na-sucho --probka 2000
  ... orzeczenia_tresc_z_zrodel.py --wykonaj --tylko-c1 --partia 50000
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
import sys
import time
from pathlib import Path

TU = Path(__file__).resolve().parent
if str(TU) not in sys.path:
    sys.path.insert(0, str(TU))

import orzeczenia_tresc as T  # z_xpart, z_html, sprzataj — nie dublujemy ekstraktorów

KORZEN = TU.parents[1]
ZRODLA = KORZEN / "zrodla_biblioteka" / "orzecznictwo"
DZIENNIKI = KORZEN / "dzienniki"
RAPORT_DOMYSLNY = Path(
    "/danaco/uzytkownik/danaco-root/tmp/claude-1001/"
    "-danaco-projekty-danaco-lex/cf475d36-d472-4998-9ba1-08f9f4815491/scratchpad"
)

DSN_DOMYSLNY = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
ETAP = "tresc-po-kluczu"
SKRYPT = "baza/ladowanie/orzeczenia_tresc_z_zrodel.py"

# Katalogi torów.
TXT_SN = ZRODLA / "standardyprawa-z-bazy"
JSONL_SP = ZRODLA / "standardyprawa" / "standardyprawa" / "wchloniete"
PORTAL = ZRODLA / "portal-ms-tresc"
TXT_BEZ = ZRODLA / "bez-pliku-zrodlowego"

# Priorytet toru — mniejsza liczba wygrywa przy tym samym kluczu.
RANGA_TORU = {"sn-z-bazy": 0, "standardyprawa": 1, "portal": 2, "bez-pliku": 3}

RX_SYG = re.compile(r"^Sygnatura:\s*(.+)$", re.M)
RX_DAT = re.compile(r"^Data:\s*(\d{4}-\d{2}-\d{2})", re.M)
RX_SAD = re.compile(r"^Sad:\s*(.+)$", re.M)
RX_ZRODLO = re.compile(r"^Zrodlo:\s*(.+)$", re.M)
RX_TRESC = re.compile(r"\nTRESC\n-+\n", re.S)
RX_SIG_X = re.compile(r"<signature>(.*?)</signature>", re.S)
RX_DAT_X = re.compile(r"<date>(\d{4}-\d{2}-\d{2})")
RX_TYP_X = re.compile(r"<type>(.*?)</type>", re.S)
RX_ID_PORTAL = re.compile(r"^(\d+)_(.+?)_(\d{4})_[A-Za-z]+_(\d{4}-\d{2}-\d{2})")

# Kolejność sklejania części portalu: rozstrzygnięcie przed uzasadnieniem.
RANGA_TYPU = {"REGULATION": 0, "SENTENCE": 1, "DECISION": 2, "RECORD": 3,
              "OTHER": 4, "REASON": 5}
MIN_ZNAKOW = 200  # krótszy „ogon" to nagłówek bez treści, nie orzeczenie


def norm(s: str | None) -> str:
    """Ta sama normalizacja, którą liczono sygnatura_norm w wykazie i pomiarze:
    wielkie litery + zwężenie spacji. sygnatura_norm w bazie jest już kanoniczna,
    ale txt z bez-pliku niosą sygnaturę surową — normalizujemy obustronnie."""
    return " ".join((s or "").upper().split())


def klucz(sygn: str | None, data) -> str:
    return norm(sygn) + "|" + str(data)[:10]


def sad_organ(nazwa: str | None) -> str | None:
    """Zgrubna mapa nazwy sądu ze źródła na `organ` z bazy — tylko do kontroli
    zgodności sprawy w próbce, nie do dopasowania."""
    n = (nazwa or "").lower()
    if "najwyższy" in n and "administ" not in n:
        return "SN"
    if "naczelny sąd administ" in n:
        return "NSA"
    if "wojewódzki sąd administ" in n:
        return "WSA"
    if "trybunał konstytu" in n:
        return "TK"
    if "apelacyjny" in n:
        return "SA"
    if "okręgowy" in n:
        return "SO"
    if "rejonowy" in n:
        return "SR"
    if "powszechny" in n:
        return "powszechny"
    return None


# --- Ekstrakcja z toru ------------------------------------------------------


def _tresc_txt(tekst: str) -> str | None:
    ciecie = RX_TRESC.search(tekst)
    if not ciecie:
        return None
    return T.sprzataj(tekst[ciecie.end():])


def pozycje_txt(katalog: Path, tor: str, odsiej_eureka: bool, limit: int = 0):
    """(klucz, treść, meta) z toru plik-na-orzeczenie. `meta` niesie sygnaturę,
    datę i sąd ze źródła — do pliku kontrolnego. `limit` ogranicza liczbę
    czytanych plików (tryb próby)."""
    pliki = sorted(katalog.rglob("*.txt")) if katalog.exists() else []
    if limit:
        krok = max(1, len(pliki) // limit)
        pliki = pliki[::krok][:limit]
    for p in pliki:
        try:
            tekst = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if odsiej_eureka:
            z = RX_ZRODLO.search(tekst)
            if z and z.group(1).strip().lower() == "eureka":
                continue
        s, d = RX_SYG.search(tekst), RX_DAT.search(tekst)
        if not (s and d):
            continue
        tresc = _tresc_txt(tekst)
        if not tresc or len(tresc) < MIN_ZNAKOW:
            continue
        sad = RX_SAD.search(tekst)
        meta = {"sygn": s.group(1).strip(), "data": d.group(1),
                "sad": sad.group(1).strip() if sad else None, "tor": tor}
        yield klucz(s.group(1), d.group(1)), tresc, meta


def _spread(pliki: list[Path], limit: int) -> list[Path]:
    """Próba rozłożona po całym torze, nie pierwsze N plików: najstarsze roczniki
    są najuboższe w dopasowania i same nie mówią nic o całości toru."""
    if not limit or len(pliki) <= limit:
        return pliki
    krok = len(pliki) / limit
    return [pliki[int(i * krok)] for i in range(limit)]


def pozycje_standardyprawa(katalog: Path, limit_plikow: int = 0):
    pliki = sorted(katalog.glob("*.jsonl")) if katalog.exists() else []
    pliki = _spread(pliki, limit_plikow)
    for p in pliki:
        for r in _wiersze(p):
            s = r.get("sygnatura_norm") or r.get("sygnatura")
            d = r.get("data_wyroku")
            if not (s and d):
                continue
            tresc = T.sprzataj(r.get("tekst"))
            if not tresc or len(tresc) < MIN_ZNAKOW:
                continue
            meta = {"sygn": str(s), "data": str(d)[:10],
                    "sad": r.get("sad"), "tor": "standardyprawa"}
            yield klucz(s, d), tresc, meta


def _klucz_portalu(r: dict) -> tuple[str, str] | None:
    """(sygnatura, data) portalu: najpierw z <signature>/<date> w `szczegoly`
    (pewniejsze), w razie braku — z identyfikatora rekordu."""
    sz = str(r.get("szczegoly") or "")
    ms, md = RX_SIG_X.search(sz), RX_DAT_X.search(sz)
    if ms and md and ms.group(1).strip():
        return ms.group(1).strip(), md.group(1)
    m = RX_ID_PORTAL.match(str(r.get("id") or ""))
    if m:
        sg = re.sub(r"\b0+(\d)", r"\1", m.group(2).replace("_", " "))
        return f"{sg}/{m.group(3)[2:]}", m.group(4)
    return None


def _ranga_typu_portalu(r: dict) -> int:
    sz = str(r.get("szczegoly") or "")
    m = RX_TYP_X.search(sz)
    pierwszy = (m.group(1).split(",")[0].strip().upper() if m else "")
    return RANGA_TYPU.get(pierwszy, 9)


def czesci_portalu(katalog: Path, cel: set | None, limit_plikow: int = 0):
    """(klucz, [(ranga, treść)], meta) — części tej samej sprawy zebrane pod
    jeden klucz, do sklejenia w kolejności typu. `cel` (gdy podany) zawęża do
    kluczy, które są w bazie — reszty nie ekstrahujemy."""
    pliki = sorted(katalog.glob("*.jsonl")) if katalog.exists() else []
    pliki = _spread(pliki, limit_plikow)
    zebrane: dict[str, dict] = {}
    for p in pliki:
        for r in _wiersze(p):
            kd = _klucz_portalu(r)
            if not kd:
                continue
            k = klucz(kd[0], kd[1])
            if cel is not None and k not in cel:
                continue
            surowy = r.get("tresc")
            if not surowy:
                continue
            tresc = T.z_xpart(surowy)
            if not tresc or len(tresc) < MIN_ZNAKOW:
                continue
            wpis = zebrane.setdefault(
                k, {"czesci": [], "meta": {"sygn": kd[0], "data": kd[1],
                                           "sad": None, "tor": "portal"}})
            wpis["czesci"].append((_ranga_typu_portalu(r), tresc))
    for k, wpis in zebrane.items():
        yield k, wpis["czesci"], wpis["meta"]


def sklej_czesci(czesci: list[tuple[int, str]]) -> str:
    """Sklej części w stałej kolejności typu; przy remisie zachowaj kolejność
    napotkania. Pojedyncza część zwraca się bez zmian."""
    posort = sorted(enumerate(czesci), key=lambda it: (it[1][0], it[0]))
    return "\n\n".join(para[1][1] for para in posort)


def _wiersze(sciezka: Path):
    """Wiersze JSONL bez zależności od bazy (tryb na-sucho działa bez psycopg)."""
    with sciezka.open("rb") as strumien:
        for surowy in strumien:
            surowy = surowy.strip()
            if not surowy:
                continue
            try:
                yield json.loads(surowy.decode("utf-8", "replace"))
            except ValueError:
                continue


# --- Baza -------------------------------------------------------------------


def polacz(dsn: str | None):
    import psycopg
    return psycopg.connect(dsn or os.environ.get("LEX_DSN") or DSN_DOMYSLNY,
                           connect_timeout=15)


def rozwiaz_klucze(pol, kandydaci: dict[str, dict]) -> dict[str, tuple[int, int]]:
    """Klucz kandydata -> (krotność w dziurze, min nr). Złączenie po indeksie
    złożonym orzeczenie_sygnatura; liczy wyłącznie wiersze brak-u-zrodla bez
    treści. sygnatura_norm w bazie jest kanoniczna, więc równość jest dokładna."""
    sn, da = [], []
    for k in kandydaci:
        s, d = k.split("|", 1)
        sn.append(s)
        da.append(d)
    wynik: dict[str, tuple[int, int]] = {}
    with pol.cursor() as kur:
        kur.execute("SET statement_timeout='120s'")
        kur.execute(
            """
            SELECT o.sygnatura_norm, o.data_orzeczenia::text, count(*), min(o.nr)
              FROM orzecznictwo.orzeczenie o
              JOIN unnest(%s::text[], %s::date[]) AS c(sn, d)
                ON o.sygnatura_norm = c.sn AND o.data_orzeczenia = c.d
             WHERE coalesce(o.znakow_tresci, 0) = 0
               AND 'brak-u-zrodla' = any(o.wady)
             GROUP BY 1, 2
            """,
            (sn, da),
        )
        for s, d, c, nr in kur.fetchall():
            wynik[s + "|" + d] = (c, nr)
    return wynik


def mapa_c1_z_bazy(pol) -> tuple[dict[str, int], dict[str, int]]:
    """Pełna mapa dziury: klucz krotności=1 -> nr. Zwraca też rozkład krotności.
    Grupowanie po stronie serwera; do Pythona wraca po jednym wierszu na klucz."""
    c1: dict[str, int] = {}
    rozklad = {"c1": 0, "c2_10": 0, "cB": 0, "kluczy": 0, "wierszy": 0}
    with pol.cursor(name="dziura_klucze") as kur:
        kur.itersize = 100_000
        kur.execute(
            """
            SELECT sygnatura_norm, data_orzeczenia, count(*), min(nr)
              FROM orzecznictwo.orzeczenie
             WHERE coalesce(znakow_tresci, 0) = 0
               AND 'brak-u-zrodla' = any(wady)
               AND sygnatura_norm IS NOT NULL
               AND data_orzeczenia IS NOT NULL
             GROUP BY 1, 2
            """
        )
        for sn, d, c, nr in kur:
            rozklad["kluczy"] += 1
            rozklad["wierszy"] += c
            if c == 1:
                rozklad["c1"] += 1
                c1[norm(sn) + "|" + d.isoformat()] = nr
            elif c <= 10:
                rozklad["c2_10"] += 1
            else:
                rozklad["cB"] += 1
    return c1, rozklad


def szczegoly_wierszy(pol, numery: list[int]) -> dict[int, dict]:
    with pol.cursor() as kur:
        kur.execute(
            """SELECT nr, sygnatura, sygnatura_norm, data_orzeczenia::text,
                      organ, sad_id, coalesce(znakow_tresci, 0)
                 FROM orzecznictwo.orzeczenie WHERE nr = any(%s)""",
            (numery,),
        )
        return {w[0]: {"sygnatura": w[1], "sygnatura_norm": w[2], "data": w[3],
                       "organ": w[4], "sad_id": w[5], "znakow": w[6]}
                for w in kur.fetchall()}


# --- Zbiór dopasowań (priorytet + sklejanie) --------------------------------


def zbierz_kandydatow(limity: dict) -> dict[str, dict]:
    """Skan próby ze wszystkich czterech torów w kolejności priorytetu. Zwraca
    klucz -> {tresc, dl, meta}. Mocniejszy tor nie jest nadpisywany słabszym;
    w obrębie toru wygrywa dłuższy tekst."""
    wybor: dict[str, dict] = {}

    def rozwaz(k, tresc, meta):
        r = RANGA_TORU[meta["tor"]]
        stary = wybor.get(k)
        if stary is None or r < stary["ranga"] or (
                r == stary["ranga"] and len(tresc) > stary["dl"]):
            wybor[k] = {"tresc": tresc, "dl": len(tresc), "meta": meta,
                        "ranga": r}

    for k, tresc, meta in pozycje_txt(TXT_SN, "sn-z-bazy", False,
                                      limity.get("txt_sn", 0)):
        rozwaz(k, tresc, meta)
    for k, tresc, meta in pozycje_standardyprawa(JSONL_SP,
                                                  limity.get("sp_plikow", 0)):
        rozwaz(k, tresc, meta)
    for k, czesci, meta in czesci_portalu(PORTAL, None,
                                           limity.get("portal_plikow", 0)):
        rozwaz(k, sklej_czesci(czesci), meta)
    for k, tresc, meta in pozycje_txt(TXT_BEZ, "bez-pliku", True,
                                      limity.get("txt_bez", 0)):
        rozwaz(k, tresc, meta)
    return wybor


# --- Tryb na-sucho ----------------------------------------------------------


def bieg_na_sucho(a) -> int:
    t0 = time.time()
    raport = Path(a.katalog_raportu)
    raport.mkdir(parents=True, exist_ok=True)

    # Próba: skan ograniczony, tak dobrany, by dać ≥ probka dopasowań c=1 z każdego
    # z czterech torów przy krótkim czasie.
    limity = {"txt_sn": max(a.probka, 1500), "sp_plikow": 5,
              "portal_plikow": 8, "txt_bez": max(a.probka * 3, 4000)}
    kandydaci = zbierz_kandydatow(limity)

    with polacz(a.dsn) as pol:
        rozw = rozwiaz_klucze(pol, kandydaci)
        c1 = {k: nr for k, (c, nr) in rozw.items() if c == 1}
        numery = list(c1.values())[: a.probka]
        szczegoly = szczegoly_wierszy(pol, numery)

    trafione = {k: kandydaci[k] for k in rozw}
    per_tor = {}
    for k, (c, _nr) in rozw.items():
        t = kandydaci[k]["meta"]["tor"]
        d = per_tor.setdefault(t, {"trafione": 0, "c1": 0, "c2_10": 0, "cB": 0})
        d["trafione"] += 1
        d["c1" if c == 1 else ("c2_10" if c <= 10 else "cB")] += 1

    # Plik kontrolny: baza vs źródło dla próbki c=1.
    kontrola = raport / "orzeczenia_tresc_z_zrodel-kontrola.tsv"
    rozbieznych_sygn = 0
    rozbieznych_sad = 0
    with kontrola.open("w", encoding="utf-8") as f:
        f.write("nr\tsygn_baza\tsygn_zrodlo\tdata_baza\tdata_zrodlo\t"
                "organ_baza\tsad_zrodlo\tznakow\tpoczatek_tresci\n")
        for k, nr in list(c1.items())[: a.probka]:
            w = szczegoly.get(nr)
            kd = kandydaci[k]
            if not w:
                continue
            if norm(w["sygnatura_norm"]) != norm(kd["meta"]["sygn"]) or \
                    w["data"] != kd["meta"]["data"]:
                rozbieznych_sygn += 1
            oczek = sad_organ(kd["meta"]["sad"])
            if oczek and w["organ"] and oczek != w["organ"]:
                rozbieznych_sad += 1
            poczatek = kd["tresc"][:200].replace("\t", " ").replace("\n", " ")
            f.write(f"{nr}\t{w['sygnatura_norm']}\t{kd['meta']['sygn']}\t"
                    f"{w['data']}\t{kd['meta']['data']}\t{w['organ']}\t"
                    f"{kd['meta']['sad']}\t{len(kd['tresc'])}\t{poczatek}\n")

    # Próbka UPDATE-ów do oględzin (bez wykonania).
    probka_sql = raport / "orzeczenia_tresc_z_zrodel-updates.sample.sql"
    with probka_sql.open("w", encoding="utf-8") as f:
        f.write("-- Próbka UPDATE-ów (podgląd, NIE do uruchomienia — realny load "
                "idzie przez COPY do TEMP + jeden UPDATE...FROM, tryb --wykonaj).\n")
        for k, nr in list(c1.items())[:50]:
            tresc = kandydaci[k]["tresc"].replace("'", "''")
            f.write(
                f"UPDATE orzecznictwo.orzeczenie SET tresc='{tresc[:4000]}…', "
                f"znakow_tresci={len(kandydaci[k]['tresc'])}, "
                f"wady=array_remove(wady,'brak-u-zrodla') "
                f"WHERE nr={nr} AND coalesce(znakow_tresci,0)=0;\n")

    dlugosci = sorted(len(kandydaci[k]["tresc"]) for k in c1)
    metryka = {
        "etap": ETAP, "skrypt": SKRYPT, "tryb": "na-sucho",
        "czas": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "sekund": round(time.time() - t0, 1),
        "probka": a.probka,
        "kandydatow_ze_zrodel": len(kandydaci),
        "trafionych_w_dziure": len(trafione),
        "c1_bezpiecznych": sum(1 for _k, (c, _n) in rozw.items() if c == 1),
        "c2_10_odlozonych": sum(1 for _k, (c, _n) in rozw.items() if 2 <= c <= 10),
        "cB_pominietych": sum(1 for _k, (c, _n) in rozw.items() if c > 10),
        "per_tor": per_tor,
        "kontrola_probki": {
            "sprawdzonych": min(len(c1), a.probka),
            "rozbieznych_sygn_data": rozbieznych_sygn,
            "rozbieznych_sad": rozbieznych_sad,
        },
        "dlugosc_tresci": {
            "min": dlugosci[0] if dlugosci else 0,
            "mediana": dlugosci[len(dlugosci) // 2] if dlugosci else 0,
            "max": dlugosci[-1] if dlugosci else 0,
        },
        "pliki": {"kontrola": str(kontrola), "probka_sql": str(probka_sql)},
        "uwaga": "Zasięg 4 torów ~24,8% dziury; bezpiecznie (c=1) ~14,6%. "
                 "Reszta idzie torem korpus/plik (orzeczenia_tresc.py).",
    }
    metryka_plik = raport / "orzeczenia_tresc_z_zrodel-raport.json"
    metryka_plik.write_text(json.dumps(metryka, ensure_ascii=False, indent=1),
                            encoding="utf-8")
    print(json.dumps(metryka, ensure_ascii=False, indent=1))
    print(f"\nRaport: {metryka_plik}\nKontrola: {kontrola}\n"
          f"Próbka SQL: {probka_sql}", file=sys.stderr)
    if rozbieznych_sygn:
        print("BRAMKA: rozbieżne sygnatura/data w próbce — wstrzymaj load.",
              file=sys.stderr)
        return 1
    return 0


# --- Tryb wykonaj (koordynator) ---------------------------------------------


def upewnij_indeks(pol) -> None:
    """Indeks złożony (sygnatura_norm, data_orzeczenia) rozwiązuje klucz->nr.
    Gdy go nie ma — zakładamy CONCURRENTLY, bez blokady tabeli. Zwykle istnieje."""
    with pol.cursor() as kur:
        kur.execute("SELECT to_regclass('orzecznictwo.orzeczenie_sygnatura')")
        if kur.fetchone()[0] is not None:
            return
    pol.autocommit = True
    with pol.cursor() as kur:
        kur.execute(
            "CREATE INDEX CONCURRENTLY IF NOT EXISTS orzeczenie_sygnatura "
            "ON orzecznictwo.orzeczenie (sygnatura_norm, data_orzeczenia)")
    pol.autocommit = False


def wsad_ze_zrodel(c1: dict[str, int]):
    """(nr, treść, znakow) dla kluczy c=1, tory w kolejności priorytetu. Klucz
    domknięty przez mocniejszy tor nie jest ruszany przez słabszy; portal skleja
    części. Treść trzymamy tylko dla kluczy z `c1` — pamięć ograniczona do dziury."""
    gotowe: set[str] = set()

    def z_txt(katalog, tor, odsiej):
        biezace: dict[str, tuple[int, str]] = {}
        for k, tresc, _meta in pozycje_txt(katalog, tor, odsiej):
            if k in gotowe or k not in c1:
                continue
            stary = biezace.get(k)
            if stary is None or len(tresc) > stary[0]:
                biezace[k] = (len(tresc), tresc)
        for k, (dl, tresc) in biezace.items():
            gotowe.add(k)
            yield c1[k], tresc, dl

    def z_standardyprawa():
        biezace: dict[str, tuple[int, str]] = {}
        for k, tresc, _meta in pozycje_standardyprawa(JSONL_SP):
            if k in gotowe or k not in c1:
                continue
            stary = biezace.get(k)
            if stary is None or len(tresc) > stary[0]:
                biezace[k] = (len(tresc), tresc)
        for k, (dl, tresc) in biezace.items():
            gotowe.add(k)
            yield c1[k], tresc, dl

    def z_portalu():
        cel = {k for k in c1 if k not in gotowe}
        for k, czesci, _meta in czesci_portalu(PORTAL, cel):
            if k in gotowe:
                continue
            tresc = sklej_czesci(czesci)
            gotowe.add(k)
            yield c1[k], tresc, len(tresc)

    yield from z_txt(TXT_SN, "sn-z-bazy", False)
    yield from z_standardyprawa()
    yield from z_portalu()
    yield from z_txt(TXT_BEZ, "bez-pliku", True)


def wyladuj_partie(pol, partia: list[tuple[int, str, int]]) -> int:
    """Jedna partia: COPY do TEMP + jeden UPDATE...FROM po nr z warunkiem
    znakow=0 (idempotencja) i array_remove wady. Transakcja na partię — nie
    trzyma długiej blokady na orzecznictwo.orzeczenie."""
    with pol.cursor() as kur:
        kur.execute("SET lock_timeout='30s'")
        kur.execute("SET statement_timeout='30min'")
        kur.execute(
            "CREATE TEMP TABLE _wsad (nr bigint PRIMARY KEY, tresc text, "
            "znakow int) ON COMMIT DROP")
        with kur.copy("COPY _wsad (nr, tresc, znakow) FROM STDIN") as kopia:
            for nr, tresc, znakow in partia:
                kopia.write_row([nr, tresc, znakow])
        kur.execute(
            """
            UPDATE orzecznictwo.orzeczenie o
               SET tresc = w.tresc,
                   znakow_tresci = w.znakow,
                   wady = array_remove(o.wady, 'brak-u-zrodla')
              FROM _wsad w
             WHERE o.nr = w.nr
               AND coalesce(o.znakow_tresci, 0) = 0
            """)
        zmienionych = kur.rowcount
    pol.commit()
    return zmienionych


def bieg_wykonaj(a) -> int:
    t0 = time.time()
    with polacz(a.dsn) as pol:
        pol.autocommit = False
        upewnij_indeks(pol)
        print("buduję mapę dziury c=1…", flush=True)
        c1, rozklad = mapa_c1_z_bazy(pol)
        print(f"c=1 kluczy: {len(c1):,} | rozkład: {rozklad}", flush=True)

        wsad, partia = 0, []
        zmienionych = 0
        for wiersz in wsad_ze_zrodel(c1):
            partia.append(wiersz)
            wsad += 1
            if len(partia) >= a.partia:
                zmienionych += wyladuj_partie(pol, partia)
                print(f"  partia: dopasowań {wsad:,} zmienionych {zmienionych:,}",
                      flush=True)
                partia = []
        if partia:
            zmienionych += wyladuj_partie(pol, partia)

    metryka = {
        "etap": ETAP, "skrypt": SKRYPT, "tryb": "wykonaj",
        "czas": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
        "sekund": round(time.time() - t0, 1),
        "partia": a.partia,
        "dziura_rozklad": rozklad,
        "dopasowan_ze_zrodel": wsad,
        "wierszy_zmienionych": zmienionych,
        "uwaga": "Embeddingów i Qdranta nie ruszano — osobny, późniejszy etap.",
    }
    DZIENNIKI.mkdir(parents=True, exist_ok=True)
    (DZIENNIKI / "orzeczenia-tresc-po-kluczu.json").write_text(
        json.dumps(metryka, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(metryka, ensure_ascii=False, indent=1))
    return 0


# --- Linia poleceń ----------------------------------------------------------


def main() -> int:
    ap = argparse.ArgumentParser(description="Treść orzeczeń po kluczu (c=1).")
    tryb = ap.add_mutually_exclusive_group()
    tryb.add_argument("--na-sucho", action="store_true",
                      help="domyślny; liczy na plikach, nie dotyka bazy")
    tryb.add_argument("--wykonaj", action="store_true",
                      help="realny load partiami (koordynator)")
    ap.add_argument("--probka", type=int, default=2000,
                    help="liczba dopasowań c=1 do kontroli (na-sucho, 500–2000)")
    ap.add_argument("--tylko-c1", action="store_true", default=True,
                    help="ładuj tylko krotność=1 (bramka precyzji, zawsze)")
    ap.add_argument("--partia", type=int, default=50000,
                    help="rozmiar partii UPDATE (wykonaj)")
    ap.add_argument("--dsn", default=None, help="DSN PostgreSQL (albo LEX_DSN)")
    ap.add_argument("--katalog-raportu", default=str(RAPORT_DOMYSLNY),
                    help="katalog na raport, kontrolę i próbkę SQL (na-sucho)")
    a = ap.parse_args()
    if a.wykonaj:
        return bieg_wykonaj(a)
    return bieg_na_sucho(a)


if __name__ == "__main__":
    raise SystemExit(main())
