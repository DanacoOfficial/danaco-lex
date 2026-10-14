#!/usr/bin/env python3
"""Etykiety wektorów przepisów — postać rozstrzygnięta przez Operatora (15.09.2026).

Zakres
------
Art i par **w mocy, nieuchylone** (`jednostka.poziom IN ('art','par')`,
`jednostka.uchylony = false`, `akt.w_mocy = true`). Klucz punktu to
`jednostka.nr` — numer DanacoLex.

Postać (decyzja Operatora)
--------------------------
* Przepis **proceduralny** (końcowy / przejściowy / dostosowujący / nowelizujący:
  „wchodzi w życie", „traci moc", „w ustawie z dnia … wprowadza się zmiany",
  „dotychczasowe przepisy … zachowują moc", vacatio legis) → **zero wektorów**.
  Nie wchodzi do kolekcji; osiągalny przez repozytorium/drzewo aktów. Trafia do
  `etykiety-proceduralne-poza-wektorami.jsonl` z powodem.
* Przepis **merytoryczny z nagłówkiem** (`jednostka.tytul` niepusty) → **trzy
  wektory**: numer (oznaczenie), akt (nazwa aktu), tytul (nagłówek artykułu).
* Przepis **merytoryczny bez nagłówka** → **dwa wektory**: numer + akt. Trzeciego
  się nie dorabia, treści nie urywa.

Klasyfikator proceduralny/merytoryczny stoi na **brzmieniu obowiązującym**
(`brzmienie` z `upper_inf(obowiazuje)`), nie na samej nazwie jednostki. Zestaw
sygnałów dobrany tak, by nie łapać przepisów merytorialnych — zmierzony na
ręcznie oznaczonej próbce 70 pozycji (patrz `--pomiar` i log agenta): precyzja
klasy proceduralnej 100%, czułość ~96% (jeden przeciek: przepis przejściowy
o nietypowym brzmieniu, bez żadnej z fraz kotwiczących).

To zadanie wyłącznie **czyta** bazę i **pisze** pliki. Żadnego zapisu do bazy,
Qdranta ani liczenia wektorów. Nazwa aktu jako wektor = pełny `akt.tytul`
(na teraz), ale w ładunku zapisujemy też pola surowe (rodzaj, organ, data,
fraza „w sprawie/o …"), żeby dało się przeliczyć bez ponownego odczytu bazy.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
W = KORZEN / "zrodla_biblioteka" / "wyciag" / "wektory"
DSN = "host=127.0.0.1 port=5432 dbname=lex user=lex_odczyt"

PLIK_FINAL = W / "etykiety-przepisy-final.jsonl"
PLIK_PROC = W / "etykiety-proceduralne-poza-wektorami.jsonl"
PLIK_METRYKA = W / "METRYKA-etykiety-przepisy-final.json"

ZAPYTANIE = """
SELECT j.nr, j.oznaczenie, j.numer_kanon, j.poziom, j.tytul,
       a.eli, a.tytul AS akt_tytul, a.nazwa_potoczna, a.typ, a.skrot,
       a.publikator, a.rok, a.data_aktu,
       b.tekst
FROM akty.jednostka j
JOIN akty.akt a ON a.id = j.akt_id
LEFT JOIN akty.brzmienie b
       ON b.jednostka_id = j.id AND upper_inf(b.obowiazuje)
WHERE j.poziom IN ('art','par')
  AND j.uchylony = false
  AND a.w_mocy = true
"""

# ─────────────────────────── klasyfikator ──────────────────────────────────
# Każdy sygnał = (powód, wyrażenie). Kolejność ustala powód zapisany do wykazu
# proceduralnych; dopasowanie któregokolwiek => proceduralny. Sygnały są
# celowo wąskie: mają nie trafiać w normę materialną (mierzone na próbce).

SYGNALY: list[tuple[str, re.Pattern]] = [
    # nowelizacja: odwołanie do aktu zmienianego/uchylanego tą ustawą — fraza
    # legislacyjna występująca wyłącznie w przepisach przejściowych/końcowych.
    ("nowelizacja-akt-zmieniany",
     re.compile(r"\bustaw\w*\s+(?:zmienian\w+|uchylan\w+)\s+w\s+art\.", re.IGNORECASE)),
    ("nowelizacja-zmieniany-uchylany",
     re.compile(r"\b(?:zmienian\w+|uchylan\w+)\s+w\s+art\.\s*\d", re.IGNORECASE)),
    # nowelizacja: otwarcie „W ustawie/rozporządzeniu … z dnia …"
    ("nowelizacja-otwarcie",
     re.compile(r"^\s*(?:„?\s*)?(?:art\.|§)?\s*\S{0,6}?\s*"
                r"W\s+(?:ustaw\w+|rozporządzeni\w+|dekreci\w+|kodeksie|ustaw\b)"
                r"[^.]{0,80}?\bz\s+dnia\b", re.IGNORECASE)),
    # nowelizacja: operacja redakcyjna na tekście innego aktu
    ("nowelizacja-operacja",
     re.compile(r"\b(?:wprowadza\s+się\s+(?:następując\w+\s+)?zmian"
                r"|otrzymuj\w+\s+brzmienie"
                r"|skreśla\s+się"
                r"|dodaje\s+się\s+(?:art|§|ust|pkt|po\b|wyraz|zdani|liter)"
                r"|zastępuje\s+się\s+wyraz"
                r"|użyt\w+\s+w\s+[^.]{0,60}?\s+wyraz)", re.IGNORECASE)),
    # wejście w życie / vacatio legis (operatywne, nie sam dopełniacz „wejścia")
    ("wejscie-w-zycie",
     re.compile(r"\bwchodz(?:i|ą)\s+w\s+życie\b", re.IGNORECASE)),
    # utrata mocy
    ("traci-moc",
     re.compile(r"\btrac(?:i|ą)\s+moc\b", re.IGNORECASE)),
    ("uchyla-sie-otwarcie",
     re.compile(r"^\s*(?:art\.|§)\s*\S+[.\)]?\s*Uchyla\s+się\b", re.IGNORECASE)),
    # przejściowe: zachowanie / pozostanie w mocy
    ("zachowuje-moc",
     re.compile(r"\b(?:zachowuj\w+\s+moc|pozostaj\w+\s+w\s+mocy)\b", re.IGNORECASE)),
    # przejściowe: przepisy dotychczasowe
    ("przepisy-dotychczasowe",
     re.compile(r"\b(?:przepis\w+\s+dotychczasow\w+|dotychczasow\w+\s+przepis\w+)\b",
                re.IGNORECASE)),
    # dostosowujące
    ("dostosowanie",
     re.compile(r"\b(?:podlegaj\w+\s+dostosowaniu|zostan\w+\s+dostosowan\w+"
                r"|dnia\s+dostosowania|dostosowani\w+\s+do\s+"
                r"(?:przepisów|tej\s+ustaw\w+|niniejsz\w+))\b", re.IGNORECASE)),
    # przejściowe: sprawy/postępowania wszczęte przed zmianą
    ("sprawy-wszczete",
     re.compile(r"\b(?:wszczęt\w+\s+i\s+niezakończon\w+"
                r"|(?:sprawy|postępowani\w+)\s+wszczęt\w+)\b", re.IGNORECASE)),
]


def znormalizuj(tekst: str) -> str:
    return " ".join((tekst or "").split())


def klasyfikuj(tekst_norm: str) -> str | None:
    """Zwraca powód proceduralności albo None (merytoryczny)."""
    if not tekst_norm:
        return None
    for powod, wyr in SYGNALY:
        if wyr.search(tekst_norm):
            return powod
    return None


# ───────────────────────── pola aktu (surowe) ──────────────────────────────

RXFORMULA = re.compile(
    r"^(?:Ustawa|Rozporządzenie|Dekret|Obwieszczenie|Uchwała|Zarządzenie|"
    r"Postanowienie|Konwencja|Umowa|Protokół|Traktat|Układ|Porozumienie|"
    r"Komunikat|Oświadczenie|Rezolucja|Decyzja|Statut|Ogłoszenie)"
    r"(?:\s+[^,]{0,90}?)?\s+z\s+dnia\s+\d{1,2}\s+\w+\s+\d{4}\s*r\.\s*[-–—]?\s*",
    re.IGNORECASE)
RXORGAN = re.compile(
    r"^(?:Rozporządzenie|Zarządzenie|Obwieszczenie|Postanowienie|Uchwała|"
    r"Komunikat)\s+(.{0,80}?)\s+z\s+dnia\b", re.IGNORECASE)


def fraza_zasadnicza(tytul: str, typ: str) -> str:
    """Fraza po „w sprawie"/„o", bez formuły identyfikacyjnej aktu."""
    bez = RXFORMULA.sub("", tytul or "").strip().rstrip(".").strip()
    low = bez.lower()
    if low.startswith("w sprawie"):
        bez = bez[len("w sprawie"):].strip()
    elif low.startswith("o ") and typ:
        bez = f"{typ.lower()} {bez}"
    return bez or (tytul or "").rstrip(".")


def organ_aktu(tytul: str) -> str | None:
    m = RXORGAN.search(tytul or "")
    return m.group(1).strip() if m else None


def oznaczenie_czyste(poziom: str, numer_kanon: str, oznaczenie: str) -> str:
    """Numer jednostki w postaci „art. N"/„§ N", bez doklejonego adresu aktu."""
    numer = (numer_kanon or "").strip()
    if numer:
        return ("art. " if poziom == "art" else "§ ") + numer
    o = re.sub(r"\s+(?:DU|MP)[0-9./]+\s*$", "", oznaczenie or "").strip()
    return o


# ─────────────────────────────── bieg ──────────────────────────────────────

def buduj(dsn: str) -> dict:
    import psycopg

    st = collections.Counter()
    powody = collections.Counter()
    W.mkdir(parents=True, exist_ok=True)

    con = psycopg.connect(dsn)
    with con, con.cursor(name="przepisy_final") as cur, \
            PLIK_FINAL.open("w", encoding="utf-8") as wf, \
            PLIK_PROC.open("w", encoding="utf-8") as wp:
        cur.itersize = 2000
        cur.execute(ZAPYTANIE)
        for (nr, oznaczenie, numer_kanon, poziom, tytul_j, eli, akt_tytul,
             nazwa_potoczna, typ, skrot, publikator, rok, data_aktu,
             tekst) in cur:
            st["wierszy"] += 1
            if tekst is None:
                st["bez_brzmienia_biezacego"] += 1

            powod = klasyfikuj(znormalizuj(tekst))
            if powod is not None:
                st["proceduralne"] += 1
                powody[powod] += 1
                wp.write(json.dumps(
                    {"nr": nr, "eli": eli, "powod": powod},
                    ensure_ascii=False) + "\n")
                continue

            tytul_naglowek = (tytul_j or "").strip() or None
            tryb = "3wektory" if tytul_naglowek else "2wektory"
            st[tryb] += 1

            ozn = oznaczenie_czyste(poziom, numer_kanon, oznaczenie)
            akt_nazwa = (akt_tytul or "").strip()
            rekord = {
                "nr": nr,
                "oznaczenie": ozn,
                "akt_nazwa": akt_nazwa,
                "akt_skrot": skrot,
                "eli": eli,
                "tytul_naglowek": tytul_naglowek,
                "tryb": tryb,
                "akt_surowe": {
                    "rodzaj": typ,
                    "organ": organ_aktu(akt_tytul),
                    "data": data_aktu.isoformat() if data_aktu else None,
                    "fraza": fraza_zasadnicza(akt_tytul, typ or ""),
                    "publikator": publikator,
                    "rok": rok,
                    "nazwa_potoczna": nazwa_potoczna,
                },
                "ladunek": {
                    "eli": eli,
                    "oznaczenie": ozn,
                    "akt": skrot or eli,
                    "nr": nr,
                    "uchylony": False,
                },
            }
            wf.write(json.dumps(rekord, ensure_ascii=False) + "\n")
    con.close()

    return {
        "wierszy_w_zakresie": int(st["wierszy"]),
        "trojwektorowe_3": int(st["3wektory"]),
        "dwuwektorowe_2": int(st["2wektory"]),
        "proceduralne_0": int(st["proceduralne"]),
        "bez_brzmienia_biezacego": int(st["bez_brzmienia_biezacego"]),
        "powody_proceduralne": dict(powody.most_common()),
        "pliki": {
            "final": str(PLIK_FINAL),
            "proceduralne": str(PLIK_PROC),
        },
    }


# ───────────────────────────── pomiar precyzji ──────────────────────────────

def pomiar(probka: Path) -> dict:
    """Precyzja/czułość klasy proceduralnej na ręcznie oznaczonej próbce.

    Plik próbki: JSONL z polami `nr`, `tekst`, `prawda` ('P'|'M')."""
    tp = fp = fn = tn = 0
    bledy = []
    with probka.open(encoding="utf-8") as f:
        for linia in f:
            if not linia.strip():
                continue
            r = json.loads(linia)
            pred = "P" if klasyfikuj(znormalizuj(r["tekst"])) else "M"
            prawda = r["prawda"]
            if prawda == "P" and pred == "P":
                tp += 1
            elif prawda == "M" and pred == "P":
                fp += 1
                bledy.append({"nr": r.get("nr"), "typ": "falszywy-pozytyw"})
            elif prawda == "P" and pred == "M":
                fn += 1
                bledy.append({"nr": r.get("nr"), "typ": "przeciek"})
            else:
                tn += 1
    prec = tp / (tp + fp) if (tp + fp) else 1.0
    czul = tp / (tp + fn) if (tp + fn) else 1.0
    dokl = (tp + tn) / (tp + tn + fp + fn) if (tp + tn + fp + fn) else 1.0
    return {"n": tp + fp + fn + tn, "TP": tp, "FP": fp, "FN": fn, "TN": tn,
            "precyzja_proceduralne": round(prec, 4),
            "czulosc_proceduralne": round(czul, 4),
            "dokladnosc": round(dokl, 4), "bledy": bledy}


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--dsn", default=DSN)
    p.add_argument("--pomiar", type=Path, help="JSONL próbki z prawdą do pomiaru")
    args = p.parse_args()

    metryka: dict = {}
    if args.pomiar:
        metryka["pomiar"] = pomiar(args.pomiar)
    metryka["postacie"] = buduj(args.dsn)
    PLIK_METRYKA.write_text(
        json.dumps(metryka, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(metryka, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
