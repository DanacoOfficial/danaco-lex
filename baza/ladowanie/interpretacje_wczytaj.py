#!/usr/bin/env python3
"""Wczytanie interpretacji podatkowych (Eureka MF) do `interpretacje_budowa`.

Wejściem jest to, co pobrał `pozyskiwanie/interpretacje-2022/pobierz_eureka.py`:
  * wykaz wydawcy      — zrodla/poza-baza/interpretacje/interpretacje-eureka/wykaz/*.jsonl
  * dokumenty w całości — .../dokumenty/<rok>/<miesiac>/<ID_INFORMACJI>.json.gz

Wykaz jest kompletny (130 749 pozycji), dokumentów mamy część — różnica między
tabelami `pozycja_wykazu` i `interpretacja` jest miarą luki, nie domysłem.

Zapisy wyłącznie addytywne: każdy wiersz niesie `bieg`, cofnięcie biegu to
DELETE ... WHERE bieg = '<bieg>' na tabelach schematu. Partie po `--partia`,
każda w osobnej transakcji — bieg jest wznawialny (ON CONFLICT DO NOTHING).

Użycie:
    python-lex baza/ladowanie/interpretacje_wczytaj.py --bieg 70-interpretacje
    python-lex baza/ladowanie/interpretacje_wczytaj.py --bieg 70-interpretacje --tylko wykaz
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import html
import json
import os
import re
import sys
import time
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wspolne as wsp                                               # noqa: E402

KORZEN = Path(__file__).resolve().parents[2]
ZRODLO = KORZEN / "zrodla_biblioteka" / "poza-baza" / "interpretacje" / "interpretacje-eureka"
DSN = os.environ.get("DANACO_LEX_DSN", "postgresql://lex_budowa@127.0.0.1:5432/lex")
SCHEMAT = "interpretacje_budowa"
SKRYPT = "baza/ladowanie/interpretacje_wczytaj.py"

# Pola wydawcy, które mają własną kolumnę. Reszta idzie w `pola` (jsonb).
RDZEN = {"ID_INFORMACJI", "KATEGORIA_INFORMACJI", "STATUS_INFORMACJI", "DATA_PUBLIKACJI",
         "TEZA", "AUTOR", "DT_WYD", "SYG", "SLOWA_KLUCZOWE", "PRZEPISY", "ZAGADNIENIA",
         "ZALACZNIKI", "TRESC_INTERESARIUSZ"}

R_ZNACZNIK = re.compile(r"<[^>]+>")
R_BLOK = re.compile(r"</(p|div|tr|li|h[1-6]|table)\s*>", re.IGNORECASE)
R_PUSTE = re.compile(r"\n{3,}")


def log(msg: str) -> None:
    print(time.strftime("%H:%M:%S"), msg, flush=True)


def data(v) -> dt.date | None:
    """Wydawca podaje raz '2022-01-03', raz '2026-04-01T06:14:00.105Z'."""
    if not v:
        return None
    s = str(v)[:10]
    try:
        return dt.date.fromisoformat(s)
    except ValueError:
        return None


def lista(v) -> list[str]:
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x) for x in v if x not in (None, "")]
    return [str(v)] if v != "" else []


def na_tekst(kod_html: str) -> str:
    """Tekst z HTML wydawcy. Granice bloków zostają jako nowe linie."""
    if not kod_html:
        return ""
    s = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", kod_html)
    s = R_BLOK.sub("\n", s)
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = R_ZNACZNIK.sub("", s)
    s = html.unescape(s)
    s = s.replace("\xa0", " ").replace("\x00", "")
    s = "\n".join(w.strip() for w in s.split("\n"))
    return R_PUSTE.sub("\n\n", s).strip()


# --- wykaz -----------------------------------------------------------------

def wczytaj_wykaz(pol, bieg: str, partia: int) -> dict:
    pliki = sorted(ZRODLO.glob("wykaz/*.jsonl"))
    liczniki = {"pozycje": 0, "pliki": len(pliki)}
    slownik: dict[tuple[str, str], str] = {}
    porcja: list[tuple] = []
    with pol.cursor() as kur:
        for p in pliki:
            for linia in p.read_text(encoding="utf-8").splitlines():
                if not linia.strip():
                    continue
                r = json.loads(linia)
                porcja.append((
                    str(r["ID_INFORMACJI"]), r.get("SYG") or None, r.get("TEZA") or None,
                    data(r.get("DT_WYD")), data(r.get("DATA_PUBLIKACJI")),
                    lista(r.get("KATEGORIA_INFORMACJI")), lista(r.get("STATUS_INFORMACJI")),
                    lista(r.get("AUTOR")), p.name, bieg))
                for nazwa in lista(r.get("AUTOR")):
                    slownik[("AUTOR", nazwa)] = nazwa
                for nazwa in lista(r.get("KATEGORIA_INFORMACJI")):
                    slownik[("KATEGORIA_INFORMACJI", nazwa)] = nazwa
                for nazwa in lista(r.get("STATUS_INFORMACJI")):
                    slownik[("STATUS_INFORMACJI", nazwa)] = nazwa
                if len(porcja) >= partia:
                    _wyslij_wykaz(kur, porcja)
                    pol.commit()
                    liczniki["pozycje"] += len(porcja)
                    porcja = []
        if porcja:
            _wyslij_wykaz(kur, porcja)
            liczniki["pozycje"] += len(porcja)
        pol.commit()
    log(f"wykaz: {liczniki['pozycje']} pozycji z {liczniki['pliki']} plików")
    return liczniki


def _wyslij_wykaz(kur, porcja) -> None:
    kur.executemany(
        f"INSERT INTO {SCHEMAT}.pozycja_wykazu (id_informacji, sygnatura, teza,"
        " data_wydania, data_publikacji, kategoria, status, autor, plik_wykazu, bieg)"
        " VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING", porcja)


# --- dokumenty -------------------------------------------------------------

def rozbierz(p: Path) -> dict:
    d = json.load(gzip.open(p, "rt", encoding="utf-8"))
    pola = {}
    for f in d.get("dokument", {}).get("fields", []):
        pola[f["key"]] = f.get("value")
    idi = str(pola.get("ID_INFORMACJI") or d.get("id") or "").strip()
    if not idi:
        return {"odrzut": "brak ID_INFORMACJI", "plik": str(p)}
    tresc_html = pola.get("TRESC_INTERESARIUSZ") or ""
    tresc = na_tekst(tresc_html)
    dodatkowe = {k: v for k, v in pola.items() if k not in RDZEN}
    return {
        "id_informacji": idi,
        "wersja_id": d.get("versionId"),
        "sygnatura": (pola.get("SYG") or None),
        "rodzaj": d.get("nazwa"),
        "szablon_id": d.get("szablonId"),
        "kategoria_kod": (pola.get("KATEGORIA_INFORMACJI") or None),
        "status_kod": (pola.get("STATUS_INFORMACJI") or None),
        "autor_kody": lista(pola.get("AUTOR")),
        "data_wydania": data(pola.get("DT_WYD")),
        "data_publikacji": data(pola.get("DATA_PUBLIKACJI")),
        "teza": (pola.get("TEZA") or None),
        "slowa": lista(pola.get("SLOWA_KLUCZOWE")),
        "przepisy": lista(pola.get("PRZEPISY")),
        "zagadnienia": lista(pola.get("ZAGADNIENIA")),
        "zalaczniki": bool(lista(pola.get("ZALACZNIKI"))),
        "tresc_html": tresc_html.replace("\x00", "") or None,
        "tresc": tresc or None,
        "znakow": len(tresc),
        "pola": dodatkowe,
        "plik": str(p.relative_to(KORZEN)),
    }


def wczytaj_dokumenty(pol, bieg: str, partia: int) -> dict:
    pliki = sorted(ZRODLO.glob("dokumenty/*/*/*.json.gz"))
    # Pomijamy dokumenty, ktore juz sa w bazie — **niezaleznie od biegu**.
    # Warunek `ON CONFLICT (id_informacji, bieg)` milczy tylko przy tym samym
    # biegu; przy nowej nazwie biegu ten sam dokument wchodzi drugi raz z nowym
    # numerem, a wpis do rejestru odpada na zajetym adresie `/interpretacje/<id>`.
    # Powstaje wtedy interpretacja bez numeru DanacoLex i zabezpieczenie slusznie
    # przerywa bieg. Sprawdzenie po `id_informacji` czyni bieg wznawialnym pod
    # dowolna nazwa.
    with pol.cursor() as kur0:
        kur0.execute(f"SELECT id_informacji FROM {SCHEMAT}.interpretacja")
        maja = {w[0] for w in kur0.fetchall()}
    pominiete = [x for x in pliki if x.name.split(".")[0] in maja]
    pliki = [x for x in pliki if x.name.split(".")[0] not in maja]
    liczniki = {"pliki": len(pliki), "wczytane": 0, "odrzucone": 0, "bez_tresci": 0,
                "juz_w_bazie": len(pominiete)}
    log(f"dokumenty: {len(pliki)} do przerobienia, {len(pominiete)} juz w bazie")
    with pol.cursor() as kur:
        przed = wsp.stan_indeksu(kur, SCHEMAT)
        w_partii = 0
        for i, p in enumerate(pliki, 1):
            try:
                r = rozbierz(p)
            except Exception as e:                       # plik uszkodzony — do kolejki
                r = {"odrzut": f"{type(e).__name__}: {e}"[:200], "plik": str(p)}
            if r.get("odrzut"):
                kur.execute(
                    f"INSERT INTO {SCHEMAT}.kolejka_reczna (plik_zrodlowy, powod, bieg)"
                    " VALUES (%s,%s,%s)", (r["plik"], r["odrzut"], bieg))
                liczniki["odrzucone"] += 1
            else:
                _wstaw(kur, r, bieg, liczniki)
            if i % partia == 0:
                nowe = liczniki["wczytane"] - w_partii
                przed = wsp.sprawdz_indeks(kur, SCHEMAT, nowe, przed)
                w_partii = liczniki["wczytane"]
                pol.commit()
                log(f"  {i}/{len(pliki)} · wczytane {liczniki['wczytane']}")
        wsp.sprawdz_indeks(kur, SCHEMAT, liczniki["wczytane"] - w_partii, przed)
        pol.commit()
    return liczniki


def _wstaw(kur, r: dict, bieg: str, liczniki: dict) -> None:
    kur.execute(
        f"INSERT INTO {SCHEMAT}.interpretacja (nr, id_informacji, wersja_id, sygnatura,"
        " rodzaj, szablon_id, kategoria_kod, status_kod, autor_kody, data_wydania,"
        " data_publikacji, teza, slowa_kluczowe_kody, przepisy_kody, zagadnienia_kody,"
        " ma_zalaczniki, znakow_tresci, pola, plik_zrodlowy, bieg)"
        " VALUES (nextval('wspolne.danacolex_nr_seq'),%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,"
        "%s,%s,%s,%s,%s,%s,%s,%s)"
        " ON CONFLICT (id_informacji, bieg) DO NOTHING RETURNING id, nr",
        (r["id_informacji"], r["wersja_id"], r["sygnatura"], r["rodzaj"], r["szablon_id"],
         r["kategoria_kod"], r["status_kod"], r["autor_kody"], r["data_wydania"],
         r["data_publikacji"], r["teza"], r["slowa"], r["przepisy"], r["zagadnienia"],
         r["zalaczniki"], r["znakow"], json.dumps(r["pola"], ensure_ascii=False),
         r["plik"], bieg))
    w = kur.fetchone()
    if w is None:
        return
    ident, nr = w
    liczniki["wczytane"] += 1
    kur.execute(
        "INSERT INTO wspolne.indeks (nr, rodzaj, schemat, tabela, klucz, adres_trwaly)"
        " VALUES (%s,'interpretacja',%s,'interpretacja',%s,%s) ON CONFLICT DO NOTHING",
        (nr, SCHEMAT, ident, f"/interpretacje/{r['id_informacji']}"))
    if r["tresc_html"] or r["tresc"]:
        kur.execute(
            f"INSERT INTO {SCHEMAT}.tresc (interpretacja_id, tresc_html, tresc, znakow, bieg)"
            " VALUES (%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
            (ident, r["tresc_html"], r["tresc"], r["znakow"], bieg))
    else:
        liczniki["bez_tresci"] += 1


# --- słownik ---------------------------------------------------------------

def slownik_z_wykazu(pol, bieg: str) -> int:
    """Rozwinięcia kodów odzyskane ze zderzenia dokumentu z wykazem wydawcy.

    Dokument niesie AUTOR, KATEGORIA_INFORMACJI i STATUS_INFORMACJI kodem, a wykaz
    tę samą pozycję opisuje nazwą. Złączenie po ID_INFORMACJI daje parę kod-nazwa
    wydawcy — to odczyt jego słownika, nie nasza klasyfikacja. Bierzemy wyłącznie
    pozycje jednowartościowe, bo przy kilku kodach naraz przypisanie byłoby zgadywane.

    Kodów SLOWA_KLUCZOWE, PRZEPISY i ZAGADNIENIA wykaz nie niesie — czekają na
    słownik z API. Kody stoją w tabeli dokumentu, więc nic nie ginie.
    """
    zapytania = {
        "AUTOR": ("i.autor_kody[1]", "w.autor[1]", "array_length(i.autor_kody,1)=1"
                  " AND array_length(w.autor,1)=1"),
        "KATEGORIA_INFORMACJI": ("i.kategoria_kod", "w.kategoria[1]",
                                 "i.kategoria_kod IS NOT NULL AND array_length(w.kategoria,1)=1"),
        "STATUS_INFORMACJI": ("i.status_kod", "w.status[1]",
                              "i.status_kod IS NOT NULL AND array_length(w.status,1)=1"),
    }
    with pol.cursor() as kur:
        for dziedzina, (kod, nazwa, warunek) in zapytania.items():
            kur.execute(
                f"INSERT INTO {SCHEMAT}.slownik_kodu (dziedzina, kod, nazwa, zrodlo, bieg)"
                f" SELECT %s, {kod}, {nazwa}, 'zderzenie-dokumentu-z-wykazem', %s"
                f" FROM {SCHEMAT}.interpretacja i"
                f" JOIN {SCHEMAT}.pozycja_wykazu w ON w.id_informacji = i.id_informacji"
                f" WHERE {warunek} GROUP BY {kod}, {nazwa}"
                " ON CONFLICT DO NOTHING", (dziedzina, bieg))
        kur.execute(f"SELECT count(*) FROM {SCHEMAT}.slownik_kodu WHERE bieg=%s", (bieg,))
        ile = kur.fetchone()[0]
        pol.commit()
    return ile


# --- bieg ------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bieg", required=True)
    ap.add_argument("--partia", type=int, default=500)
    ap.add_argument("--tylko", choices=["wykaz", "dokumenty", "slownik"], default=None)
    a = ap.parse_args()

    start = dt.datetime.now(dt.timezone.utc)
    metryka: dict = {"zrodlo": str(ZRODLO)}
    with psycopg.connect(DSN) as pol:
        pol.execute("SET lock_timeout='5s'")
        if a.tylko in (None, "wykaz"):
            metryka["wykaz"] = wczytaj_wykaz(pol, a.bieg, max(a.partia, 5000))
        if a.tylko in (None, "dokumenty"):
            metryka["dokumenty"] = wczytaj_dokumenty(pol, a.bieg, a.partia)
        if a.tylko in (None, "slownik"):
            metryka["slownik"] = slownik_z_wykazu(pol, a.bieg)
        wejscie = metryka.get("dokumenty", {}).get("pliki")
        wyjscie = metryka.get("dokumenty", {}).get("wczytane")
        pol.execute(
            "INSERT INTO wspolne.dziennik_biegow"
            " (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)"
            " VALUES (%s,%s,%s,now(),%s,%s,%s,%s,'ok')",
            (a.bieg, SKRYPT, start, wejscie, wyjscie,
             metryka.get("dokumenty", {}).get("odrzucone"),
             json.dumps(metryka, ensure_ascii=False)))
        pol.commit()
    log(f"koniec · {json.dumps(metryka, ensure_ascii=False)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
