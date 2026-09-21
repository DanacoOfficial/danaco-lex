#!/usr/bin/env python3
"""⛔ USŁUGA PRACUJE NA NIEPEŁNEJ BAZIE — DO PRZEBUDOWY PO DOMKNIĘCIU BAZY.

Wektory pokrywają 5 % przepisów i 0 % orzecznictwa; indeksy GIN skasowane
18.09.2026. Wyniki nie są miarodajne. Szczegóły i plan: UWAGA-NIEPELNA-BAZA.md
w tym katalogu. Nie rozbudowywać, nie odtwarzać indeksów pełnotekstowych.
API LEX v2 — zgodne z kontraktem api_lex.py, nad nową bazą PostgreSQL `lex`.

Zastępuje usługę danaco-lex-api (lex.db, 10.66.0.2:8761) tym samym zestawem tras
i tym samym kształtem odpowiedzi, żeby klienci nie wymagali zmian:
  • mosty MCP (most_lex.py: lex_szukaj, lex_pakiet, lex_artykul, lex_orzecznictwo,
    lex_komentarz, lex_szukaj_z_parametrami, lex_akt_spis, lex_akt_nawigacja,
    lex_wiernosc_cytatu),
  • most przepisów e-kancelaria (most_przepisy.py, nagłówek X-Danaco-Klucz),
  • witryna danaco-lex.pl (rozmowa-most.ts: /narzedzie_szukaj, /orzeczenie).

Skąd dane:
  • PostgreSQL `lex` (rola lex_odczyt) — akty, jednostki, brzmienia, orzeczenia,
    tezy, autotezy, komentarze, linie, rejestr numerów DanacoLex;
  • usługa zapytań (127.0.0.1:8713) — wyszukiwanie opisowe trzema torami z RRF
    oraz treść orzeczenia (składowana w plikach źródeł, nie w bazie).

Nasłuch wyłącznie na 127.0.0.1. Uwierzytelnienie: X-Danaco-Lex-Token albo
X-Danaco-Klucz z listy LEX_API_TOKENY; GET /zdrowie bez tokenu.
"""
from __future__ import annotations

import hmac
import json
import os
import re
import sys
import threading
import time
import unicodedata
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib import error, request

import psycopg
from psycopg.rows import dict_row

ADRES = os.environ.get("LEX_API_ADRES", "127.0.0.1")
PORT = int(os.environ.get("LEX_API_PORT", "8761"))
USLUGA = os.environ.get("LEX_USLUGA_URL", "http://127.0.0.1:8713").rstrip("/")
DSN = os.environ.get("LEX_PG_DSN", "")
TOKENY = tuple(t.strip() for t in os.environ.get("LEX_API_TOKENY", "").split(",") if t.strip())
WERSJA_KONTRAKTU = "2.0-postgresql-2026-09-15"
MAKS_LIMIT = 50
RANGA_ORGANU = {"TK": 0, "SN": 1, "NSA": 2, "TSUE": 3, "ETPCz": 4, "SA": 5, "WSA": 6,
                "SO": 7, "SR": 8, "KIO": 9, "inny": 10, "powszechny": 11}
RANGA_TEZY = {"z-teza": 0, "z-autoteza": 1, "bez-tezy": 2}
SEKCJE = {"przepisy": "przepisy", "artykuly": "przepisy", "artykul": "przepisy",
          "przepis": "przepisy", "orzeczenia": "orzecznictwo", "orzecznictwo": "orzecznictwo",
          "orzeczenie": "orzecznictwo", "komentarze": "komentarze", "komentarz": "komentarze",
          "linie": "linie", "linia": "linie"}
_INDEKS_GORNY = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")

if not DSN or not TOKENY:
    sys.exit("api_lex_v2: wymagane LEX_PG_DSN i LEX_API_TOKENY (odmowa startu, fail-closed)")


class BladWejscia(ValueError):
    pass


# ── baza ─────────────────────────────────────────────────────────────────────

_lokalne = threading.local()


def polaczenie() -> psycopg.Connection:
    con = getattr(_lokalne, "con", None)
    if con is None or con.closed:
        con = psycopg.connect(DSN, row_factory=dict_row, autocommit=True,
                              options="-c statement_timeout=20000")
        _lokalne.con = con
    return con


def pytaj(sql: str, param: tuple | dict = ()) -> list[dict]:
    try:
        with polaczenie().cursor() as kur:
            kur.execute(sql, param)
            return kur.fetchall()
    except psycopg.OperationalError:
        _lokalne.con = None
        with polaczenie().cursor() as kur:
            kur.execute(sql, param)
            return kur.fetchall()


def jeden(sql: str, param: tuple | dict = ()) -> dict | None:
    w = pytaj(sql, param)
    return w[0] if w else None


# ── usługa zapytań (8713) ────────────────────────────────────────────────────

def usluga(sciezka: str, dane: dict | None = None, limit_s: float = 60.0) -> dict:
    tresc = json.dumps(dane, ensure_ascii=False).encode("utf-8") if dane is not None else None
    zad = request.Request(USLUGA + sciezka, data=tresc,
                          headers={"Content-Type": "application/json"},
                          method="POST" if tresc is not None else "GET")
    try:
        with request.urlopen(zad, timeout=limit_s) as odp:
            return json.loads(odp.read().decode("utf-8"))
    except error.HTTPError as blad:
        return {"blad": f"usługa zapytań odrzuciła żądanie (kod {blad.code})"}
    except Exception as blad:  # noqa: BLE001 — klient nigdy nie rzuca
        return {"blad": f"usługa zapytań niedostępna ({type(blad).__name__})"}


# ── normalizacja ─────────────────────────────────────────────────────────────

def numer_norm(surowy: str | None) -> str:
    """'art. 385¹', 'art-385-1', '385^1', 'Art. 415 § 1' → klucz numer_kanon ('385^1')."""
    if not surowy:
        return ""
    s = surowy.strip().translate(_INDEKS_GORNY)
    s = re.sub(r"^(art\.?|§|par\.?|ust\.?)\s*", "", s, flags=re.I)
    s = re.sub(r"\s*§.*$", "", s)                       # '415 § 1' → jednostka główna
    s = s.replace("art-", "")
    m = re.match(r"^(\d+[a-z]?)[-^](\d+)$", s, flags=re.I)
    if m:
        return f"{m.group(1)}^{m.group(2)}"
    return s.strip().lower()


def sygnatura_norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip()).upper()


def tekst_norm(t: str) -> str:
    t = unicodedata.normalize("NFKC", t or "").lower()
    t = re.sub(r"[^\w\s]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def liczba(dane: dict, pole: str, domyslna, lo: int = 1, hi: int = MAKS_LIMIT):
    w = dane.get(pole, domyslna)
    if w is None:
        return None
    try:
        w = int(w)
    except (TypeError, ValueError):
        raise BladWejscia(f"pole {pole} musi być liczbą") from None
    return max(lo, min(hi, w))


def tekst(dane: dict, pole: str, wymagane: bool = True, domyslne: str | None = None) -> str | None:
    w = dane.get(pole, domyslne)
    if w is None or (isinstance(w, str) and not w.strip()):
        if wymagane:
            raise BladWejscia(f"wymagane pole: {pole}")
        return domyslne
    if not isinstance(w, str):
        raise BladWejscia(f"pole {pole} musi być tekstem")
    return w.strip()


# ── akty i jednostki ─────────────────────────────────────────────────────────

SQL_AKT = """
SELECT a.id, a.eli, a.skrot, a.nazwa_potoczna, a.tytul, a.publikator, a.rok, a.pozycja,
       a.adres_publikacyjny, a.status, a.w_mocy, a.typ, a.nr, a.data_aktu, a.wejscie_w_zycie
  FROM akty.akt a
"""


def znajdz_akt(nazwa: str) -> dict | None:
    n = (nazwa or "").strip()
    if not n:
        return None
    w = jeden(SQL_AKT + """
     WHERE a.eli = %(n)s OR upper(a.skrot) = upper(%(n)s) OR lower(a.nazwa_potoczna) = lower(%(n)s)
        OR a.id IN (SELECT akt_id FROM akty.akt_oznaczenie WHERE lower(oznaczenie) = lower(%(n)s))
     ORDER BY a.w_mocy DESC NULLS LAST, a.rok DESC LIMIT 1""", {"n": n})
    if w:
        return w
    n2 = re.sub(r"^(ustawa|rozporządzenie)\s+(z dnia\s+[^.]*r\.\s*[-–—]?\s*)?", "", n, flags=re.I).strip(" .-–—")
    w = jeden(SQL_AKT + """
     WHERE lower(a.tytul) LIKE '%%' || lower(%(n)s) || '%%'
     ORDER BY a.w_mocy DESC NULLS LAST, length(a.tytul), a.rok DESC LIMIT 1""", {"n": n2 or n})
    return w


def nazwa_aktu(a: dict) -> str:
    return a.get("nazwa_potoczna") or a.get("tytul") or a.get("skrot") or a.get("eli") or ""


def publikator(a: dict) -> str:
    if a.get("adres_publikacyjny"):
        return a["adres_publikacyjny"]
    if a.get("publikator") and a.get("rok") and a.get("pozycja"):
        return f"{ 'Dz.U.' if a['publikator'] == 'DU' else 'M.P.' } {a['rok']} poz. {a['pozycja']}"
    return a.get("eli") or ""


def znajdz_jednostke(akt_id: int, numer: str) -> dict | None:
    k = numer_norm(numer)
    if not k:
        return None
    return jeden("""
    SELECT j.id, j.numer_kanon, j.oznaczenie, j.tytul, j.uchylony, j.nr, j.poziom, j.pozycja
      FROM akty.jednostka j
     WHERE j.akt_id = %(a)s AND (lower(j.numer_kanon) = %(k)s OR replace(lower(j.numer_kanon), '^', '') = %(k)s)
     ORDER BY (lower(j.numer_kanon) = %(k)s) DESC, j.pozycja LIMIT 1""", {"a": akt_id, "k": k})


def brzmienie(jednostka_id: int, dzien: str | None = None) -> dict | None:
    if dzien:
        w = jeden("""SELECT tekst, obowiazuje::text AS obowiazuje, zrodlo FROM akty.brzmienie
                      WHERE jednostka_id = %s AND obowiazuje @> %s::date
                      ORDER BY lower(obowiazuje) DESC NULLS LAST LIMIT 1""", (jednostka_id, dzien))
        if w:
            return w
    return jeden("""SELECT tekst, obowiazuje::text AS obowiazuje, zrodlo FROM akty.brzmienie
                     WHERE jednostka_id = %s
                     ORDER BY upper_inf(obowiazuje) DESC, lower(obowiazuje) DESC NULLS LAST LIMIT 1""",
                 (jednostka_id,))


def etykieta_nr(nr: int | None) -> str | None:
    return f"[DanacoLex nr {int(nr):010d}]" if nr is not None else None


def rekord_przepisu(a: dict, j: dict, b: dict | None) -> dict:
    numer = j.get("numer_kanon") or ""
    ozn = j.get("oznaczenie") or f"art. {numer}"
    return {
        "akt": nazwa_aktu(a), "akt_skrot": a.get("skrot"), "tytul_aktu": a.get("tytul"),
        "eli": a.get("eli"), "publikator": publikator(a), "status": a.get("status"),
        "jednostka": ozn, "oznaczenie": ozn, "numer": numer, "numer_norm": numer,
        "slug_jednostki": "art-" + numer.replace("^", "-"),
        "cytat": f"{ozn} {dopelniacz(nazwa_aktu(a))}",
        "tekst": (b or {}).get("tekst"), "tresc": (b or {}).get("tekst"),
        "obowiazuje": (b or {}).get("obowiazuje"), "uchylony": bool(j.get("uchylony")),
        "kolejnosc_w_akcie": j.get("pozycja"),
        "identyfikator_stabilny": etykieta_nr(j.get("nr")), "_id_wewnetrzny": j.get("id"),
        "adres": f"/akty/{a.get('eli')}/art-{numer.replace('^', '-')}",
    }


_DOPELNIACZE = {"kodeks cywilny": "Kodeksu cywilnego", "kodeks karny": "Kodeksu karnego",
                "kodeks postępowania cywilnego": "Kodeksu postępowania cywilnego",
                "kodeks postępowania karnego": "Kodeksu postępowania karnego",
                "kodeks pracy": "Kodeksu pracy", "kodeks rodzinny i opiekuńczy": "Kodeksu rodzinnego i opiekuńczego",
                "kodeks spółek handlowych": "Kodeksu spółek handlowych",
                "kodeks postępowania administracyjnego": "Kodeksu postępowania administracyjnego",
                "kodeks wykroczeń": "Kodeksu wykroczeń", "kodeks karny skarbowy": "Kodeksu karnego skarbowego",
                "ordynacja podatkowa": "Ordynacji podatkowej", "prawo budowlane": "Prawa budowlanego",
                "konstytucja rzeczypospolitej polskiej": "Konstytucji Rzeczypospolitej Polskiej"}


def dopelniacz(nazwa: str) -> str:
    return _DOPELNIACZE.get(nazwa.strip().lower(), f"ustawy „{nazwa}”" if not nazwa.lower().startswith("ustaw") else nazwa)


# ── orzeczenia ───────────────────────────────────────────────────────────────

SQL_ORZ = """
SELECT o.nr, o.sygnatura, o.sygnatura_norm, o.data_orzeczenia, o.data_pewna, o.organ, o.galaz,
       o.rodzaj, o.stan_tezy, o.znakow_tresci, o.przepis_glowny_id, o.zrodlo_pozycji,
       s.nazwa AS sad, s.szczebel, w.nazwa AS wydzial
  FROM orzecznictwo.orzeczenie o
  LEFT JOIN wspolne.sad s ON s.id = o.sad_id
  LEFT JOIN wspolne.wydzial w ON w.id = o.wydzial_id
"""


def tezy_orzeczenia(nr: int, ile: int = 3) -> list[str]:
    w = pytaj("""
    (SELECT teza, 0 AS r FROM pismiennictwo.teza
      WHERE orzeczenie_nr = %(nr)s AND postac = 'teza' AND duplikat_do IS NULL AND teza IS NOT NULL)
    UNION ALL
    (SELECT teza, 1 FROM pismiennictwo.autoteza
      WHERE orzeczenie_nr = %(nr)s AND do_publikacji AND teza IS NOT NULL)
    ORDER BY r LIMIT %(ile)s""", {"nr": nr, "ile": ile})
    return [x["teza"] for x in w]


def rekord_orzeczenia(o: dict, z_tezami: bool = True) -> dict:
    tezy = tezy_orzeczenia(o["nr"]) if z_tezami else []
    return {
        "id": o["nr"], "_id": o["nr"], "sygnatura": o.get("sygnatura"),
        "sad": o.get("sad") or nazwa_organu(o.get("organ")), "sad_typ": o.get("organ"),
        "wydzial": o.get("wydzial"), "dziedzina": o.get("galaz"), "rodzaj": o.get("rodzaj"),
        "data_wyroku": o["data_orzeczenia"].isoformat() if o.get("data_orzeczenia") else None,
        "data_pewna": o.get("data_pewna"), "stan_tezy": o.get("stan_tezy"),
        "teza": tezy[0] if tezy else None, "tezy": tezy, "tekst_znakow": o.get("znakow_tresci"),
        "status": "obowiązujące", "identyfikator_stabilny": etykieta_nr(o["nr"]),
        "przypis": przypis(o), "adres": f"/orzeczenia/{o['nr']}",
    }


def nazwa_organu(organ: str | None) -> str | None:
    return {"SN": "Sąd Najwyższy", "NSA": "Naczelny Sąd Administracyjny", "TK": "Trybunał Konstytucyjny",
            "TSUE": "Trybunał Sprawiedliwości Unii Europejskiej", "KIO": "Krajowa Izba Odwoławcza",
            "ETPCz": "Europejski Trybunał Praw Człowieka", "WSA": "Wojewódzki Sąd Administracyjny",
            "SA": "Sąd Apelacyjny", "SO": "Sąd Okręgowy", "SR": "Sąd Rejonowy"}.get(organ or "", organ)


def przypis(o: dict) -> str | None:
    if not o.get("sygnatura"):
        return None
    rodzaj = (o.get("rodzaj") or "orzeczenie")
    sad = o.get("sad") or nazwa_organu(o.get("organ")) or ""
    data = o["data_orzeczenia"].strftime("%d.%m.%Y") if o.get("data_orzeczenia") else "b.d."
    return f"{rodzaj.capitalize()} {sad} z {data}, {o['sygnatura']}, {etykieta_nr(o['nr'])}"


def orzeczenia_po_jednostce(jednostka_id: int, limit: int, od: int = 0, filtry: dict | None = None) -> tuple[list[dict], int]:
    warunki = ["o.przepis_glowny_id = %(j)s", "o.duplikat_do IS NULL"]
    param: dict = {"j": jednostka_id, "limit": limit, "od": od}
    warunki += warunki_filtrow(filtry, param)
    where = " AND ".join(warunki)
    ile = jeden(f"SELECT count(*) AS ile FROM orzecznictwo.orzeczenie o WHERE {where}", param)["ile"]
    w = pytaj(SQL_ORZ + f""" WHERE {where}
     ORDER BY CASE o.stan_tezy WHEN 'z-teza' THEN 0 WHEN 'z-autoteza' THEN 1 ELSE 2 END,
              CASE o.organ WHEN 'TK' THEN 0 WHEN 'SN' THEN 1 WHEN 'NSA' THEN 2 WHEN 'TSUE' THEN 3
                           WHEN 'SA' THEN 5 WHEN 'WSA' THEN 6 WHEN 'SO' THEN 7 WHEN 'SR' THEN 8 ELSE 9 END,
              o.data_orzeczenia DESC NULLS LAST
     LIMIT %(limit)s OFFSET %(od)s""", param)
    return [rekord_orzeczenia(o) for o in w], ile


def warunki_filtrow(filtry: dict | None, param: dict) -> list[str]:
    w: list[str] = []
    if not filtry:
        return w
    def lista(k):
        v = filtry.get(k)
        if v is None or v == "" or v == []:
            return None
        return [str(x) for x in (v if isinstance(v, list) else [v])]
    if (v := lista("sad_typ")):
        param["f_organ"] = [x.upper() for x in v]; w.append("o.organ = ANY(%(f_organ)s)")
    if (v := lista("rodzaj")):
        param["f_rodzaj"] = [x.lower() for x in v]; w.append("lower(o.rodzaj) = ANY(%(f_rodzaj)s)")
    if (v := lista("dziedzina")):
        param["f_galaz"] = [x.lower() for x in v]; w.append("lower(o.galaz) = ANY(%(f_galaz)s)")
    if (v := lista("sad")):
        param["f_sad"] = "%" + v[0].lower() + "%"; w.append("lower(s.nazwa) LIKE %(f_sad)s")
    if (v := lista("rok")):
        param["f_rok"] = [int(x) for x in v if str(x).isdigit()]; w.append("extract(year FROM o.data_orzeczenia)::int = ANY(%(f_rok)s)")
    if (v := lista("data_od")):
        param["f_od"] = v[0] if len(v[0]) > 4 else f"{v[0]}-01-01"; w.append("o.data_orzeczenia >= %(f_od)s::date")
    if (v := lista("data_do")):
        param["f_do"] = v[0] if len(v[0]) > 4 else f"{v[0]}-12-31"; w.append("o.data_orzeczenia <= %(f_do)s::date")
    return w


def orzeczenie_po_sygnaturze(sygnatura: str) -> dict | None:
    n = sygnatura_norm(sygnatura)
    w = jeden(SQL_ORZ + " WHERE o.sygnatura_norm = %s ORDER BY o.duplikat_do IS NULL DESC, o.data_pewna DESC LIMIT 1", (n,))
    if w:
        return w
    return jeden(SQL_ORZ + " WHERE upper(o.sygnatura) = %s ORDER BY o.duplikat_do IS NULL DESC LIMIT 1", (n,))


def orzeczenie_po_nr(nr: int) -> dict | None:
    return jeden(SQL_ORZ + " WHERE o.nr = %s", (nr,))


_bufor_tresci: dict[int, tuple[float, str | None]] = {}
_bufor_zamek = threading.Lock()


def tresc_orzeczenia(nr: int) -> str | None:
    with _bufor_zamek:
        w = _bufor_tresci.get(nr)
        if w and time.time() - w[0] < 600:
            return w[1]
    odp = usluga(f"/orzeczenia/{nr}", limit_s=30)
    t = odp.get("tresc") if isinstance(odp, dict) else None
    with _bufor_zamek:
        if len(_bufor_tresci) > 500:
            _bufor_tresci.clear()
        _bufor_tresci[nr] = (time.time(), t)
    return t


# ── komentarze i linie ───────────────────────────────────────────────────────

def komentarze_po_jednostce(jednostka_id: int, a: dict | None = None, j: dict | None = None) -> list[dict]:
    w = pytaj("""
    SELECT k.id, k.nr, k.kodeks, k.numer_artykulu, k.autor, k.tytul_artykulu, k.stan_prawny,
           k.kompletnosc, k.tresc, k.znakow, k.tezy, p.tytul AS publikacja, p.wydawnictwo, p.rok
      FROM pismiennictwo.komentarz k LEFT JOIN pismiennictwo.publikacja p ON p.id = k.publikacja_id
     WHERE k.jednostka_id = %s AND NOT coalesce(k.duplikat_starej_bazy, false)
     ORDER BY k.stan_prawny DESC NULLS LAST, p.rok DESC NULLS LAST, k.id""", (jednostka_id,))
    out = []
    for k in w:
        out.append({
            "id": k["id"], "_id": k["id"], "kodeks": k["kodeks"], "akt": nazwa_aktu(a) if a else k["kodeks"],
            "numer_artykulu": k["numer_artykulu"], "jednostka": (j or {}).get("oznaczenie") or f"art. {k['numer_artykulu']}",
            "cytat": f"{(j or {}).get('oznaczenie') or 'art. ' + str(k['numer_artykulu'])} {dopelniacz(nazwa_aktu(a))}" if a else None,
            "autor": k["autor"], "tytul_artykulu": k["tytul_artykulu"], "publikacja": k["publikacja"],
            "wydawnictwo": k["wydawnictwo"], "rok": k["rok"], "stan_prawny": k["stan_prawny"],
            "kompletnosc": k["kompletnosc"], "tresc": k["tresc"], "tresc_pelna": k["tresc"],
            "tezy_komentarza": k["tezy"], "identyfikator_stabilny": etykieta_nr(k["nr"]),
        })
    return out


def linie_po_jednostce(jednostka_id: int, limit: int = 5) -> list[dict]:
    w = pytaj("""
    SELECT l.id, l.nr, l.rodzaj, l.tytul, l.autor, l.rok, l.status, l.dziedzina, l.zagadnienie,
           l.orzeczen, l.orzeczenie_wiodace, l.ugruntowana, left(l.tresc, 1200) AS tresc
      FROM pismiennictwo.linia l
     WHERE l.jednostka_id = %s
     ORDER BY (l.rodzaj = 'zrodlowa') DESC, l.ugruntowana DESC NULLS LAST, l.orzeczen DESC NULLS LAST
     LIMIT %s""", (jednostka_id, limit))
    return [{"id": x["id"], "_id": x["id"], "rodzaj": x["rodzaj"], "tytul": x["tytul"], "autor": x["autor"],
             "rok": x["rok"], "status": x["status"], "dziedzina": x["dziedzina"], "zagadnienie": x["zagadnienie"],
             "orzeczen": x["orzeczen"], "orzeczenie_wiodace": etykieta_nr(x["orzeczenie_wiodace"]),
             "ugruntowana": x["ugruntowana"], "tresc": x["tresc"],
             "identyfikator_stabilny": etykieta_nr(x["nr"])} for x in w]


# ── wyszukiwanie opisowe: usługa 8713 → sekcje pakietu ──────────────────────

def pakiet_z_uslugi(fraza: str, limity: dict, typy: set[str] | None, filtry: dict | None = None) -> dict:
    lim_p = limity.get("limit_przepisy") or 5
    lim_o = limity.get("limit_orzeczenia") or 8
    lim_k = limity.get("limit_komentarze") or 3
    lim_l = limity.get("limit_linie") or 2
    odp = usluga("/zapytanie", {"tekst": fraza, "limit": max(lim_p, 3)})
    pak: dict = {"fraza": fraza, "przepisy": [], "orzecznictwo": [], "komentarze": [], "linie": [],
                 "znaleziono": False, "trasa": odp.get("tor") or "usluga-zapytan"}
    if "blad" in odp:
        pak["blad"] = odp["blad"]
        return pak
    rozbior = odp.get("rozbior") or {}
    if rozbior.get("sygnatura") and (typy is None or "orzeczenie" in typy):
        o = orzeczenie_po_sygnaturze(rozbior["sygnatura"])
        if o:
            pak["orzecznictwo"] = [rekord_orzeczenia(o)]
            pak["sygnatura"] = o["sygnatura"]
            pak["znaleziono"] = True
            pak["trasa"] = "klucz-sygnatura"
            return pak
    widziane_o: set[int] = set()
    for wynik in odp.get("wyniki") or []:
        p = wynik.get("przepis") or {}
        jid = wynik.get("id")
        if not jid:
            continue
        j = jeden("SELECT j.*, a.id AS akt_id2 FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id WHERE j.id = %s", (jid,))
        if not j:
            continue
        a = jeden(SQL_AKT + " WHERE a.id = %s", (j["akt_id"],))
        if typy is None or "artykul" in typy:
            if len(pak["przepisy"]) < lim_p:
                r = rekord_przepisu(a, j, brzmienie(j["id"]))
                # RRF zdjęty 21.09.2026 z usługą trzech torów; kolejność ustala
                # usługa, a most zachowuje ją bez własnej rangi.
                r["_ranga"] = 1.0
                r["_warstwy"] = wynik.get("tory") or []
                pak["przepisy"].append(r)
        if typy is None or "orzeczenie" in typy:
            zostalo = lim_o - len(pak["orzecznictwo"])
            if zostalo > 0:
                orz, _ = orzeczenia_po_jednostce(j["id"], zostalo, 0, filtry)
                for r in orz:
                    if r["_id"] not in widziane_o:
                        widziane_o.add(r["_id"]); pak["orzecznictwo"].append(r)
        if (typy is None or "komentarz" in typy) and len(pak["komentarze"]) < lim_k:
            pak["komentarze"] += komentarze_po_jednostce(j["id"], a, j)[: lim_k - len(pak["komentarze"])]
        if (typy is None or "linia" in typy) and len(pak["linie"]) < lim_l:
            pak["linie"] += linie_po_jednostce(j["id"], lim_l - len(pak["linie"]))
    pak["znaleziono"] = any(pak[s] for s in ("przepisy", "orzecznictwo", "komentarze", "linie"))
    return pak


def z_migawka(rekordy: list[dict]) -> list[dict]:
    out = []
    for d in rekordy:
        r = dict(d)
        r.setdefault("_ranga", 1.0)
        r.setdefault("_warstwy", ["klucz"])
        r["_migawka"] = (d.get("teza") or d.get("tekst") or d.get("tresc") or "")[:300]
        out.append(r)
    return out


# ── trasy ────────────────────────────────────────────────────────────────────

_stan_bufor: tuple[float, dict] | None = None


def stan_bazy() -> dict:
    global _stan_bufor
    if _stan_bufor and time.time() - _stan_bufor[0] < 600:
        return _stan_bufor[1]
    w = pytaj("SELECT schemaname || '.' || relname AS t, n_live_tup AS n FROM pg_stat_user_tables")
    m = {x["t"]: x["n"] for x in w}
    stan = {"orzeczenia": m.get("orzecznictwo.orzeczenie", 0), "akty": m.get("akty.akt", 0),
            "artykuly": m.get("akty.jednostka", 0), "brzmienia": m.get("akty.brzmienie", 0),
            "tezy": m.get("pismiennictwo.teza", 0), "autotezy": m.get("pismiennictwo.autoteza", 0),
            "komentarze": m.get("pismiennictwo.komentarz", 0), "linie": m.get("pismiennictwo.linia", 0),
            "powiazania": m.get("orzecznictwo.powolanie", 0), "cytowania": m.get("orzecznictwo.cytowanie", 0),
            "numery_danacolex": m.get("wspolne.indeks", 0)}
    _stan_bufor = (time.time(), stan)
    return stan


def trasa_szukaj(dane: dict) -> dict:
    fraza = tekst(dane, "zapytanie")
    zakres = (tekst(dane, "zakres", wymagane=False, domyslne="wszystko") or "wszystko").lower()
    ile = liczba(dane, "liczba", 10)
    filtry = dane.get("filtry") if isinstance(dane.get("filtry"), dict) else {k: dane[k] for k in ("sad_typ", "rodzaj", "dziedzina", "sad", "rok", "data_od", "data_do") if k in dane}
    if zakres in ("wszystko", ""):
        return pakiet_z_uslugi(fraza, {"limit_orzeczenia": ile}, None, filtry)
    sekcja = SEKCJE.get(zakres)
    if sekcja is None:
        raise BladWejscia(f"nieznany zakres {zakres!r}; dozwolone: wszystko, przepisy, orzecznictwo, komentarze, linie")
    typ = {"przepisy": "artykul", "orzecznictwo": "orzeczenie", "komentarze": "komentarz", "linie": "linia"}[sekcja]
    limity = {{"przepisy": "limit_przepisy", "orzecznictwo": "limit_orzeczenia", "komentarze": "limit_komentarze", "linie": "limit_linie"}[sekcja]: ile}
    pak = pakiet_z_uslugi(fraza, limity, {typ}, filtry)
    scalone = z_migawka(pak.get(sekcja) or [])[:ile]
    odp = {"fraza": fraza, "typ": typ, "tekstowo": [], "pojeciowo": [], "scalone": scalone,
           "znaleziono": bool(scalone), "trasa": pak.get("trasa")}
    if "sygnatura" in pak:
        odp["sygnatura"] = pak["sygnatura"]
    if "blad" in pak:
        odp["blad"] = pak["blad"]
    return odp


def trasa_szukaj_pakiet(dane: dict) -> dict:
    fraza = tekst(dane, "zapytanie")
    limity = {p: liczba(dane, p, None) for p in ("limit_przepisy", "limit_orzeczenia", "limit_komentarze", "limit_linie")}
    limity = {k: v for k, v in limity.items() if v}
    typy = dane.get("typy")
    typy_set = None
    if typy:
        typy_set = {SEKCJE.get(str(t).lower(), "") for t in typy}
        typy_set = {{"przepisy": "artykul", "orzecznictwo": "orzeczenie", "komentarze": "komentarz", "linie": "linia"}.get(s) for s in typy_set} - {None}
    pak = pakiet_z_uslugi(fraza, limity, typy_set, dane.get("filtry") if isinstance(dane.get("filtry"), dict) else None)
    pak["liczba_wszystkich"] = {s: len(pak[s]) for s in ("przepisy", "orzecznictwo", "komentarze", "linie")}
    return pak


def trasa_orzecznictwo(dane: dict) -> dict:
    dane = dict(dane); dane["zakres"] = "orzecznictwo"
    return trasa_szukaj(dane)


def trasa_artykul(dane: dict) -> dict:
    akt = tekst(dane, "akt"); jednostka = tekst(dane, "jednostka", wymagane=False, domyslne="") or ""
    a = znajdz_akt(akt)
    if not a:
        return {"znaleziono": False, "akt": akt, "jednostka": jednostka, "powod": "nie odnaleziono aktu"}
    if not jednostka:
        t = jeden("SELECT tekst, postac, stan_na::text AS stan_na, znakow FROM akty.akt_tekst WHERE akt_id = %s", (a["id"],))
        return {"znaleziono": True, "akt": nazwa_aktu(a), "akt_skrot": a.get("skrot"), "eli": a.get("eli"),
                "tytul": a.get("tytul"), "publikator": publikator(a), "status": a.get("status"),
                "tekst": (t or {}).get("tekst"), "postac": (t or {}).get("postac"), "stan_na": (t or {}).get("stan_na"),
                "identyfikator_stabilny": etykieta_nr(a.get("nr"))}
    j = znajdz_jednostke(a["id"], jednostka)
    if not j:
        return {"znaleziono": False, "akt": nazwa_aktu(a), "jednostka": jednostka, "powod": "nie odnaleziono jednostki w tym akcie"}
    b = brzmienie(j["id"], dane.get("data"))
    r = rekord_przepisu(a, j, b)
    r["brzmien_historycznych"] = jeden("SELECT count(*) AS n FROM akty.brzmienie WHERE jednostka_id = %s", (j["id"],))["n"]
    r["orzeczen"] = jeden("SELECT count(*) AS n FROM orzecznictwo.orzeczenie WHERE przepis_glowny_id = %s AND duplikat_do IS NULL", (j["id"],))["n"]
    r["komentarzy"] = jeden("SELECT count(*) AS n FROM pismiennictwo.komentarz WHERE jednostka_id = %s", (j["id"],))["n"]
    return {"znaleziono": True, **r}


def trasa_komentarz(dane: dict) -> dict:
    akt = tekst(dane, "akt"); jednostka = tekst(dane, "jednostka", wymagane=False, domyslne="") or ""
    a = znajdz_akt(akt)
    if not a:
        return {"komentarze": []}
    if not jednostka:
        w = pytaj("SELECT k.jednostka_id FROM pismiennictwo.komentarz k JOIN akty.jednostka j ON j.id = k.jednostka_id WHERE j.akt_id = %s GROUP BY 1 ORDER BY 1 LIMIT 20", (a["id"],))
        out = []
        for x in w:
            j = jeden("SELECT * FROM akty.jednostka WHERE id = %s", (x["jednostka_id"],))
            out += komentarze_po_jednostce(x["jednostka_id"], a, j)
        return {"komentarze": out}
    j = znajdz_jednostke(a["id"], jednostka)
    if not j:
        return {"komentarze": []}
    return {"komentarze": komentarze_po_jednostce(j["id"], a, j)}


def trasa_orzeczenie(dane: dict) -> dict:
    sygnatura = tekst(dane, "sygnatura", wymagane=False)
    ident = liczba(dane, "id", None, lo=1, hi=9_999_999_999)
    od = liczba(dane, "od", 0, lo=0, hi=50_000_000)
    dlugosc = liczba(dane, "dlugosc", 6000, lo=0, hi=20000)
    if not sygnatura and ident is None:
        raise BladWejscia("wymagane pole: sygnatura albo id")
    o = orzeczenie_po_nr(ident) if ident is not None else orzeczenie_po_sygnaturze(sygnatura)
    if not o:
        return {"znaleziono": False, "sygnatura": sygnatura, "id": ident}
    d = rekord_orzeczenia(o)
    pg = None
    if o.get("przepis_glowny_id"):
        j = jeden("SELECT j.*, a.eli, a.nazwa_potoczna, a.tytul, a.skrot FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id WHERE j.id = %s", (o["przepis_glowny_id"],))
        if j:
            pg = {"akt": j.get("nazwa_potoczna") or j.get("tytul"), "akt_skrot": j.get("skrot"), "eli": j.get("eli"),
                  "jednostka": j.get("oznaczenie"), "numer": j.get("numer_kanon"), "identyfikator_stabilny": etykieta_nr(j.get("nr"))}
    d["przepis_glowny"] = pg
    d["linie"] = [{"id": x["linia_id"], "pozycja": x["pozycja"]} for x in pytaj("SELECT linia_id, pozycja FROM pismiennictwo.linia_orzeczenie WHERE orzeczenie_nr = %s LIMIT 20", (o["nr"],))]
    if dlugosc > 0:
        t = tresc_orzeczenia(o["nr"])
        if t:
            d["od"] = od; d["fragment"] = t[od:od + dlugosc]; d["czy_koniec"] = od + dlugosc >= len(t)
            d["tekst_znakow"] = len(t)
        else:
            d["fragment"] = None; d["czy_koniec"] = True; d["powod_braku_tresci"] = "brak treści w źródle"
    return {"znaleziono": True, **d}


def trasa_wiernosc(dane: dict) -> dict:
    teza = tekst(dane, "teza"); sygnatura = tekst(dane, "sygnatura")
    o = orzeczenie_po_sygnaturze(sygnatura)
    if not o:
        return {"sygnatura": sygnatura, "podobienstwo": 0.0, "status": "NIE_ZNALEZIONO"}
    t = tresc_orzeczenia(o["nr"]) or ""
    tezy = " ".join(tezy_orzeczenia(o["nr"], 10))
    zrodlo = tekst_norm(t + " " + tezy)
    cel = tekst_norm(teza)
    if not zrodlo:
        return {"sygnatura": o["sygnatura"], "podobienstwo": 0.0, "status": "BRAK_TRESCI"}
    if cel and cel in zrodlo:
        return {"sygnatura": o["sygnatura"], "podobienstwo": 1.0, "status": "WIERNY", "warstwa": "doslowna"}
    slowa = [s for s in cel.split() if len(s) > 3]
    if not slowa:
        return {"sygnatura": o["sygnatura"], "podobienstwo": 0.0, "status": "SLABY", "warstwa": "leksykalna"}
    zb = set(zrodlo.split())
    pokrycie = sum(1 for s in slowa if s in zb) / len(slowa)
    status = "PARAFRAZA" if pokrycie >= 0.6 else "SLABY" if pokrycie >= 0.45 else "NACIAGANY"
    return {"sygnatura": o["sygnatura"], "podobienstwo": round(pokrycie, 3), "status": status, "warstwa": "leksykalna"}


def trasa_pakiet(dane: dict) -> dict:
    zagadnienie = tekst(dane, "zagadnienie")
    czlony = zagadnienie.split()
    if len(czlony) >= 3 and czlony[-2].lower().startswith("art"):
        a = znajdz_akt(" ".join(czlony[:-2]))
        j = znajdz_jednostke(a["id"], czlony[-1]) if a else None
        if a and j:
            orz, ile = orzeczenia_po_jednostce(j["id"], 50)
            return {"znaleziono": True, "trasa": "klucz-przepis", "przepis": rekord_przepisu(a, j, brzmienie(j["id"])),
                    "orzecznictwo": orz, "liczba_orzeczen": ile, "komentarze": komentarze_po_jednostce(j["id"], a, j),
                    "linie": linie_po_jednostce(j["id"], 10)}
    return pakiet_z_uslugi(zagadnienie, {}, None)


def trasa_narzedzie_szukaj(dane: dict) -> dict:
    zapytanie = tekst(dane, "zapytanie")
    limit = liczba(dane, "limit", 12)
    od = liczba(dane, "od", 0, lo=0, hi=1000)
    zbiory = dane.get("zbiory") or ["przepisy", "orzecznictwo", "komentarze", "linie"]
    zbiory = [SEKCJE.get(str(z).lower()) for z in zbiory if SEKCJE.get(str(z).lower())]
    filtry = dane.get("filtry") if isinstance(dane.get("filtry"), dict) else None
    typy = {{"przepisy": "artykul", "orzecznictwo": "orzeczenie", "komentarze": "komentarz", "linie": "linia"}[s] for s in zbiory}
    pak = pakiet_z_uslugi(zapytanie, {"limit_przepisy": limit, "limit_orzeczenia": limit + od, "limit_komentarze": limit, "limit_linie": limit}, typy, filtry)
    traf = {s: (pak.get(s) or []) for s in ("przepisy", "orzecznictwo", "komentarze", "linie")}
    traf["orzecznictwo"] = traf["orzecznictwo"][od: od + limit]
    niepelny = False
    for i, r in enumerate(traf["orzecznictwo"]):
        if i < 8:
            r["tresc_pelna"] = tresc_orzeczenia(r["_id"])
        else:
            niepelny = True
    for r in traf["przepisy"]:
        r["tresc_pelna"] = r.get("tekst")
    fasety = {"sad_typ": {}, "rodzaj": {}, "dziedzina": {}, "rok": {}}
    for r in traf["orzecznictwo"]:
        for k, v in (("sad_typ", r.get("sad_typ")), ("rodzaj", r.get("rodzaj")), ("dziedzina", r.get("dziedzina")),
                     ("rok", (r.get("data_wyroku") or "")[:4])):
            v = v or "bez wskazania"
            fasety[k][v] = fasety[k].get(v, 0) + 1
    zwrocone = sum(len(v) for v in traf.values())
    return {"zapytanie": zapytanie, "trafienia": traf, "liczba_zwroconych": zwrocone,
            "liczba_wszystkich": zwrocone, "zakres_liczby": "okno", "fasety": fasety,
            "material_niepelny": niepelny, "trasa": pak.get("trasa")}


def spis_jednostek(a: dict) -> list[dict]:
    return pytaj("SELECT id, numer_kanon, oznaczenie, tytul, uchylony, nr, poziom, pozycja FROM akty.jednostka WHERE akt_id = %s ORDER BY pozycja, id", (a["id"],))


def wpis_jednostki(j: dict, i: int) -> dict:
    numer = j.get("numer_kanon") or ""
    return {"numer": numer, "numer_norm": numer, "oznaczenie": j.get("oznaczenie"), "tytul": j.get("tytul"),
            "slug_jednostki": "art-" + numer.replace("^", "-"), "kolejnosc_w_akcie": i,
            "uchylony": bool(j.get("uchylony")), "identyfikator_stabilny": etykieta_nr(j.get("nr"))}


def trasa_akt_spis(dane: dict) -> dict:
    a = znajdz_akt(tekst(dane, "akt"))
    if not a:
        return {"znaleziono": False, "akt": dane.get("akt"), "powod": "nie odnaleziono aktu"}
    wszystkie = spis_jednostek(a)
    wokol = numer_norm(dane.get("wokol") or "")
    promien = liczba(dane, "promien", 25, lo=0, hi=500)
    if wokol:
        idx = next((i for i, j in enumerate(wszystkie) if (j.get("numer_kanon") or "").lower() in (wokol, wokol.replace("^", ""))), None)
        if idx is None:
            return {"znaleziono": False, "akt": nazwa_aktu(a), "wokol": wokol, "powod": "brak jednostki w akcie"}
        wycinek = [(i, j) for i, j in enumerate(wszystkie)][max(0, idx - promien): idx + promien + 1]
    else:
        od = liczba(dane, "od", 0, lo=0, hi=10_000_000); ile = liczba(dane, "ile", 100, lo=1, hi=2000)
        wycinek = [(i, j) for i, j in enumerate(wszystkie)][od: od + ile]
    return {"znaleziono": True, "akt": nazwa_aktu(a), "akt_skrot": a.get("skrot"), "eli": a.get("eli"),
            "jednostek_w_akcie": len(wszystkie), "jednostki": [wpis_jednostki(j, i) for i, j in wycinek]}


def trasa_akt_nawigacja(dane: dict) -> dict:
    a = znajdz_akt(tekst(dane, "akt"))
    if not a:
        return {"znaleziono": False, "akt": dane.get("akt"), "powod": "nie odnaleziono aktu"}
    k = numer_norm(tekst(dane, "jednostka"))
    wszystkie = spis_jednostek(a)
    idx = [i for i, j in enumerate(wszystkie) if (j.get("numer_kanon") or "").lower() in (k, k.replace("^", ""))]
    if not idx:
        return {"znaleziono": False, "akt": nazwa_aktu(a), "jednostka": k, "powod": "brak jednostki w akcie"}
    i = idx[0]
    return {"znaleziono": True, "akt": nazwa_aktu(a), "jednostka": wpis_jednostki(wszystkie[i], i),
            "poprzednia": wpis_jednostki(wszystkie[i - 1], i - 1) if i > 0 else None,
            "nastepna": wpis_jednostki(wszystkie[i + 1], i + 1) if i + 1 < len(wszystkie) else None,
            "wieloznaczna": len(idx) > 1, "warianty": [wpis_jednostki(wszystkie[x], x) for x in idx] if len(idx) > 1 else []}


def trasa_stan() -> dict:
    return {"stan_bazy": stan_bazy(), "stan_z": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
            "stan_ttl_s": 600, "baza": "PostgreSQL lex (danaco-server)", "nasluch": f"{ADRES}:{PORT}",
            "usluga_zapytan": USLUGA, "wersja_kontraktu": WERSJA_KONTRAKTU}


def trasa_zdrowie() -> dict:
    ok_pg = False
    try:
        ok_pg = jeden("SELECT 1 AS jeden")["jeden"] == 1
    except Exception:  # noqa: BLE001
        pass
    u = usluga("/stan", limit_s=5)
    return {"ok": ok_pg, "postgresql": ok_pg, "usluga_zapytan": "blad" not in u, "wersja_kontraktu": WERSJA_KONTRAKTU}


TRASY_POST = {"/szukaj": trasa_szukaj, "/szukaj_pakiet": trasa_szukaj_pakiet, "/orzecznictwo": trasa_orzecznictwo,
              "/artykul": trasa_artykul, "/komentarz": trasa_komentarz, "/orzeczenie": trasa_orzeczenie,
              "/wiernosc": trasa_wiernosc, "/pakiet": trasa_pakiet, "/narzedzie_szukaj": trasa_narzedzie_szukaj,
              "/akt_spis": trasa_akt_spis, "/akt_nawigacja": trasa_akt_nawigacja,
              "/aktualnosc": lambda d: {"znaleziono": True, "uwaga": "trasa zachowana dla zgodności; wersjonowanie w /artykul z polem data"}}


class Uchwyt(BaseHTTPRequestHandler):
    server_version = "DanacoLexApi/2.0"

    def log_message(self, format, *args):  # noqa: A002
        sys.stdout.write("%s %s\n" % (self.address_string(), format % args)); sys.stdout.flush()

    def _odp(self, kod: int, dane) -> None:
        tresc = json.dumps(dane, ensure_ascii=False, default=str).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(tresc)))
        self.end_headers()
        self.wfile.write(tresc)

    def _uwierzytelniony(self) -> bool:
        podany = self.headers.get("X-Danaco-Lex-Token") or self.headers.get("X-Danaco-Klucz") or ""
        return any(hmac.compare_digest(podany, t) for t in TOKENY)

    def do_GET(self) -> None:  # noqa: N802
        sciezka = self.path.split("?", 1)[0]
        if sciezka == "/zdrowie":
            return self._odp(200, trasa_zdrowie())
        if not self._uwierzytelniony():
            return self._odp(401, {"blad": "brak albo błędny token"})
        if sciezka == "/stan":
            return self._odp(200, trasa_stan())
        if sciezka in ("/manifest", "/openapi"):
            return self._odp(200, {"trasy": sorted(TRASY_POST), "wersja_kontraktu": WERSJA_KONTRAKTU})
        return self._odp(404, {"blad": "nieznana trasa"})

    def do_POST(self) -> None:  # noqa: N802
        sciezka = self.path.split("?", 1)[0]
        if not self._uwierzytelniony():
            return self._odp(401, {"blad": "brak albo błędny token"})
        obsluga = TRASY_POST.get(sciezka)
        if obsluga is None:
            return self._odp(404, {"blad": "nieznana trasa"})
        dl = int(self.headers.get("Content-Length") or 0)
        try:
            dane = json.loads(self.rfile.read(dl).decode("utf-8") or "{}")
            if not isinstance(dane, dict):
                raise BladWejscia("ciało żądania musi być obiektem JSON")
            t0 = time.time()
            odp = obsluga(dane)
            odp.setdefault("_czas_ms", int((time.time() - t0) * 1000))
            return self._odp(200, odp)
        except BladWejscia as blad:
            return self._odp(400, {"blad": str(blad)})
        except json.JSONDecodeError:
            return self._odp(400, {"blad": "niepoprawny JSON"})
        except Exception as blad:  # noqa: BLE001
            sys.stdout.write(f"BLAD {sciezka}: {type(blad).__name__}: {blad}\n"); sys.stdout.flush()
            return self._odp(500, {"blad": f"błąd wewnętrzny ({type(blad).__name__})"})


def main() -> None:
    serwer = ThreadingHTTPServer((ADRES, PORT), Uchwyt)
    serwer.daemon_threads = True
    print(f"[api-lex-v2] http://{ADRES}:{PORT} — PostgreSQL lex + usługa {USLUGA} — kontrakt {WERSJA_KONTRAKTU}", flush=True)
    serwer.serve_forever()


if __name__ == "__main__":
    main()
