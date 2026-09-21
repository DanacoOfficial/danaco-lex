#!/usr/bin/env python3
"""Naprawa rodziny błędów: skróty rozwiązywane na akty-imienniki ze złych lat.

Etapy (każdy osobnym przełącznikiem, domyślnie wszystkie po kolei):

  --pomiar    policzy skalę i wyda decyzje reguły v3 (nic nie zapisuje poza metryką)
  --zapisz    zapisze warstwę poprawki `baza/dane-posrednie/skroty-v3/poprawka-skrotow.jsonl`
  --etykiety  naniesie poprawkę na etykiety v2 (nowe pliki obok, nic nie nadpisuje)
  --qdrant    naniesie `eli` na ładunki punktów `lex_przepisy` (wektorów nie rusza)
  --sprawdz   zapytania kontrolne: `art. 4a prawo bankowe`, `ORDYNACJA-PODATKOWA`

Reguła wyboru aktu: `baza/segmentacja/rozwiazywanie_skrotow_v3.py`.
Źródła w `zrodla/` są **tylko czytane** — poprawka leży w warstwie nad nimi.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KORZEN / "baza" / "segmentacja"))
sys.path.insert(0, str(KORZEN / "baza" / "indeksy"))

import rozwiazywanie_skrotow_v3 as r3

try:
    import polaczenie as pg
except ImportError:  # pragma: no cover — baza bywa nieosiągalna
    pg = None

ZRODLA = KORZEN / "zrodla_biblioteka"
W = ZRODLA / "wyciag" / "wektory"
ARTYKULY = str(ZRODLA / "wyciag" / "artykuly" / "artykuly.000[1-5].jsonl.zst")
ROBOCZE = KORZEN / "baza" / "dane-posrednie" / "skroty-v3"
DZIENNIKI = KORZEN / "dzienniki"
METRYKA = KORZEN / "baza" / "dane-posrednie" / "METRYKA-skroty-v3.json"
POPRAWKA = r3.POPRAWKA
DECYZJE = ROBOCZE / "decyzje-skrotow.jsonl"
JEDNOSTKI = ROBOCZE / "jednostki-per-skrot.json"
INWENTARZ = ROBOCZE / "inwentarz-kandydatow.json"

ETYKIETY_V2 = W / "etykiety-przepisy-v2.jsonl"
ETYKIETY_UZUP = W / "etykiety-przepisy-v2-uzupelnienie.jsonl"
ETYKIETY_POPRAWKA = W / "etykiety-przepisy-v2-imienniki.jsonl"
ETYKIETY_DO_PRZELICZENIA = W / "etykiety-przepisy-v2-imienniki-do-wektora.jsonl"

QDRANT = "http://127.0.0.1:6333"
KOLEKCJA = "lex_przepisy"
NORM = r3.NORM


def pisz(tekst: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {tekst}", flush=True)


def qpost(sciezka: str, dane: dict, metoda: str = "POST") -> dict:
    req = urllib.request.Request(QDRANT + sciezka, data=json.dumps(dane).encode(),
                                 headers={"Content-Type": "application/json"}, method=metoda)
    with urllib.request.urlopen(req, timeout=180) as odp:
        return json.loads(odp.read())


# ───────────────────────── jednostki stojące pod skrótem ────────────────────


def zbierz_jednostki(odswiez: bool = False) -> dict[str, dict]:
    """skrót → numery artykułów i paragrafów jednostek, liczba wierszy."""
    if JEDNOSTKI.exists() and not odswiez:
        return json.loads(JEDNOSTKI.read_text(encoding="utf-8"))
    per: dict[str, dict] = {}
    for plik in sorted(glob.glob(ARTYKULY)):
        pisz(f"czytam {Path(plik).name}")
        for rek in r3.wiersze_jsonl(Path(plik)):
            skrot = rek.get("akt_skrot") or ""
            if not skrot:
                continue
            d = per.get(skrot)
            if d is None:
                d = per[skrot] = {"wierszy": 0, "z_tytulem": 0, "art": [], "par": []}
            d["wierszy"] += 1
            if (rek.get("tytul") or "").strip():
                d["z_tytulem"] += 1
            roz = r3.rozbierz_oznaczenie(rek.get("oznaczenie"), rek.get("numer"))
            if roz:
                rodzaj, numer = roz
                if rodzaj == "art":
                    d["art"].append(numer)
                elif rodzaj == "par":
                    d["par"].append(numer)
    for d in per.values():
        d["art"] = sorted(set(d["art"]))
        d["par"] = sorted(set(d["par"]))
    ROBOCZE.mkdir(parents=True, exist_ok=True)
    JEDNOSTKI.write_text(json.dumps(per, ensure_ascii=False), encoding="utf-8")
    return per


# ─────────────────── inwentarz jednostek z własnego tekstu aktu ─────────────


SQL_INWENTARZ = """
with kand(eli) as (values {wartosci})
select a.eli,
       coalesce((select string_agg(distinct lower(m[1]), ' ')
                   from regexp_matches(t.tekst, '(?:^|\\n)[ \\t]*Art\\.[ \\t]*([0-9]+[a-zA-Z]*)', 'g') m), '') as art,
       coalesce((select string_agg(distinct lower(m[1]), ' ')
                   from regexp_matches(t.tekst, '(?:^|\\n)[ \\t]*§[ \\t]*([0-9]+[a-zA-Z]*)', 'g') m), '') as par
  from kand k
  join akty.akt a on a.eli = k.eli
  join akty.akt_tekst t on t.akt_id = a.id;
"""


def zbierz_inwentarz(elis: list[str], odswiez: bool = False) -> dict[str, tuple[set[str], set[str]]]:
    if INWENTARZ.exists() and not odswiez:
        surowe = json.loads(INWENTARZ.read_text(encoding="utf-8"))
        if set(surowe.get("_pytane", [])) >= set(elis):
            return {e: (set(v[0]), set(v[1])) for e, v in surowe["dane"].items()}
    if pg is None:
        raise SystemExit("Brak dostępu do bazy — inwentarza nie da się zbudować.")
    wynik: dict[str, tuple[set[str], set[str]]] = {}
    for i in range(0, len(elis), 400):
        porcja = elis[i:i + 400]
        wartosci = ",".join("('" + e.replace("'", "''") + "')" for e in porcja)
        for rek in pg.wiersze(SQL_INWENTARZ.format(wartosci=wartosci), timeout=900):
            wynik[rek["eli"]] = (set((rek["art"] or "").split()), set((rek["par"] or "").split()))
        pisz(f"inwentarz: {min(i + 400, len(elis))}/{len(elis)} kandydatów")
    ROBOCZE.mkdir(parents=True, exist_ok=True)
    INWENTARZ.write_text(json.dumps(
        {"_pytane": elis, "dane": {e: [sorted(a), sorted(p)] for e, (a, p) in wynik.items()}},
        ensure_ascii=False), encoding="utf-8")
    return wynik


# ───────────────────────────────── pomiar ───────────────────────────────────


def pomiar(odswiez: bool = False) -> dict:
    pisz("wczytuję rejestr aktów i tablice skrótów")
    r = r3.RozwiazywaczV3.wczytaj(z_poprawka=False)
    jed = zbierz_jednostki(odswiez)
    pisz(f"skrótów w materiale jednostek: {len(jed)}")

    nazwane = {s: d for s, d in jed.items() if not r.czy_adres(s)}
    pisz(f"skrótów nazwanych (nie adresów publikacyjnych): {len(nazwane)}")

    potrzebni: set[str] = set()
    baza_skrotu: dict[str, str] = {}
    for s in nazwane:
        eli, _ = r.rozwiaz_bazowo(s)
        if not eli:
            continue
        baza_skrotu[s] = eli
        potrzebni.update(r.kandydaci(s, eli))
    pisz(f"kandydatów do zbadania: {len(potrzebni)}")
    inw = zbierz_inwentarz(sorted(potrzebni), odswiez)
    pisz(f"kandydatów z własnym tekstem: {len(inw)}")

    decyzje = []
    for s, eli in baza_skrotu.items():
        d = jed[s]
        dec = r.ocen(s, set(d["art"]), set(d["par"]), inw)
        dec.przeslanki["jednostek"] = d["wierszy"]
        dec.przeslanki["jednostek_z_tytulem"] = d["z_tytulem"]
        decyzje.append(dec)
    zmiany = [d for d in decyzje if d.zmiana]
    zmiany.sort(key=lambda d: -d.przeslanki["jednostek"])

    ROBOCZE.mkdir(parents=True, exist_ok=True)
    with DECYZJE.open("w", encoding="utf-8") as f:
        for d in sorted(decyzje, key=lambda x: -x.przeslanki.get("jednostek", 0)):
            f.write(json.dumps({
                "skrot": d.skrot, "eli_bazowy": d.eli_bazowy, "eli": d.eli,
                "droga": d.droga, "zmiana": d.zmiana, "powod": d.powod,
                "przeslanki": d.przeslanki}, ensure_ascii=False) + "\n")

    # ── skala: ile jednostek, ile etykiet, ile punktów ──
    zmiana_po_skrocie = {d.skrot: d.eli for d in zmiany}
    jednostek = sum(d.przeslanki["jednostek"] for d in zmiany)
    z_tytulem = sum(d.przeslanki["jednostek_z_tytulem"] for d in zmiany)

    wynik = {
        "skrotow_w_materiale": len(jed),
        "skrotow_nazwanych": len(nazwane),
        "skrotow_rozwiazanych": len(baza_skrotu),
        "kandydatow_zbadanych": len(potrzebni),
        "kandydatow_z_tekstem": len(inw),
        "skrotow_poprawionych": len(zmiany),
        "jednostek_pod_poprawionymi": jednostek,
        "jednostek_z_tytulem": z_tytulem,
        "powody": dict(collections.Counter(d.powod for d in zmiany)),
        "bez_zmian_powody": dict(collections.Counter(d.powod for d in decyzje if not d.zmiana)),
        "wykaz": [{
            "skrot": d.skrot, "z": d.eli_bazowy, "na": d.eli,
            "rok_z": r.akt[d.eli_bazowy].get("rok"), "rok_na": r.akt[d.eli].get("rok"),
            "w_mocy_z": bool(r.akt[d.eli_bazowy].get("w_mocy")),
            "w_mocy_na": bool(r.akt[d.eli].get("w_mocy")),
            "jednostek": d.przeslanki["jednostek"],
            "z_tytulem": d.przeslanki["jednostek_z_tytulem"],
            "pokrycie_z": next((k["pokrycie"] for k in d.przeslanki["kandydaci"]
                                if k["eli"] == d.eli_bazowy), None),
            "pokrycie_na": next((k["pokrycie"] for k in d.przeslanki["kandydaci"]
                                 if k["eli"] == d.eli), None),
            "powod": d.powod,
            "tytul_z": (r.akt[d.eli_bazowy].get("tytul") or "")[:110],
            "tytul_na": (r.akt[d.eli].get("tytul") or "")[:110],
        } for d in zmiany],
    }
    return {"rozwiazywacz": r, "decyzje": decyzje, "zmiany": zmiana_po_skrocie, "metryka": wynik}


# ───────────────────────────── warstwa poprawki ─────────────────────────────


def zapisz_poprawke(stan: dict) -> None:
    r = stan["rozwiazywacz"]
    POPRAWKA.parent.mkdir(parents=True, exist_ok=True)
    with POPRAWKA.open("w", encoding="utf-8") as f:
        for d in stan["decyzje"]:
            if not d.zmiana:
                continue
            f.write(json.dumps({
                "skrot": d.skrot, "eli": d.eli, "eli_z_akty_zrodlo": d.eli_bazowy,
                "powod": d.powod,
                "pokrycie": next((k["pokrycie"] for k in d.przeslanki["kandydaci"]
                                  if k["eli"] == d.eli), None),
                "tytul": (r.akt[d.eli].get("tytul") or "")[:160],
            }, ensure_ascii=False) + "\n")
    pisz(f"zapisano warstwę poprawki: {POPRAWKA} ({len(stan['zmiany'])} skrótów)")


# ─────────────────────────── skala po stronie bazy ──────────────────────────


SQL_SKALA_BAZY = """
with zle(eli) as (values {wartosci})
select z.eli,
       (select count(*) from akty.akt a join akty.jednostka j on j.akt_id = a.id
         where a.eli = z.eli) as jednostek,
       coalesce((select a.skrot from akty.akt a where a.eli = z.eli), '') as skrot_w_bazie
  from zle z;
"""


def skala_bazy(stan: dict) -> dict:
    """Ile jednostek `akty.jednostka` wisi dziś pod aktem-imiennikiem."""
    if pg is None:
        return {"dostepna": False}
    r = stan["rozwiazywacz"]
    zle = sorted({d.eli_bazowy for d in stan["decyzje"] if d.zmiana})
    wynik, razem = [], 0
    for i in range(0, len(zle), 400):
        porcja = zle[i:i + 400]
        wartosci = ",".join("('" + e.replace("'", "''") + "')" for e in porcja)
        for rek in pg.wiersze(SQL_SKALA_BAZY.format(wartosci=wartosci), timeout=600):
            ile = int(rek["jednostek"])
            razem += ile
            if ile:
                wynik.append({"eli": rek["eli"], "jednostek": ile,
                              "skrot_w_bazie": rek["skrot_w_bazie"],
                              "tytul": (r.akt[rek["eli"]].get("tytul") or "")[:100]})
    wynik.sort(key=lambda x: -x["jednostek"])
    pisz(f"baza `lex`: {razem} jednostek wisi pod aktem-imiennikiem ({len(wynik)} aktów)")
    return {"dostepna": True, "jednostek_pod_imiennikiem": razem,
            "aktow": len(wynik), "wykaz": wynik}


# ──────────────────────────────── etykiety ──────────────────────────────────


def czlon1(oznaczenie: str | None, numer: str | None, skrot: str) -> str:
    o = (oznaczenie or "").strip()
    if skrot and o.endswith(" " + skrot):
        o = o[: -len(skrot) - 1].strip()
    return o or f"art. {numer}"


def napraw_etykiety(stan: dict, na_sucho: bool = False) -> dict:
    """Nanosi nowy `eli` na etykiety v2 i sprawdza, czy zmienia się TEKST etykiety.

    Tekst etykiety decyduje o tym, czy trzeba przeliczyć wektor. Człon 2 to
    `nazwa_aktu()` — imiennicy dają tę samą nazwę (formuła „Ustawa z dnia … r."
    jest zdejmowana), więc zwykle zmienia się sam `eli`, a wektor zostaje.
    """
    r = stan["rozwiazywacz"]
    zmiany = stan["zmiany"]
    poprawione, tekst_inny = [], []
    laczna = 0
    for plik in (ETYKIETY_V2, ETYKIETY_UZUP):
        if not plik.exists():
            continue
        nowa_tresc: list[str] = []
        ruszone = 0
        for rek in r3.wiersze_jsonl(plik):
            laczna += 1
            nowy = zmiany.get(rek.get("akt"))
            if not nowy or nowy == rek.get("eli"):
                nowa_tresc.append(json.dumps(rek, ensure_ascii=False) + "\n")
                continue
            ruszone += 1
            akt = r.akt[nowy]
            nazwa = r3.nazwa_aktu((akt.get("tytul") or "").strip(), akt.get("typ") or "")
            stara = rek.get("etykieta") or ""
            # człon 2 etykiety to nazwa aktu; człon 1 i 3 nie zależą od wyboru aktu
            czesci = stara.split(" · ")
            nowa = " · ".join([czesci[0], nazwa] + czesci[2:]) if len(czesci) >= 3 else stara
            rek_nowy = dict(rek)
            rek_nowy["eli"] = nowy
            rek_nowy["nazwa_aktu"] = nazwa
            rek_nowy["etykieta"] = nowa
            nowa_tresc.append(json.dumps(rek_nowy, ensure_ascii=False) + "\n")
            wpis = dict(rek_nowy)
            wpis["eli_przed"] = rek.get("eli")
            wpis["etykieta_bez_zmian"] = (nowa == stara)
            wpis["plik"] = plik.name
            poprawione.append(wpis)
            if nowa != stara:
                tekst_inny.append(wpis)
        if ruszone and not na_sucho:
            kopia = plik.with_suffix(plik.suffix + ".przed-imiennikami")
            if not kopia.exists():
                kopia.write_bytes(plik.read_bytes())
            plik.write_text("".join(nowa_tresc), encoding="utf-8")
            pisz(f"  {plik.name}: naniesione {ruszone} (kopia sprzed zmiany: {kopia.name})")
    ETYKIETY_POPRAWKA.write_text(
        "".join(json.dumps(w, ensure_ascii=False) + "\n" for w in poprawione), encoding="utf-8")
    ETYKIETY_DO_PRZELICZENIA.write_text(
        "".join(json.dumps(w, ensure_ascii=False) + "\n" for w in tekst_inny), encoding="utf-8")
    pisz(f"etykiety v2: {laczna} wpisów, do poprawienia {len(poprawione)}, "
         f"z inną treścią etykiety {len(tekst_inny)} "
         f"→ wektorów do przeliczenia: {len(tekst_inny)}")
    return {"etykiet_ogolem": laczna, "etykiet_poprawionych": len(poprawione),
            "etykiet_z_inna_trescia": len(tekst_inny),
            "wektorow_do_przeliczenia": len(tekst_inny),
            "naniesione_na_pliki": not na_sucho}


# ───────────────────────────────── Qdrant ───────────────────────────────────


def punkty_do_poprawy(stan: dict) -> tuple[dict[str, list[int]], list[dict]]:
    """Punkty `lex_przepisy`, których ładunek `eli` odbiega od rozstrzygnięcia v3."""
    zmiany = stan["zmiany"]
    do_zmiany: dict[str, list[int]] = collections.defaultdict(list)
    przed: list[dict] = []
    for skrot, nowy in zmiany.items():
        offset = None
        while True:
            ciało = {"filter": {"must": [{"key": "akt", "match": {"value": skrot}}]},
                     "limit": 1000, "with_payload": True, "with_vector": False}
            if offset is not None:
                ciało["offset"] = offset
            w = qpost(f"/collections/{KOLEKCJA}/points/scroll", ciało)["result"]
            for p in w["points"]:
                if p["payload"].get("eli") != nowy:
                    do_zmiany[nowy].append(p["id"])
                    przed.append({"id": p["id"], "akt": skrot,
                                  "eli_przed": p["payload"].get("eli"), "eli_po": nowy})
            offset = w.get("next_page_offset")
            if offset is None:
                break
    return dict(do_zmiany), przed


def napraw_qdrant(stan: dict, na_sucho: bool = False) -> dict:
    do_zmiany, przed = punkty_do_poprawy(stan)
    ile = sum(len(v) for v in do_zmiany.values())
    pisz(f"Qdrant: punktów z błędnym `eli` w ładunku: {ile} (aktów docelowych {len(do_zmiany)})")
    ROBOCZE.mkdir(parents=True, exist_ok=True)
    (ROBOCZE / "qdrant-eli-przed.jsonl").write_text(
        "".join(json.dumps(w, ensure_ascii=False) + "\n" for w in przed), encoding="utf-8")
    if na_sucho or not ile:
        return {"punktow_do_poprawy": ile, "naniesione": 0,
                "po_aktach": {k: len(v) for k, v in do_zmiany.items()}}
    naniesione = 0
    for eli, ids in do_zmiany.items():
        for i in range(0, len(ids), 1000):
            qpost(f"/collections/{KOLEKCJA}/points/payload?wait=true",
                  {"payload": {"eli": eli}, "points": ids[i:i + 1000]})
            naniesione += len(ids[i:i + 1000])
        pisz(f"  {eli}: {len(ids)} punktów")
    return {"punktow_do_poprawy": ile, "naniesione": naniesione,
            "po_aktach": {k: len(v) for k, v in do_zmiany.items()}}


# ──────────────────────────────── kontrola ──────────────────────────────────


def sprawdz(stan: dict) -> dict:
    """Zapytania kontrolne — czy `art. 4a prawo bankowe` i `ORDYNACJA-PODATKOWA` trafiają."""
    wynik: dict = {}

    def po_etykiecie(fragment: str, ile: int = 5) -> list[dict]:
        offset, znalezione = None, []
        while len(znalezione) < ile:
            ciało = {"limit": 4000, "with_payload": True, "with_vector": False}
            if offset is not None:
                ciało["offset"] = offset
            w = qpost(f"/collections/{KOLEKCJA}/points/scroll", ciało)["result"]
            for p in w["points"]:
                if fragment.lower() in (p["payload"].get("etykieta") or "").lower():
                    znalezione.append({"id": p["id"], **p["payload"]})
                    if len(znalezione) >= ile:
                        break
            offset = w.get("next_page_offset")
            if offset is None:
                break
        return znalezione

    wynik["art_4a_prawo_bankowe"] = po_etykiecie("art. 4a · Prawo bankowe")
    wynik["ordynacja_podatkowa_art_119a"] = po_etykiecie("art. 119a · Ordynacja podatkowa")
    wynik["kkw_art_1"] = po_etykiecie("art. 1 · Kodeks karny wykonawczy")
    wynik["reszta_rozjazdow"] = reszta_rozjazdow(stan)
    return wynik


def reszta_rozjazdow(stan: dict) -> dict:
    """Przegląd całej kolekcji: czy ładunek `eli` zgadza się z rozstrzygnięciem v3."""
    r = stan["rozwiazywacz"]
    zmiany = stan["zmiany"]
    niezgodne, punktow, po_skrocie = 0, 0, collections.Counter()
    offset = None
    while True:
        ciało = {"limit": 4000, "with_payload": True, "with_vector": False}
        if offset is not None:
            ciało["offset"] = offset
        w = qpost(f"/collections/{KOLEKCJA}/points/scroll", ciało)["result"]
        for p in w["points"]:
            punktow += 1
            skrot = p["payload"].get("akt")
            oczekiwany = zmiany.get(skrot) or (r.rozwiaz_bazowo(skrot)[0] if skrot else None)
            if oczekiwany and p["payload"].get("eli") != oczekiwany:
                niezgodne += 1
                po_skrocie[skrot] += 1
        offset = w.get("next_page_offset")
        if offset is None:
            break
    pisz(f"kontrola całej kolekcji: {punktow} punktów, niezgodnych `eli`: {niezgodne}")
    return {"punktow": punktow, "niezgodnych": niezgodne,
            "najczestsze": dict(po_skrocie.most_common(15))}


# ────────────────────────────────── main ────────────────────────────────────


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--pomiar", action="store_true")
    p.add_argument("--zapisz", action="store_true")
    p.add_argument("--etykiety", action="store_true")
    p.add_argument("--qdrant", action="store_true")
    p.add_argument("--sprawdz", action="store_true")
    p.add_argument("--na-sucho", action="store_true", help="nic nie zapisuje do Qdranta")
    p.add_argument("--odswiez", action="store_true", help="przelicz pamięci podręczne")
    a = p.parse_args()
    if not any((a.pomiar, a.zapisz, a.etykiety, a.qdrant, a.sprawdz)):
        a.pomiar = a.zapisz = a.etykiety = a.qdrant = a.sprawdz = True

    stan = pomiar(a.odswiez)
    metryka = stan["metryka"]
    pisz(f"skrótów poprawionych: {metryka['skrotow_poprawionych']}, "
         f"jednostek {metryka['jednostek_pod_poprawionymi']} "
         f"(z tytułem {metryka['jednostek_z_tytulem']})")
    metryka["baza_lex"] = skala_bazy(stan)

    if a.zapisz:
        zapisz_poprawke(stan)
    if a.etykiety:
        metryka["etykiety"] = napraw_etykiety(stan, na_sucho=a.na_sucho)
    if a.qdrant:
        metryka["qdrant"] = napraw_qdrant(stan, na_sucho=a.na_sucho)
    if a.sprawdz:
        metryka["kontrola"] = sprawdz(stan)

    METRYKA.parent.mkdir(parents=True, exist_ok=True)
    # bieg cząstkowy (np. sam `--sprawdz`) nie kasuje sekcji z wcześniejszego biegu
    if METRYKA.exists():
        poprzednia = json.loads(METRYKA.read_text(encoding="utf-8"))
        poprzednia.update(metryka)
        metryka = poprzednia
    METRYKA.write_text(json.dumps(metryka, ensure_ascii=False, indent=1), encoding="utf-8")
    (DZIENNIKI / "skroty-imienniki-v3.json").write_text(
        json.dumps(metryka, ensure_ascii=False, indent=1), encoding="utf-8")
    pisz(f"metryka: {METRYKA}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
