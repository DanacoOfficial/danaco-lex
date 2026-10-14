#!/usr/bin/env python3
"""Repozytorium prawa v2 — odczyt JSON dla e-kancelaria.app i generatora PDF,
zgodny z kontraktem serwer_repo.py (danaco-lex-repo, dziś 127.0.0.1:8015), nad nową
bazą PostgreSQL `lex` zamiast lex.db.

Trasy (GET, nagłówek X-Lex-Sekret poza /stan):
  /stan · /slowniki · /akty · /akty/{skrot} · /akty/{skrot}/{numer} · /drzewo ·
  /drzewo-orzecznictwa · /struktura/{skrot} · /orzeczenia · /orzeczenia/{id} ·
  /komentarze · /komentarze/{id} · /linie · /linie/{id} · /klauzule · /klauzule/{id}

Klauzule niedozwolone nie wchodzą do nowej bazy (kontrola S5: 100 % błędnych
przypisań) — trasy zachowane, zwracają puste listy z jawnym powodem.
Treść orzeczeń pochodzi z usługi zapytań (8713), bo w bazie kolumna `tresc`
nie jest jeszcze wypełniona.
"""
from __future__ import annotations

import hmac
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs, unquote, urlparse

import psycopg

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from api_lex_v2 import (
    SQL_AKT,
    SQL_ORZ,
    etykieta_nr,
    jeden,
    numer_norm,
    publikator,
    pytaj,
    rodzina,
    Serwer,
    kolejnosc_naturalna,
    sygnatura_norm,
    tezy_orzeczenia,
    zamknij_polaczenie,
    tresc_orzeczenia,
    usluga,
)

ADRES = os.environ.get("LEX_REPO_ADRES", "127.0.0.1")
PORT = int(os.environ.get("LEX_REPO_PORT", "8015"))
SEKRET = os.environ.get("LEX_REPO_SEKRET", "")
NA_STRONE = 50
LIMIT_FTS = 300
BEZ_DZIEDZINY = "Bez przypisanej dziedziny"
SADY = [("SN", "Sąd Najwyższy"), ("SA", "Sądy apelacyjne"), ("SO", "Sądy okręgowe"), ("SR", "Sądy rejonowe"),
        ("powszechny", "Sądy powszechne (inne)"), ("NSA", "Naczelny Sąd Administracyjny"),
        ("WSA", "Wojewódzkie sądy administracyjne"), ("TK", "Trybunał Konstytucyjny"),
        ("KIO", "Krajowa Izba Odwoławcza"), ("TSUE", "Trybunał Sprawiedliwości UE"),
        ("ETPCz", "Europejski Trybunał Praw Człowieka"), ("inny", "Inne organy")]
STATUS_NAZWY = {"obowiazujacy": "obowiązujący", "uchylony": "uchylony", "tekst_jednolity": "objęty tekstem jednolitym",
                "wygasly": "wygaśnięcie aktu", "jednorazowy": "akt jednorazowy", "bez_statusu": "bez statusu"}
_bufor: dict[str, tuple[float, object]] = {}
SQL_AKT_Z_JEDN = SQL_AKT.replace("  FROM akty.akt a", "     , (SELECT count(*) FROM akty.jednostka j WHERE j.akt_id = a.id) AS jednostek\n  FROM akty.akt a")

if not SEKRET:
    sys.exit("repo_prawa_v2: wymagany LEX_REPO_SEKRET (odmowa startu, fail-closed)")


class Blad(Exception):
    def __init__(self, kod: int, powod: str):
        super().__init__(powod); self.kod = kod; self.powod = powod


def z_bufora(klucz: str, ttl: float, licz):
    w = _bufor.get(klucz)
    if w and time.time() - w[0] < ttl:
        return w[1]
    wynik = licz(); _bufor[klucz] = (time.time(), wynik)
    return wynik


def strona_z(p: dict) -> tuple[int, int]:
    try:
        strona = max(1, int(p.get("strona", ["1"])[0]))
    except ValueError:
        strona = 1
    return strona, (strona - 1) * NA_STRONE


def par(p: dict, nazwa: str, dl: int = 200) -> str:
    return (p.get(nazwa, [""])[0] or "").strip()[:dl]


def grupa_statusu(status: str | None) -> str:
    s = (status or "").lower()
    if not s:
        return "bez_statusu"
    if "uchyl" in s:
        return "uchylony"
    if "jednolit" in s:
        return "tekst_jednolity"
    if "wygas" in s or "wygaś" in s:
        return "wygasly"
    if "jednoraz" in s:
        return "jednorazowy"
    if "obowi" in s:
        return "obowiazujacy"
    return "bez_statusu"


def klucz_aktu(a: dict) -> str:
    return a.get("skrot") or a.get("eli") or ""


def rekord_aktu(a: dict, jednostek: int | None = None) -> dict:
    return {"skrot": klucz_aktu(a), "eli": a.get("eli"), "nazwa": a.get("tytul"), "nazwa_potoczna": a.get("nazwa_potoczna"),
            "publikator": publikator(a), "data_aktu": a.get("data_aktu"), "wejscie_w_zycie": a.get("wejscie_w_zycie"),
            "wersja_od": None, "wersja_do": None, "status": a.get("status"), "status_grupa": grupa_statusu(a.get("status")),
            "dziedzina": None, "danaco_id": a.get("nr"), "danaco_sygnatura": etykieta_nr(a.get("nr")),
            **({"jednostek": jednostek} if jednostek is not None else {})}


def znajdz_akt_po_kluczu(skrot: str) -> dict | None:
    s = unquote(skrot).strip()
    w = jeden(SQL_AKT + " WHERE a.eli = %(s)s OR upper(a.skrot) = upper(%(s)s) OR lower(a.nazwa_potoczna) = lower(%(s)s) ORDER BY a.w_mocy DESC NULLS LAST LIMIT 1", {"s": s})
    if w:
        return w
    return jeden(SQL_AKT + " WHERE a.id IN (SELECT akt_id FROM akty.akt_oznaczenie WHERE lower(oznaczenie) = lower(%(s)s)) ORDER BY a.w_mocy DESC NULLS LAST LIMIT 1", {"s": s})


def jednostki_aktu(akt_id: int) -> list[dict]:
    return kolejnosc_naturalna(pytaj("""SELECT j.id, j.numer_kanon AS numer, j.numer_kanon, j.oznaczenie, j.tytul, j.pozycja, j.uchylony, j.poziom, j.nr,
                           (SELECT length(b.tekst) FROM akty.brzmienie b WHERE b.jednostka_id = j.id ORDER BY upper_inf(b.obowiazuje) DESC, lower(b.obowiazuje) DESC NULLS LAST LIMIT 1) AS dl
                      FROM akty.jednostka j WHERE j.akt_id = %s ORDER BY j.pozycja, j.id""", (akt_id,)))


def rekord_orz(o: dict) -> dict:
    tezy = tezy_orzeczenia(o["nr"], 1)
    return {"id": o["nr"], "danaco_id": o["nr"], "danaco_sygnatura": etykieta_nr(o["nr"]), "sygnatura": o.get("sygnatura"),
            "sad": o.get("sad"), "sad_typ": o.get("organ"), "rodzaj": o.get("rodzaj"),
            "data_wyroku": o["data_orzeczenia"].isoformat() if o.get("data_orzeczenia") else None,
            "teza": tezy[0] if tezy else None, "teza_pochodna": 1 if o.get("stan_tezy") == "z-autoteza" else 0,
            "tekst_znakow": o.get("znakow_tresci"), "stan_tezy": o.get("stan_tezy"), "dziedzina": o.get("galaz")}


# ── trasy ────────────────────────────────────────────────────────────────────

def op_stan(p):
    return {"ok": True, "usluga": "danaco-lex-repo-v2", "baza": "PostgreSQL lex",
            "akty": jeden("SELECT count(*) AS n FROM akty.akt")["n"], "bufor": len(_bufor)}


def op_slowniki(p):
    def licz():
        sady = {w["organ"]: w["n"] for w in pytaj("SELECT organ, count(*) AS n FROM orzecznictwo.orzeczenie WHERE duplikat_do IS NULL GROUP BY organ")}
        return {"sady": [{"kod": k, "nazwa": n, "n": sady.get(k, 0)} for k, n in SADY],
                "statusy_aktow": [{"kod": k, "nazwa": v} for k, v in STATUS_NAZWY.items()],
                "branze_klauzul": [],
                "dziedziny_linii": [{"dziedzina": w["dziedzina"], "n": w["n"]} for w in pytaj("SELECT dziedzina, count(*) AS n FROM pismiennictwo.linia GROUP BY dziedzina ORDER BY n DESC")],
                "kodeksy_komentarzy": [{"kodeks": w["kodeks"], "n": w["n"]} for w in pytaj("SELECT kodeks, count(*) AS n FROM pismiennictwo.komentarz GROUP BY kodeks ORDER BY n DESC")]}
    return z_bufora("slowniki", 6 * 3600, licz)


def op_akty(p):
    q = par(p, "q"); status = par(p, "status", 40); strona, od = strona_z(p)
    war, param = [], {"limit": NA_STRONE, "od": od}
    if q:
        war.append("(lower(a.tytul) LIKE %(q)s OR lower(a.skrot) LIKE %(q)s OR lower(a.nazwa_potoczna) LIKE %(q)s OR lower(a.eli) LIKE %(q)s)"); param["q"] = f"%{q.lower()}%"
    if status in STATUS_NAZWY:
        wzor = {"obowiazujacy": "%obowi%", "uchylony": "%uchyl%", "tekst_jednolity": "%jednolit%", "wygasly": "%wyga%", "jednorazowy": "%jednoraz%"}.get(status)
        if wzor:
            war.append("lower(a.status) LIKE %(st)s"); param["st"] = wzor
        else:
            war.append("(a.status IS NULL OR a.status = '')")
    gdzie = ("WHERE " + " AND ".join(war)) if war else ""
    razem = jeden(f"SELECT count(*) AS n FROM akty.akt a {gdzie}", param)["n"]
    w = pytaj(SQL_AKT_Z_JEDN + f" {gdzie} ORDER BY (a.skrot IS NOT NULL AND length(a.skrot) <= 6) DESC, a.w_mocy DESC NULLS LAST, a.data_aktu DESC NULLS LAST, a.tytul LIMIT %(limit)s OFFSET %(od)s", param)
    return {"razem": razem, "strona": strona, "na_strone": NA_STRONE, "akty": [rekord_aktu(a, a["jednostek"]) for a in w]}


def op_akt(skrot):
    a = znajdz_akt_po_kluczu(skrot)
    if not a:
        raise Blad(404, "brak_aktu")
    j = jednostki_aktu(a["id"])
    kom = jeden("SELECT count(*) AS n FROM pismiennictwo.komentarz k JOIN akty.jednostka x ON x.id = k.jednostka_id WHERE x.akt_id = %s", (a["id"],))["n"]
    orz = jeden("SELECT count(*) AS n FROM orzecznictwo.orzeczenie o JOIN akty.jednostka x ON x.id = o.przepis_glowny_id WHERE x.akt_id = %s AND o.duplikat_do IS NULL", (a["id"],))["n"]
    t = jeden("SELECT postac, stan_na::text AS stan_na, znakow FROM akty.akt_tekst WHERE akt_id = %s", (a["id"],))
    return {"akt": {**rekord_aktu(a), "plik": None, "tekst_postac": (t or {}).get("postac"), "tekst_stan_na": (t or {}).get("stan_na"), "tekst_znakow": (t or {}).get("znakow"), "brak_tekstu_powod": a.get("brak_tekstu_powod") if "brak_tekstu_powod" in a else None},
            "jednostki": [{"numer": x["numer"], "oznaczenie": x["oznaczenie"], "tytul": x["tytul"], "pozycja": x["pozycja"], "uchylony": bool(x["uchylony"]) or (x["dl"] or 0) < 20, "danaco_sygnatura": etykieta_nr(x["nr"])} for x in j],
            "komentarze": kom, "orzeczen": orz}


def op_jednostka(skrot, numer):
    a = znajdz_akt_po_kluczu(skrot)
    if not a:
        raise Blad(404, "brak_aktu")
    k = numer_norm(unquote(numer))
    wszystkie = jednostki_aktu(a["id"])
    warianty = [x for x in wszystkie if (x["numer_kanon"] or "").lower() in (k, k.replace("^", ""))]
    if not warianty:
        raise Blad(404, "brak_jednostki")
    j = next((x for x in warianty if (x["numer_kanon"] or "").lower() == k), warianty[0])
    idx = next(i for i, x in enumerate(wszystkie) if x["id"] == j["id"])
    b = jeden("SELECT tekst, obowiazuje::text AS obowiazuje FROM akty.brzmienie WHERE jednostka_id = %s ORDER BY upper_inf(obowiazuje) DESC, lower(obowiazuje) DESC NULLS LAST LIMIT 1", (j["id"],))
    # Orzeczenia i komentarze bywają przypięte do bliźniaka „3051” jednostki „305^1”.
    ids = rodzina(j["id"])
    razem = jeden("SELECT count(*) AS n FROM orzecznictwo.orzeczenie WHERE przepis_glowny_id = ANY(%s) AND duplikat_do IS NULL", (ids,))["n"]
    lista = pytaj(SQL_ORZ + """ WHERE o.przepis_glowny_id = ANY(%s) AND o.duplikat_do IS NULL
        ORDER BY CASE o.stan_tezy WHEN 'z-teza' THEN 0 WHEN 'z-autoteza' THEN 1 ELSE 2 END,
                 CASE o.organ WHEN 'TK' THEN 0 WHEN 'SN' THEN 1 WHEN 'NSA' THEN 2 WHEN 'TSUE' THEN 3 WHEN 'SA' THEN 5 WHEN 'WSA' THEN 6 WHEN 'SO' THEN 7 WHEN 'SR' THEN 8 ELSE 9 END,
                 o.data_orzeczenia DESC NULLS LAST LIMIT 30""", (ids,))
    kom = pytaj("""SELECT k.id, k.autor, p.tytul AS publikacja, p.rok AS rok_wydania, p.wydawnictwo, k.stan_prawny, k.tytul_artykulu, k.znakow AS liczba_znakow
                    FROM pismiennictwo.komentarz k LEFT JOIN pismiennictwo.publikacja p ON p.id = k.publikacja_id
                   WHERE k.jednostka_id = ANY(%s) AND NOT coalesce(k.duplikat_starej_bazy, false) ORDER BY k.stan_prawny DESC NULLS LAST, k.id""", (ids,))
    def wpis(x, wybrany=None):
        d = {"numer": x["numer"], "numer_kanon": x["numer_kanon"], "numer_druk": x["oznaczenie"], "oznaczenie": x["oznaczenie"],
             "oznaczenie_czyste": x["oznaczenie"], "tytul": x["tytul"], "pozycja": x["pozycja"], "danaco_sygnatura": etykieta_nr(x["nr"])}
        if wybrany is not None:
            d["wybrany"] = wybrany
        return d
    return {"akt": {"skrot": klucz_aktu(a), "nazwa": a.get("tytul"), "nazwa_potoczna": a.get("nazwa_potoczna"), "status": a.get("status"), "status_grupa": grupa_statusu(a.get("status")),
                    "wersja_od": None, "wersja_do": None, "publikator": publikator(a), "eli": a.get("eli")},
            "jednostka": {**wpis(j), "tekst": (b or {}).get("tekst"), "obowiazuje": (b or {}).get("obowiazuje"), "uchylony": bool(j["uchylony"])},
            "warianty": [wpis(x, x["id"] == j["id"]) for x in warianty] if len(warianty) > 1 else [],
            "poprzednia": wpis(wszystkie[idx - 1]) if idx > 0 else None,
            "nastepna": wpis(wszystkie[idx + 1]) if idx + 1 < len(wszystkie) else None,
            "orzeczenia": {"razem": razem, "licznik_zrodlo": "przepis-glowny", "lista_zrodlo": "na-zywo", "lista": [rekord_orz(o) for o in lista]},
            "komentarze": [dict(x) for x in kom]}


def op_drzewo(p):
    publ = par(p, "publikator", 40); rocznik = par(p, "rocznik", 4); status = par(p, "status", 40)
    nazwy = {"DU": "Dziennik Ustaw", "MP": "Monitor Polski"}
    war = "WHERE 1=1" + (" AND lower(a.status) LIKE %(st)s" if status else "")
    param = {"st": f"%{status.lower()}%"} if status else {}
    if not publ:
        w = pytaj(f"SELECT a.publikator, count(*) AS n FROM akty.akt a {war} GROUP BY a.publikator ORDER BY n DESC", param)
        return {"poziom": "publikator", "galezie": [{"nazwa": nazwy.get(x["publikator"], x["publikator"] or "Poza dziennikami urzędowymi"), "aktow": x["n"]} for x in w],
                "aktow_lacznie": sum(x["n"] for x in w)}
    kod = next((k for k, v in nazwy.items() if v == publ), publ)
    param["p"] = kod
    if not rocznik:
        w = pytaj(f"SELECT a.rok, count(*) AS n FROM akty.akt a {war} AND a.publikator = %(p)s GROUP BY a.rok ORDER BY a.rok DESC", param)
        return {"poziom": "rocznik", "publikator": publ, "galezie": [{"nazwa": str(x["rok"]), "aktow": x["n"]} for x in w]}
    strona, od = strona_z(p); param.update({"r": int(rocznik) if rocznik.isdigit() else 0, "limit": NA_STRONE, "od": od})
    razem = jeden(f"SELECT count(*) AS n FROM akty.akt a {war} AND a.publikator = %(p)s AND a.rok = %(r)s", param)["n"]
    w = pytaj(SQL_AKT_Z_JEDN + f" {war} AND a.publikator = %(p)s AND a.rok = %(r)s ORDER BY a.pozycja LIMIT %(limit)s OFFSET %(od)s", param)
    return {"poziom": "akt", "publikator": publ, "rocznik": rocznik, "razem": razem, "strona": strona, "na_strone": NA_STRONE,
            "akty": [rekord_aktu(a, a["jednostek"]) for a in w]}


def op_struktura(skrot):
    a = znajdz_akt_po_kluczu(skrot)
    if not a:
        raise Blad(404, "brak_aktu")
    j = jednostki_aktu(a["id"])
    luzem = [{"numer": x["numer"], "numer_kanon": x["numer_kanon"], "numer_druk": x["oznaczenie"], "oznaczenie": x["oznaczenie"],
              "oznaczenie_czyste": x["oznaczenie"], "tytul": x["tytul"], "pozycja": x["pozycja"], "struktura_id": None,
              "uchylony": bool(x["uchylony"]), "poziom": x["poziom"], "danaco_sygnatura": etykieta_nr(x["nr"])} for x in j]
    return {"akt": {"skrot": klucz_aktu(a), "nazwa": a.get("tytul"), "status": a.get("status"), "publikator": publikator(a)},
            "ma_hierarchie": False, "wezly": [], "bez_podzialu": luzem, "jednostek": len(luzem)}


def op_drzewo_orzecznictwa(p):
    dz = par(p, "dziedzina", 40); st = par(p, "sad_typ", 20)
    if not dz:
        def korzen():
            w = pytaj("SELECT coalesce(nullif(trim(galaz), ''), %s) AS nazwa, count(*) AS ile FROM orzecznictwo.orzeczenie WHERE duplikat_do IS NULL GROUP BY 1 ORDER BY 2 DESC", (BEZ_DZIEDZINY,))
            return {"poziom": "dziedzina", "galezie": [{"nazwa": x["nazwa"], "orzeczen": x["ile"]} for x in w], "orzeczen_lacznie": sum(x["ile"] for x in w)}
        return z_bufora("drzewo_orz:korzen", 3600, korzen)
    war_dz, par_dz = ("(o.galaz IS NULL OR trim(o.galaz) = '')", {}) if dz == BEZ_DZIEDZINY else ("o.galaz = %(dz)s", {"dz": dz})
    if not st:
        w = pytaj(f"SELECT coalesce(nullif(trim(o.organ), ''), 'inny') AS nazwa, count(*) AS ile FROM orzecznictwo.orzeczenie o WHERE {war_dz} AND o.duplikat_do IS NULL GROUP BY 1 ORDER BY 2 DESC", par_dz)
        return {"poziom": "rodzaj_sadu", "dziedzina": dz, "galezie": [{"nazwa": x["nazwa"], "orzeczen": x["ile"]} for x in w]}
    par_dz["st"] = st
    w = pytaj(f"SELECT coalesce(s.nazwa, 'sąd nieustalony') AS nazwa, count(*) AS ile FROM orzecznictwo.orzeczenie o LEFT JOIN wspolne.sad s ON s.id = o.sad_id WHERE {war_dz} AND o.organ = %(st)s AND o.duplikat_do IS NULL GROUP BY 1 ORDER BY 2 DESC LIMIT 500", par_dz)
    return {"poziom": "sad", "dziedzina": dz, "sad_typ": st, "galezie": [{"nazwa": x["nazwa"], "orzeczen": x["ile"]} for x in w]}


def jednostka_trafienia(wynik: dict) -> int | None:
    """Jednostka trafienia usługi; jej `przepis.nr` gubi indeks górny („305¹” → art. 305)."""
    nr = re.sub(r"\D", "", str((wynik.get("przepis") or {}).get("nr") or ""))
    j = jeden("SELECT id, akt_id, numer_kanon FROM akty.jednostka WHERE nr = %s", (int(nr),)) if nr else None
    if not j:
        return None
    k = numer_norm(wynik.get("oznaczenie") or "")
    if k and (j["numer_kanon"] or "").lower() != k:
        j = jeden("SELECT id FROM akty.jednostka WHERE akt_id = %s AND lower(numer_kanon) = %s ORDER BY pozycja LIMIT 1",
                  (j["akt_id"], k)) or j
    return j["id"]


def op_orzeczenia(p):
    q = par(p, "q", 300); sad = par(p, "sad", 20); dz = par(p, "dziedzina", 40); sad_nazwa = par(p, "sad_nazwa", 120)
    od_d, do_d = par(p, "od", 10), par(p, "do", 10); sygn = par(p, "sygnatura", 60); strona, od = strona_z(p)
    if sygn:
        w = pytaj(SQL_ORZ + " WHERE o.sygnatura_norm = %s ORDER BY o.data_orzeczenia DESC NULLS LAST LIMIT 50", (sygnatura_norm(sygn),))
        return {"razem": len(w), "strona": 1, "na_strone": NA_STRONE, "orzeczenia": [rekord_orz(o) for o in w], "tryb": "sygnatura"}
    war, param = ["o.duplikat_do IS NULL"], {"limit": NA_STRONE, "od": min(od, 5000)}
    if sad and sad in dict(SADY):
        war.append("o.organ = %(sad)s"); param["sad"] = sad
    if dz:
        if dz == BEZ_DZIEDZINY:
            war.append("(o.galaz IS NULL OR trim(o.galaz) = '')")
        else:
            war.append("o.galaz = %(dz)s"); param["dz"] = dz
    if sad_nazwa:
        war.append("s.nazwa = %(sn)s"); param["sn"] = sad_nazwa
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", od_d):
        war.append("o.data_orzeczenia >= %(od_d)s::date"); param["od_d"] = od_d
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", do_d):
        war.append("o.data_orzeczenia <= %(do_d)s::date"); param["do_d"] = do_d
    gdzie = "WHERE " + " AND ".join(war)
    if q:
        odp = usluga("/zapytanie", {"tekst": q, "limit": 5})
        nry: list[int] = []
        for wynik in odp.get("wyniki") or []:
            jid = jednostka_trafienia(wynik)
            if jid is None:
                continue
            for o in pytaj("""SELECT o.nr FROM orzecznictwo.orzeczenie o WHERE o.przepis_glowny_id = ANY(%s) AND o.duplikat_do IS NULL
                ORDER BY CASE o.stan_tezy WHEN 'z-teza' THEN 0 WHEN 'z-autoteza' THEN 1 ELSE 2 END, o.data_orzeczenia DESC NULLS LAST
                LIMIT %s""", (rodzina(jid), LIMIT_FTS)):
                if o["nr"] not in nry:
                    nry.append(o["nr"])
            if len(nry) >= LIMIT_FTS:
                break
        w = pytaj(SQL_ORZ + f" {gdzie} AND o.nr = ANY(%(nry)s)", {**param, "nry": nry}) if nry else []
        kol = {o["nr"]: o for o in w}
        lista = [rekord_orz(kol[n]) for n in nry if n in kol]
        return {"razem": len(lista), "przyblizone": len(lista) >= LIMIT_FTS, "strona": strona, "na_strone": NA_STRONE,
                "orzeczenia": lista[od: od + NA_STRONE], "tryb": "tekst", "trasa": odp.get("tor")}
    razem = z_bufora("orz_count:" + json.dumps({k: v for k, v in param.items() if k not in ("limit", "od")}, sort_keys=True), 3600,
                     lambda: jeden(f"SELECT count(*) AS n FROM orzecznictwo.orzeczenie o LEFT JOIN wspolne.sad s ON s.id = o.sad_id {gdzie}", param)["n"])
    w = pytaj(SQL_ORZ + f" {gdzie} ORDER BY CASE o.stan_tezy WHEN 'bez-tezy' THEN 1 ELSE 0 END, o.data_orzeczenia DESC NULLS LAST, o.nr DESC LIMIT %(limit)s OFFSET %(od)s", param)
    return {"razem": razem, "strona": strona, "na_strone": NA_STRONE, "orzeczenia": [rekord_orz(o) for o in w], "tryb": "filtry"}


def op_orzeczenie(ident):
    try:
        i = int(ident)
    except ValueError:
        raise Blad(400, "zly_identyfikator") from None
    o = jeden(SQL_ORZ + " WHERE o.nr = %s", (i,))
    if not o:
        raise Blad(404, "brak_orzeczenia")
    tekst = tresc_orzeczenia(i)
    autotezy = pytaj("SELECT pozycja, norma, teza, model AS zrodlo, status FROM pismiennictwo.autoteza WHERE orzeczenie_nr = %s AND do_publikacji ORDER BY pozycja", (i,))
    tezy = pytaj("SELECT teza, norma, pochodzenie, pewnosc FROM pismiennictwo.teza WHERE orzeczenie_nr = %s AND postac = 'teza' AND duplikat_do IS NULL ORDER BY id", (i,))
    przepisy = pytaj("""SELECT a.skrot AS akt_skrot, a.eli, a.nazwa_potoczna, a.tytul, j.numer_kanon AS numer, j.oznaczenie, j.tytul AS tytul_jednostki,
                               pw.powolan, (j.id = o.przepis_glowny_id) AS glowny
                          FROM orzecznictwo.orzeczenie o
                          JOIN orzecznictwo.powolanie pw ON pw.orzeczenie_nr = o.nr
                          JOIN akty.jednostka j ON j.id = pw.jednostka_id JOIN akty.akt a ON a.id = j.akt_id
                         WHERE o.nr = %s ORDER BY glowny DESC, pw.powolan DESC NULLS LAST LIMIT 60""", (i,))
    cytuje = pytaj("""SELECT c.cytowane_nr AS cel_id, o2.sygnatura AS sygnatura_cel, 1 AS wystapien, o2.organ AS sad_typ, o2.data_orzeczenia AS data_wyroku, c.pewnosc
                        FROM orzecznictwo.cytowanie c LEFT JOIN orzecznictwo.orzeczenie o2 ON o2.nr = c.cytowane_nr WHERE c.cytujace_nr = %s ORDER BY c.pewnosc DESC LIMIT 40""", (i,))
    cyt_n = jeden("SELECT count(*) AS n FROM orzecznictwo.cytowanie WHERE cytowane_nr = %s", (i,))["n"]
    cytowane = pytaj("""SELECT c.cytujace_nr AS zrodlo_id, o2.sygnatura, o2.organ AS sad_typ, o2.data_orzeczenia AS data_wyroku, 1 AS wystapien
                          FROM orzecznictwo.cytowanie c JOIN orzecznictwo.orzeczenie o2 ON o2.nr = c.cytujace_nr WHERE c.cytowane_nr = %s ORDER BY o2.data_orzeczenia DESC NULLS LAST LIMIT 30""", (i,))
    linie = pytaj("SELECT l.id, l.tytul, l.dziedzina, l.rodzaj FROM pismiennictwo.linia_orzeczenie lo JOIN pismiennictwo.linia l ON l.id = lo.linia_id WHERE lo.orzeczenie_nr = %s LIMIT 20", (i,))
    r = rekord_orz(o)
    r.update({"sad_norm": o.get("sad"), "sad_pelny": o.get("sad"), "wydzial": o.get("wydzial"), "lex_nr": None, "tytul": None,
              "tekst_niepelny": False, "data_pewna": o.get("data_pewna"), "przepis_glowny_zrodlo": o.get("przepis_glowny_zrodlo"), "tezy": [dict(t) for t in tezy]})
    return {"orzeczenie": r, "tekst": tekst, "autotezy": [dict(a) for a in autotezy], "przepisy": [dict(x) for x in przepisy],
            "cytuje": [dict(x) for x in cytuje], "cytowane_przez": {"razem": cyt_n, "lista": [dict(x) for x in cytowane]},
            "ranking": cyt_n, "klauzule": [], "linie": [dict(x) for x in linie],
            "powod_braku_tresci": None if tekst else "treść niedostępna w źródle"}


def op_komentarze(p):
    kodeks = par(p, "kodeks", 20); numer = par(p, "numer", 20); q = par(p, "q"); strona, od = strona_z(p)
    war, param = ["NOT coalesce(k.duplikat_starej_bazy, false)"], {"limit": NA_STRONE, "od": od}
    if kodeks:
        war.append("upper(k.kodeks) = upper(%(kodeks)s)"); param["kodeks"] = kodeks
    if numer:
        war.append("k.numer_artykulu = %(numer)s"); param["numer"] = numer
    if q:
        war.append("(k.tresc ILIKE %(q)s OR k.tytul_artykulu ILIKE %(q)s)"); param["q"] = f"%{q}%"; param["limit"] = LIMIT_FTS
    gdzie = "WHERE " + " AND ".join(war)
    kol = "k.id, k.kodeks, k.numer_artykulu, k.tytul_artykulu, k.autor, p.tytul AS publikacja, p.rok AS rok_wydania, p.wydawnictwo, k.znakow AS liczba_znakow, k.nr"
    zr = "pismiennictwo.komentarz k LEFT JOIN pismiennictwo.publikacja p ON p.id = k.publikacja_id"
    razem = jeden(f"SELECT count(*) AS n FROM {zr} {gdzie}", param)["n"]
    w = pytaj(f"SELECT {kol} FROM {zr} {gdzie} ORDER BY k.kodeks, k.pozycja_w_ksiedze NULLS LAST, k.id LIMIT %(limit)s OFFSET %(od)s", param)
    kodeksy = z_bufora("komentarze_kodeksy", 6 * 3600, lambda: [{"kodeks": x["kodeks"], "n": x["n"]} for x in pytaj("SELECT kodeks, count(*) AS n FROM pismiennictwo.komentarz GROUP BY kodeks ORDER BY n DESC")])
    return {"razem": razem, "strona": strona, "na_strone": NA_STRONE, "komentarze": [{**dict(x), "danaco_sygnatura": etykieta_nr(x["nr"])} for x in w], "kodeksy": kodeksy}


def op_komentarz(ident):
    k = jeden("""SELECT k.id, k.kodeks, k.numer_artykulu, k.tytul_artykulu, k.autor, p.tytul AS publikacja, p.rok AS rok_wydania, p.wydawnictwo,
                        k.stan_prawny, k.kompletnosc, k.znakow AS liczba_znakow, k.tresc, k.tezy, k.nr, k.jednostka_id
                   FROM pismiennictwo.komentarz k LEFT JOIN pismiennictwo.publikacja p ON p.id = k.publikacja_id WHERE k.id = %s""", (int(ident),))
    if not k:
        raise Blad(404, "brak_komentarza")
    return {"komentarz": {**dict(k), "danaco_sygnatura": etykieta_nr(k["nr"])}}


def op_linie(p):
    q = par(p, "q"); dz = par(p, "dziedzina", 40); strona, od = strona_z(p)
    war, param = ["l.rodzaj = 'zrodlowa' OR l.rodzaj IS NULL OR l.ugruntowana"], {"limit": NA_STRONE, "od": od}
    war = ["(" + war[0] + ")"]
    if dz:
        war.append("l.dziedzina = %(dz)s"); param["dz"] = dz
    if q:
        war.append("(l.tytul ILIKE %(q)s OR l.zagadnienie ILIKE %(q)s OR l.tresc ILIKE %(q)s)"); param["q"] = f"%{q}%"
    gdzie = "WHERE " + " AND ".join(war)
    kol = "l.id, l.tytul, l.autor, l.publikator, l.rok, l.dziedzina, l.zagadnienie, l.rodzaj, l.ugruntowana, l.orzeczen AS liczba_pogladow, l.cytowan AS liczba_cytowanych, l.nr"
    razem = jeden(f"SELECT count(*) AS n FROM pismiennictwo.linia l {gdzie}", param)["n"]
    w = pytaj(f"SELECT {kol} FROM pismiennictwo.linia l {gdzie} ORDER BY (l.rodzaj = 'zrodlowa') DESC, l.cytowan DESC NULLS LAST, l.orzeczen DESC NULLS LAST LIMIT %(limit)s OFFSET %(od)s", param)
    dziedziny = z_bufora("linie_dziedziny", 6 * 3600, lambda: [{"dziedzina": x["dziedzina"], "n": x["n"]} for x in pytaj("SELECT dziedzina, count(*) AS n FROM pismiennictwo.linia GROUP BY dziedzina ORDER BY n DESC")])
    return {"razem": razem, "strona": strona, "na_strone": NA_STRONE, "linie": [{**dict(x), "danaco_sygnatura": etykieta_nr(x["nr"])} for x in w], "dziedziny": dziedziny}


def op_linia(ident):
    l = jeden("SELECT id, tytul, autor, publikator, rok, status, dziedzina, zagadnienie, rodzaj, ugruntowana, orzeczen AS liczba_pogladow, cytowan AS liczba_cytowanych, tresc, nr, jednostka_id, orzeczenie_wiodace FROM pismiennictwo.linia WHERE id = %s", (int(ident),))
    if not l:
        raise Blad(404, "brak_linii")
    orz = pytaj("""SELECT o.nr, o.sygnatura, o.data_orzeczenia, o.organ, o.rodzaj, o.stan_tezy, o.znakow_tresci, o.galaz,
                          s.nazwa AS sad, lo.pozycja, lo.sygnatura AS sygnatura_linii
                     FROM pismiennictwo.linia_orzeczenie lo
                     LEFT JOIN orzecznictwo.orzeczenie o ON o.nr = lo.orzeczenie_nr
                     LEFT JOIN wspolne.sad s ON s.id = o.sad_id
                    WHERE lo.linia_id = %s ORDER BY o.data_orzeczenia DESC NULLS LAST LIMIT 100""", (int(ident),))
    return {"linia": {**dict(l), "danaco_sygnatura": etykieta_nr(l["nr"]), "orzeczenie_wiodace": etykieta_nr(l["orzeczenie_wiodace"])},
            "orzeczenia": [{**rekord_orz(o), "pozycja": o.get("pozycja")} if o.get("nr") else {"sygnatura": o.get("sygnatura_linii"), "pozycja": o.get("pozycja")} for o in orz]}


def op_klauzule(p):
    strona, _ = strona_z(p)
    return {"razem": 0, "strona": strona, "na_strone": NA_STRONE, "klauzule": [], "branze": [],
            "powod": "klauzule niedozwolone nie weszły do nowej bazy — przypisania do orzeczeń w starej bazie były błędne w 100 % (kontrola S5)"}


def op_klauzula(ident):
    raise Blad(404, "brak_klauzuli")


TRASY = [
    (re.compile(r"^/stan$"), lambda m, p: op_stan(p)),
    (re.compile(r"^/slowniki$"), lambda m, p: op_slowniki(p)),
    (re.compile(r"^/akty$"), lambda m, p: op_akty(p)),
    (re.compile(r"^/akty/([^/]+)$"), lambda m, p: op_akt(m.group(1))),
    (re.compile(r"^/akty/([^/]+)/([^/]+)$"), lambda m, p: op_jednostka(m.group(1), m.group(2))),
    (re.compile(r"^/drzewo$"), lambda m, p: op_drzewo(p)),
    (re.compile(r"^/drzewo-orzecznictwa$"), lambda m, p: op_drzewo_orzecznictwa(p)),
    (re.compile(r"^/struktura/(.+)$"), lambda m, p: op_struktura(m.group(1))),
    (re.compile(r"^/orzeczenia$"), lambda m, p: op_orzeczenia(p)),
    (re.compile(r"^/orzeczenia/(\d+)$"), lambda m, p: op_orzeczenie(m.group(1))),
    (re.compile(r"^/komentarze$"), lambda m, p: op_komentarze(p)),
    (re.compile(r"^/komentarze/(\d+)$"), lambda m, p: op_komentarz(m.group(1))),
    (re.compile(r"^/linie$"), lambda m, p: op_linie(p)),
    (re.compile(r"^/linie/(\d+)$"), lambda m, p: op_linia(m.group(1))),
    (re.compile(r"^/klauzule$"), lambda m, p: op_klauzule(p)),
    (re.compile(r"^/klauzule/(\d+)$"), lambda m, p: op_klauzula(m.group(1))),
]


class Uchwyt(BaseHTTPRequestHandler):
    def finish(self):
        try:
            super().finish()
        finally:
            zamknij_polaczenie()

    server_version = "danaco-lex-repo/2.0"

    def log_message(self, fmt, *args):
        sys.stdout.write("%s %s\n" % (self.address_string(), fmt % args)); sys.stdout.flush()

    def _odpowiedz(self, status, dane):
        tresc = json.dumps(dane, ensure_ascii=False, default=str).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(tresc)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(tresc)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path != "/stan" and not hmac.compare_digest(self.headers.get("X-Lex-Sekret", ""), SEKRET):
            return self._odpowiedz(403, {"ok": False, "kod": "brak_uprawnienia"})
        # Znak NUL w adresie albo parametrze: PostgreSQL odrzuca go w tekście
        # (DataError → 500). To błąd pytającego — 400 (07.10.2026, runda 3).
        if "\x00" in unquote(u.path) or "\x00" in unquote(u.query):
            return self._odpowiedz(400, {"ok": False, "kod": "niedozwolony_znak"})
        p = parse_qs(u.query)
        for wzor, op in TRASY:
            m = wzor.match(u.path)
            if m:
                try:
                    return self._odpowiedz(200, op(m, p))
                except Blad as b:
                    return self._odpowiedz(b.kod, {"ok": False, "kod": b.powod})
                except psycopg.errors.DataError:
                    # Np. data 2020-13-45 albo 2020-02-30 w filtrze — błędne dane wejściowe.
                    return self._odpowiedz(400, {"ok": False, "kod": "bledne_dane"})
                except Exception as blad:
                    sys.stdout.write(f"BLAD {u.path}: {type(blad).__name__}: {blad}\n"); sys.stdout.flush()
                    return self._odpowiedz(500, {"ok": False, "kod": "blad_wewnetrzny"})
        return self._odpowiedz(404, {"ok": False, "kod": "nieznana_sciezka"})


def main():
    serwer = Serwer((ADRES, PORT), Uchwyt)
    print(f"[danaco-lex-repo-v2] http://{ADRES}:{PORT} — PostgreSQL lex", flush=True)
    serwer.serve_forever()


if __name__ == "__main__":
    main()
