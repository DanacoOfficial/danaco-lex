#!/usr/bin/env python3
"""Kolekcja wektorów tez `lex_tezy` — etykieta, wektor BGE-M3, założenie i zasilenie Qdrant.

Etap 7 planu `kontrola/orzeczenia-po-normie/PROJEKT.md` (wariant etykiety B, decyzje 37/38/43).
Jeden plik, trzy etapy, każdy pod właściwym interpreterem:

  etykieta  lex   → z norm tez składa etykietę „art. N § M · nazwa aktu · teza(≤150)",
                    dedupuje po lower(etykieta), pisze `etykiety-tezy-v1.jsonl`
  wektor    wiedza→ liczy wektory (ONNX, BGE-M3, okno 128, L2) do `wektory-tezy-v1.f32`
  kolekcja  wiedza→ zakłada `lex_tezy`, zasila punktami, indeksy ładunku, migawka

Domyślnie SUCHO: nic nie pisze do bazy ani do Qdrant. Właściwy bieg dokłada `--wykonaj`
(uruchamia koordynator). `--probka N` bierze N wierszy źródła i wymusza sucho.

Komendy pełnego biegu (koordynator, po domknięciu wczytania norm — Etapy 2-4):
  /danaco/programy/srodowiska/lex/bin/python3    baza/wektory/wektory_tezy.py etykieta --wykonaj
  /danaco/programy/srodowiska/wiedza/bin/python3 baza/wektory/wektory_tezy.py wektor  --wykonaj
  /danaco/programy/srodowiska/wiedza/bin/python3 baza/wektory/wektory_tezy.py kolekcja --wykonaj
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
W = KORZEN / "zrodla_biblioteka" / "wyciag" / "wektory"
QDRANT = "http://127.0.0.1:6333"
KOLEKCJA = "lex_tezy"
MODEL = "/danaco/programy/modele/embedder"
WYMIAR = 1024
OKNO = 128
WSAD = 32
PARTIA = 2048
HNSW = {"m": 16, "ef_construct": 100}
OBSZAR = "norma-tezy"
INDEKSY_LADUNKU = ("jednostki_id", "jednostka_id", "orzeczenia_nr")

# `zrodlo_normy` dopuszczone przez CHECK tabeli — źródła autotez idą do wektora,
# gdy odpowiadająca teza/autoteza jest publikowalna (filtr w SQL, nie tutaj).
ZRODLA = ("autoteza-ai-baza", "autoteza-gpu", "autoteza", "portal-legalbasis", "teza-yaml")

RXFORMULA = re.compile(
    r"^(?:Ustawa|Rozporządzenie|Dekret|Obwieszczenie|Uchwała|Zarządzenie|Postanowienie)"
    r"(?:\s+[^,]{0,80}?)?\s+z\s+dnia\s+\d{1,2}\s+\w+\s+\d{4}\s*r\.\s*[-–—]?\s*", re.IGNORECASE)
GORNY = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
SPLASZCZ = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")


# ───────────────────────────── składanie etykiety ───────────────────────────

def skroc(s: str, n: int = 150) -> str:
    """Teza przycięta na granicy wyrazu (decyzja 37, wariant B) — jak w buduj_etykiety_v2."""
    s = " ".join((s or "").split())
    if len(s) <= n:
        return s
    ciete = s[:n]
    spacja = ciete.rfind(" ")
    return (ciete[:spacja] if spacja > 40 else ciete).rstrip(" ,;–-")


def nazwa_aktu(tytul: str, typ: str = "") -> str:
    """Zdejmuje formułę identyfikacyjną — człon 2, bez cięcia (decyzja 38). Zgodny z lex_przepisy."""
    bez = RXFORMULA.sub("", tytul or "").strip().rstrip(".").strip()
    if bez.lower().startswith("w sprawie"):
        bez = bez[len("w sprawie"):].strip()
    if bez.lower().startswith("o ") and typ:
        bez = f"{typ.lower()} {bez}"
    return bez or (tytul or "").rstrip(".")


def _gorny(token: str) -> str:
    """„398^9" → „398⁹" — odtworzenie indeksu górnego z daszka rozbioru normy."""
    return re.sub(r"\^(\d+)", lambda m: m.group(1).translate(GORNY), token)


def adres_jednostki(numer_kanon: str) -> str:
    """Numer kanoniczny → adres jak pisze prawnik (adres_jednostki() z tory.py + indeks górny).

    Złożenie `_ust`/`_pkt`/`_lit` rozwija w „ust. / pkt / lit.", a daszek składu
    zamienia na indeks górny, więc „art. 398⁹", a nie „art. 3989".
    """
    czlony = (numer_kanon or "").split("_")
    if not czlony or not czlony[0]:
        return numer_kanon or ""
    wynik = [_gorny(czlony[0])]
    for czlon in czlony[1:]:
        for przyrostek in ("ust", "pkt", "lit"):
            if czlon.startswith(przyrostek):
                wynik.append(f"{przyrostek}. {_gorny(czlon[len(przyrostek):])}")
                break
        else:
            wynik.append(_gorny(czlon))
    return " ".join(wynik)


def splaszcz(numer_kanon: str) -> str:
    """Postać do porównania z `akty.jednostka.numer_kanon` — bez daszka, spacji i indeksu górnego."""
    return (numer_kanon or "").replace("^", "").replace("_", "").replace(" ", "").translate(SPLASZCZ).lower()


def etykieta_tezy(numer_kanon: str, dopisek: str | None, tytul: str | None,
                  typ: str | None, teza: str) -> str:
    """„{art. N § M} · {nazwa aktu} · {teza≤150}". Człon 2 pusty (brak nazwy) się pomija."""
    czlon1 = "art. " + adres_jednostki(numer_kanon)
    if dopisek and dopisek.strip():
        czlon1 = f"{czlon1} {dopisek.strip()}"
    czlon2 = nazwa_aktu(tytul or "", typ or "")
    return " · ".join(c for c in (czlon1, czlon2, skroc(teza, 150)) if c)


def sha(etykieta: str) -> str:
    return hashlib.sha256(etykieta.lower().encode("utf-8")).hexdigest()


# ─────────────────────────────── źródło z bazy ──────────────────────────────

SQL_TEZY = """
SELECT nt.id AS norma_id, nt.norma_tekst, nt.zrodlo_normy,
       w.jednostka_id AS wiodaca_id, w.eli, w.numer_kanon, w.dopisek,
       aj.numer_kanon AS aj_numer_kanon,
       t.id AS teza_pk, t.nr AS ref_nr, t.orzeczenie_nr AS orz_nr,
       t.sygnatura, t.teza, t.bramka, a.tytul, a.typ,
       (SELECT array_agg(DISTINCT j.jednostka_id)
          FROM pismiennictwo.norma_tezy_jednostka j
         WHERE j.norma_tezy_id = nt.id AND j.do_warstwy_1) AS jednostki_id
FROM pismiennictwo.norma_tezy nt
JOIN pismiennictwo.norma_tezy_jednostka w
  ON w.norma_tezy_id = nt.id AND w.czlon_wiodacy AND w.do_warstwy_1
JOIN pismiennictwo.teza t ON t.id = nt.teza_id
LEFT JOIN akty.akt a ON a.eli = w.eli
LEFT JOIN akty.jednostka aj ON aj.id = w.jednostka_id
WHERE nt.stan = 'rozwiazana' AND nt.bieg = %(bieg)s
  AND t.postac = 'teza' AND t.duplikat_do IS NULL
ORDER BY t.nr
"""

SQL_AUTOTEZY = """
SELECT nt.id AS norma_id, nt.norma_tekst, nt.zrodlo_normy,
       w.jednostka_id AS wiodaca_id, w.eli, w.numer_kanon, w.dopisek,
       aj.numer_kanon AS aj_numer_kanon,
       at.id AS autoteza_pk, at.nr AS ref_nr, at.orzeczenie_nr AS orz_nr,
       o.sygnatura, at.teza, a.tytul, a.typ,
       (SELECT array_agg(DISTINCT j.jednostka_id)
          FROM pismiennictwo.norma_tezy_jednostka j
         WHERE j.norma_tezy_id = nt.id AND j.do_warstwy_1) AS jednostki_id
FROM pismiennictwo.norma_tezy nt
JOIN pismiennictwo.norma_tezy_jednostka w
  ON w.norma_tezy_id = nt.id AND w.czlon_wiodacy AND w.do_warstwy_1
JOIN pismiennictwo.autoteza at ON at.id = nt.autoteza_id
LEFT JOIN akty.akt a ON a.eli = w.eli
LEFT JOIN akty.jednostka aj ON aj.id = w.jednostka_id
LEFT JOIN orzecznictwo.orzeczenie o ON o.nr = at.orzeczenie_nr
WHERE nt.stan = 'rozwiazana' AND nt.bieg = %(bieg)s AND at.do_publikacji
ORDER BY at.nr
"""


def polacz():
    import os
    import psycopg
    from psycopg.rows import dict_row
    return psycopg.connect(os.environ["LEX_DSN"], row_factory=dict_row)


def wybierz_bieg(cur, zadany: str | None) -> str | None:
    """Bieg z argumentu, potem z `pokolenie_aktywne`, na końcu jedyny obecny w norma_tezy."""
    if zadany:
        return zadany
    cur.execute("SELECT bieg FROM wspolne.pokolenie_aktywne WHERE obszar=%s AND aktywne", (OBSZAR,))
    w = cur.fetchone()
    if w:
        return w["bieg"]
    cur.execute("SELECT bieg, count(*) n FROM pismiennictwo.norma_tezy GROUP BY bieg ORDER BY 2 DESC")
    biegi = cur.fetchall()
    if len(biegi) == 1:
        return biegi[0]["bieg"]
    if not biegi:
        return None
    raise SystemExit(f"norma_tezy ma {len(biegi)} biegów, brak aktywnego pokolenia — podaj --bieg "
                     f"(np. {biegi[0]['bieg']})")


def pobierz(cur, bieg: str, probka: int | None) -> list[dict]:
    """Wiersze publikowalnych tez i autotez z normą wiodącą do warstwy 1 — do złożenia etykiet."""
    wiersze: list[dict] = []
    for rodzaj, sql, pk in (("teza", SQL_TEZY, "teza_pk"), ("autoteza", SQL_AUTOTEZY, "autoteza_pk")):
        if probka is not None and len(wiersze) >= probka:
            break
        cur.execute(sql + ("" if probka is None else f" LIMIT {probka - len(wiersze)}"), {"bieg": bieg})
        for r in cur.fetchall():
            r["rodzaj"] = rodzaj
            r["teza_pk"] = r.get("teza_pk")
            r["autoteza_pk"] = r.get("autoteza_pk")
            r["bramka"] = r.get("bramka")
            r["etykieta"] = etykieta_tezy(r["numer_kanon"], r["dopisek"], r["tytul"], r["typ"], r["teza"])
            wiersze.append(r)
    return wiersze


def grupuj(wiersze: list[dict]) -> list[dict]:
    """Jeden punkt = jedna unikalna etykieta (lower). Agreguje teza_ref, orzeczenia, jednostki."""
    grupy: dict[str, dict] = {}
    widziane_normy: set[int] = set()
    for r in wiersze:
        if r["norma_id"] in widziane_normy and r["rodzaj"] == "teza":
            pass  # jeden wiodący człon na normę; ewentualny duplikat i tak scali się po etykiecie
        widziane_normy.add(r["norma_id"])
        klucz = r["etykieta"].lower()
        g = grupy.get(klucz)
        if g is None:
            g = {"etykieta": r["etykieta"], "etykieta_sha": sha(r["etykieta"]), "znakow": len(r["etykieta"]),
                 "jednostka_id": r["wiodaca_id"], "eli": r["eli"], "norma": r["norma_tekst"],
                 "sygnatura": r["sygnatura"], "zrodlo_normy": r["zrodlo_normy"], "numer_kanon": r["numer_kanon"],
                 "aj_numer_kanon": r.get("aj_numer_kanon"), "teza_ref": set(), "orzeczenia_nr": set(),
                 "jednostki_id": set(), "teza_pks": set(), "autoteza_pks": set(), "flagi": set()}
            grupy[klucz] = g
        if r["ref_nr"] is not None:
            g["teza_ref"].add(r["ref_nr"])
        if r["orz_nr"] is not None:
            g["orzeczenia_nr"].add(r["orz_nr"])
        for j in (r["jednostki_id"] or []):
            g["jednostki_id"].add(j)
        if r["teza_pk"] is not None:
            g["teza_pks"].add(r["teza_pk"])
        if r["autoteza_pk"] is not None:
            g["autoteza_pks"].add(r["autoteza_pk"])
        if r.get("bramka") == "nie-przeszla":
            g["flagi"].add("kontrola-cytatu")
    return sorted(grupy.values(), key=lambda g: g["etykieta_sha"])


def ladunek(g: dict) -> dict:
    """Ładunek punktu zgodny z torem zapytań (Etap 8): głos na jednostka_id, reszta do wyświetlenia."""
    return {"teza_ref": sorted(g["teza_ref"]), "orzeczenia_nr": sorted(g["orzeczenia_nr"]),
            "sygnatura": g["sygnatura"], "norma": g["norma"], "jednostka_id": g["jednostka_id"],
            "jednostki_id": sorted(g["jednostki_id"]), "eli": g["eli"], "zrodlo_normy": g["zrodlo_normy"],
            "flagi": sorted(g["flagi"])}


# ─────────────────────── tabela mapy punkt↔teza (wektor_tezy) ────────────────

DDL_WEKTOR_TEZY = """
CREATE TABLE IF NOT EXISTS pismiennictwo.wektor_tezy (
  punkt_id     bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  bieg         text   NOT NULL,
  teza_id      bigint REFERENCES pismiennictwo.teza(id),
  autoteza_id  bigint REFERENCES pismiennictwo.autoteza(id),
  etykieta_sha text   NOT NULL,
  CONSTRAINT wektor_tezy_jedno_zrodlo_chk CHECK ((teza_id IS NULL) <> (autoteza_id IS NULL))
)
"""


def _lock_timeout(cur) -> None:
    cur.execute("SET lock_timeout = '5s'")


def zaloz_wektor_tezy(con) -> None:
    """CREATE TABLE nowej mapy + indeks unikalny CONCURRENTLY (zero ALTER tabel zastanych).

    Klucze obce biorą na teza/autoteza zamek SHARE ROW EXCLUSIVE (blokuje zapis, nie
    odczyt); lock_timeout 5 s z ponowieniem jak w baza/naprawy/10_budzet_zlozenia.py.
    """
    for proba in range(6):
        try:
            with con.cursor() as cur:
                _lock_timeout(cur)
                cur.execute(DDL_WEKTOR_TEZY)
            con.commit()
            break
        except Exception as e:  # noqa: BLE001 — ponawiamy tylko zamek, resztę podnosimy
            con.rollback()
            if "lock" not in str(e).lower() or proba == 5:
                raise
            time.sleep(2 * (proba + 1))
    con.autocommit = True
    with con.cursor() as cur:
        cur.execute("CREATE UNIQUE INDEX CONCURRENTLY IF NOT EXISTS wektor_tezy_sha_idx "
                    "ON pismiennictwo.wektor_tezy (bieg, etykieta_sha)")
    con.autocommit = False


def przydziel_id(con, bieg: str, grupy: list[dict]) -> dict[str, int]:
    """Idempotentnie nadaje punkt_id: INSERT ON CONFLICT DO NOTHING, potem odczyt po sha.

    Domyka rozjazd id znany z lex_przepisy — id punktu pochodzi z tabeli, nie z pliku.
    """
    with con.cursor() as cur:
        _lock_timeout(cur)
        dane = [(bieg, (min(g["teza_pks"]) if g["teza_pks"] else None),
                 (None if g["teza_pks"] else min(g["autoteza_pks"])), g["etykieta_sha"]) for g in grupy]
        cur.executemany(
            "INSERT INTO pismiennictwo.wektor_tezy (bieg, teza_id, autoteza_id, etykieta_sha) "
            "VALUES (%s,%s,%s,%s) ON CONFLICT (bieg, etykieta_sha) DO NOTHING", dane)
        con.commit()
        cur.execute("SELECT punkt_id, etykieta_sha FROM pismiennictwo.wektor_tezy WHERE bieg=%s", (bieg,))
        return {r["etykieta_sha"]: r["punkt_id"] for r in cur.fetchall()}


# ──────────────────────────────── etap: etykieta ────────────────────────────

def metryka_etykiet(grupy: list[dict], wierszy: int) -> dict:
    dl = sorted(g["znakow"] for g in grupy)
    zrodla: dict[str, int] = {}
    niezgodne = zlozone = bez_nazwy = 0
    for g in grupy:
        zrodla[g["zrodlo_normy"]] = zrodla.get(g["zrodlo_normy"], 0) + 1
        if len(g["jednostki_id"]) > 1:
            zlozone += 1
        if g["aj_numer_kanon"] and splaszcz(g["numer_kanon"]) != splaszcz(g["aj_numer_kanon"]):
            niezgodne += 1
        if " · " not in g["etykieta"] or g["etykieta"].count(" · ") < 2:
            bez_nazwy += 1
    return {"wierszy_zrodla": wierszy, "punktow": len(grupy),
            "wsp_dedup": round(len(grupy) / max(wierszy, 1), 3),
            "tez_unikalnych": len({p for g in grupy for p in g["teza_pks"]}),
            "czlon1_niezgodnych_z_jednostka": niezgodne, "normy_zlozone": zlozone,
            "bez_nazwy_aktu": bez_nazwy, "zrodla_normy": zrodla,
            "znakow_min": dl[0] if dl else 0, "znakow_mediana": dl[len(dl) // 2] if dl else 0,
            "znakow_srednia": round(sum(dl) / len(dl), 1) if dl else 0, "znakow_max": dl[-1] if dl else 0}


def etap_etykieta(a) -> int:
    wy = Path(a.wy) if a.wy else W
    plik = wy / (f"etykiety-tezy-v1{'' if a.wykonaj else '-probka'}.jsonl")
    with polacz() as con, con.cursor() as cur:
        bieg = wybierz_bieg(cur, a.bieg)
        if bieg is None:
            print(json.dumps({"zablokowany": True, "powod": "pismiennictwo.norma_tezy jest puste "
                              "(0 wierszy) — wczytanie norm to Etapy 2-4; etykiet nie ma z czego złożyć"},
                             ensure_ascii=False))
            plik.write_text("", encoding="utf-8")
            return 0
        wiersze = pobierz(cur, bieg, a.probka)
        grupy = grupuj(wiersze)
        mapa = przydziel_id(con, bieg, grupy) if a.wykonaj else {}
    for i, g in enumerate(grupy):
        g["punkt_id"] = mapa.get(g["etykieta_sha"], i + 1)  # sucho: id zastępcze do pomiaru
    grupy.sort(key=lambda g: g["punkt_id"])
    with plik.open("w", encoding="utf-8") as f:
        for g in grupy:
            f.write(json.dumps({"punkt_id": g["punkt_id"], "etykieta": g["etykieta"],
                                "etykieta_sha": g["etykieta_sha"], "znakow": g["znakow"],
                                "teza_pk": (min(g["teza_pks"]) if g["teza_pks"] else None),
                                "autoteza_pk": (None if g["teza_pks"] else min(g["autoteza_pks"], default=None)),
                                "payload": ladunek(g)}, ensure_ascii=False) + "\n")
    m = metryka_etykiet(grupy, len(wiersze))
    m.update({"bieg": bieg, "wykonano_zapis": bool(a.wykonaj), "plik": str(plik)})
    (wy / "KONTROLA-ETYKIETY-TEZ.json").write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(m, ensure_ascii=False))
    return 0


# ──────────────────────────────── etap: wektor ──────────────────────────────

def etap_wektor(a) -> int:
    import numpy as np
    import onnxruntime as ort
    from transformers import AutoTokenizer

    wy = Path(a.wy) if a.wy else W
    zrodlo = Path(a.z_pliku) if a.z_pliku else (wy / f"etykiety-tezy-v1{'' if a.wykonaj else '-probka'}.jsonl")
    cel = wy / f"wektory-tezy-v1{'' if a.wykonaj else '-probka'}.f32"
    if not zrodlo.exists() or zrodlo.stat().st_size == 0:
        print(json.dumps({"zablokowany": True, "powod": f"brak etykiet w {zrodlo} — najpierw etap „etykieta"}, ensure_ascii=False))
        return 0
    etykiety = [json.loads(l)["etykieta"] for l in zrodlo.open(encoding="utf-8") if l.strip()]
    if a.probka is not None:
        etykiety = etykiety[:a.probka]
    gotowe = cel.stat().st_size // (WYMIAR * 4) if cel.exists() else 0
    if gotowe >= len(etykiety):
        print(json.dumps({"etykiet": len(etykiety), "policzone": gotowe, "nic_do_liczenia": True}, ensure_ascii=False))
        return 0

    tok = AutoTokenizer.from_pretrained(MODEL)
    t0 = time.time()
    opcje = ort.SessionOptions()
    opcje.intra_op_num_threads = a.watki
    opcje.inter_op_num_threads = 1
    sesja = ort.InferenceSession(f"{MODEL}/onnx/model.onnx", opcje, providers=["CPUExecutionProvider"])
    zaladowanie = time.time() - t0

    start = time.time()
    with cel.open("ab") as wyj:
        for p in range(gotowe, len(etykiety), PARTIA):
            partia = etykiety[p:p + PARTIA]
            kolej = sorted(range(len(partia)), key=lambda i: len(partia[i]))
            wynik = np.empty((len(partia), WYMIAR), dtype=np.float32)
            for b in range(0, len(kolej), WSAD):
                idx = kolej[b:b + WSAD]
                paczka = tok([partia[i] for i in idx], padding=True, truncation=True,
                             max_length=OKNO, return_tensors="np")
                v = sesja.run(["sentence_embedding"], {"input_ids": paczka["input_ids"],
                                                       "attention_mask": paczka["attention_mask"]})[0]
                v = v / np.linalg.norm(v, axis=1, keepdims=True)
                for m, i in enumerate(idx):
                    wynik[i] = v[m]
            wyj.write(wynik.tobytes())
            wyj.flush()
    czas = time.time() - start
    tempo = (len(etykiety) - gotowe) / max(czas, 1e-9)
    raport = {"etykiet": len(etykiety), "policzone_teraz": len(etykiety) - gotowe, "watki": a.watki, "okno": OKNO,
              "zaladowanie_modelu_s": round(zaladowanie, 1), "czas_liczenia_s": round(czas, 2),
              "etykiet_na_sekunde": round(tempo, 1), "plik": str(cel),
              "szac_min_120350_pkt": round(120350 / tempo / 60, 1), "szac_min_158187_pkt": round(158187 / tempo / 60, 1)}
    if a.probka is not None or not a.wykonaj:  # kontrola tylko na próbie: przebieg tokenizacji jest drogi
        dl = sorted(len(tok(e, truncation=False)["input_ids"]) for e in etykiety)
        macierz = np.fromfile(cel, dtype=np.float32).reshape(-1, WYMIAR)
        raport.update({"tokenow_mediana": dl[len(dl) // 2], "tokenow_max": dl[-1],
                       "etykiet_ponad_128_tok": sum(1 for d in dl if d > OKNO),
                       "udzial_ponad_128": round(sum(1 for d in dl if d > OKNO) / len(dl), 4),
                       "norma_wektora_0": round(float(np.linalg.norm(macierz[0])), 4)})
    print(json.dumps(raport, ensure_ascii=False))
    return 0


# ─────────────────────────────── etap: kolekcja ─────────────────────────────

def etap_kolekcja(a) -> int:
    import numpy as np
    import requests

    wy = Path(a.wy) if a.wy else W
    etyk = wy / f"etykiety-tezy-v1{'' if a.wykonaj else '-probka'}.jsonl"
    wek = wy / f"wektory-tezy-v1{'' if a.wykonaj else '-probka'}.f32"
    if not etyk.exists() or not wek.exists():
        print(json.dumps({"zablokowany": True, "powod": f"brak {etyk.name} lub {wek.name} — najpierw etapy etykieta i wektor"}, ensure_ascii=False))
        return 0
    meta = [json.loads(l) for l in etyk.open(encoding="utf-8") if l.strip()]
    surowe = np.fromfile(wek, dtype=np.float32)
    n = min(surowe.size // WYMIAR, len(meta))
    v = surowe[:n * WYMIAR].reshape(n, WYMIAR)
    cialo_kolekcji = {"vectors": {"size": WYMIAR, "distance": "Cosine"}, "hnsw_config": HNSW, "on_disk_payload": True}

    if not a.wykonaj:
        istnieje = requests.get(f"{QDRANT}/collections/{KOLEKCJA}", timeout=10).status_code == 200
        print(json.dumps({"podglad": True, "kolekcja": KOLEKCJA, "juz_istnieje": istnieje,
                          "cialo_PUT_kolekcji": cialo_kolekcji, "indeksy_ladunku": list(INDEKSY_LADUNKU),
                          "punktow_do_zasilenia": n, "przyklad_punktu": {"id": meta[0]["punkt_id"], "payload": meta[0]["payload"]},
                          "uwaga": "sucho — nic nie wysłano do Qdrant"}, ensure_ascii=False))
        return 0

    r = requests.put(f"{QDRANT}/collections/{KOLEKCJA}", json=cialo_kolekcji, timeout=60)
    if r.status_code not in (200, 409):
        sys.exit(f"Qdrant odmówił założenia {KOLEKCJA}: {r.status_code} {r.text[:200]}")
    for pole in INDEKSY_LADUNKU:
        requests.put(f"{QDRANT}/collections/{KOLEKCJA}/index?wait=true",
                     json={"field_name": pole, "field_schema": "integer"}, timeout=60).raise_for_status()
    wyslane = 0
    for i in range(0, n, 256):
        punkty = [{"id": meta[j]["punkt_id"], "vector": v[j].tolist(), "payload": meta[j]["payload"]}
                  for j in range(i, min(i + 256, n))]
        requests.put(f"{QDRANT}/collections/{KOLEKCJA}/points?wait=false",
                     json={"points": punkty}, timeout=180).raise_for_status()
        wyslane += len(punkty)
    requests.post(f"{QDRANT}/collections/{KOLEKCJA}/snapshots", timeout=300)
    info = requests.get(f"{QDRANT}/collections/{KOLEKCJA}", timeout=30).json()["result"]
    print(json.dumps({"kolekcja": KOLEKCJA, "wyslane": wyslane, "points_count": info["points_count"],
                      "indexed_vectors_count": info.get("indexed_vectors_count"), "status": info["status"]}, ensure_ascii=False))
    return 0


# ─────────────────────────────────── wejście ────────────────────────────────

def main() -> int:
    p = argparse.ArgumentParser(description="Kolekcja wektorów tez lex_tezy (Etap 7).")
    p.add_argument("etap", choices=["etykieta", "wektor", "kolekcja"])
    p.add_argument("--wykonaj", action="store_true", help="właściwy bieg z zapisem (domyślnie sucho)")
    p.add_argument("--probka", type=int, help="weź N wierszy źródła; wymusza sucho")
    p.add_argument("--bieg", help="bieg norm; domyślnie z pokolenie_aktywne")
    p.add_argument("--z-pliku", dest="z_pliku", help="etap wektor: czytaj etykiety z tego pliku")
    p.add_argument("--wy", help="katalog wyjścia (domyślnie katalog roboczy z baza/miejsca.py)")
    p.add_argument("--watki", type=int, default=12, help="wątki ONNX (etap wektor)")
    a = p.parse_args()
    if a.probka is not None and a.wykonaj:
        sys.exit("--probka i --wykonaj wykluczają się: próba nigdy nie pisze do produkcji")
    return {"etykieta": etap_etykieta, "wektor": etap_wektor, "kolekcja": etap_kolekcja}[a.etap](a)


if __name__ == "__main__":
    raise SystemExit(main())
