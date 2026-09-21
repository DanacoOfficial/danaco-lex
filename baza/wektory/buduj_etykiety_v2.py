#!/usr/bin/env python3
"""Etykiety wektorów v2 — pełna nazwa aktu przy każdej jednostce (decyzje 28, 37, 38).

Co zmienia wobec `buduj_etykiety.py`
------------------------------------
v1 rozwiązywał `akt_skrot` → ELI dwiema drogami: słownikiem `skrot-eli.json`
(287 pozycji) i przepuszczeniem skrótu w postaci `DU/rok/poz` wprost jako ELI.
To załatwiało 33 298 z 43 006 różnych skrótów; reszta jednostek **wypadała**
z kolekcji (człon 2 pusty → `bez_nazwy_aktu`), a jednostka, której skrótem był
adres tekstu jednolitego, wypadała jako „nienormatywna”, bo pod tym adresem
w rejestrze leży *Obwieszczenie* o ogłoszeniu tekstu jednolitego, nie ustawa.

v2 dokłada dwa źródła rozwinięcia, oba z `zrodla/`:

1. `akty_zrodlo.0001.jsonl.zst` (42 969 par `skrot → eli`) wraz z
   `akty_aliasy.0001.jsonl.zst` — ta sama tablica, z której korzysta
   `baza/ladowanie/akty_wspolne.py::wczytaj_skroty`;
2. **mapa głów łańcucha** z `pozycje_lancucha` wykazu aktów — adres tekstu
   jednolitego sprowadzany do aktu macierzystego (`DU/2024/1568` → `DU/1964/296`
   Kodeks postępowania cywilnego). Konwencja jak w `akty_wspolne.py::Lancuchy`.

Poza tym v2 trzyma się **decyzji 38** dosłownie: nazwy aktu się nie tnie
(v1 skracał człon 2 do 120 znaków). Limit 150 dotyczy tytułu jednostki.

Nic nie nadpisuje: pisze `etykiety-przepisy-v2.jsonl`, `etykiety-akty-v2.jsonl`,
`kolejka-etykiety-v2.jsonl` i `METRYKA-etykiety-v2.json`. Wektorów nie liczy.
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import re
import subprocess
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
ZRODLA = KORZEN / "zrodla_biblioteka"
W = ZRODLA / "wyciag" / "wektory"
WYKAZ = ZRODLA / "akty-prawne" / "wykaz" / "akty-wykaz.jsonl"
AKTY_ZRODLO = ZRODLA / "akty-prawne" / "wykaz" / "akty" / "akty_zrodlo.0001.jsonl.zst"
AKTY_ALIASY = ZRODLA / "akty-prawne" / "wykaz" / "akty" / "akty_aliasy.0001.jsonl.zst"
# Warstwa poprawki imienników (reguła v3: pokrycie zbioru numerów jednostek,
# czas, pierwszeństwo aktu nieuchylonego) — `baza/segmentacja/rozwiazywanie_skrotow_v3.py`.
POPRAWKA_SKROTOW = KORZEN / "baza" / "dane-posrednie" / "skroty-v3" / "poprawka-skrotow.jsonl"
ARTYKULY = str(ZRODLA / "wyciag" / "artykuly" / "artykuly.000[1-5].jsonl.zst")

NORM = {"Ustawa", "Rozporządzenie", "Dekret", "Kodeks"}
RXZM = re.compile(r"\bo\s+zmianie\b|zmieniaj[ąa]c", re.IGNORECASE)
RXTRESC_ZM = re.compile(r"^\s*(?:art\.|§)\s*[\w]+\.?\s*\n?\s*W\s+(?:ustawie|rozporz[ąa]dzeniu)\b", re.IGNORECASE)
RXWEJSCIE = re.compile(r"wchodzi\s+w\s+życie", re.IGNORECASE)
RXFORMULA = re.compile(
    r"^(?:Ustawa|Rozporządzenie|Dekret|Obwieszczenie|Uchwała|Zarządzenie|Postanowienie)"
    r"(?:\s+[^,]{0,80}?)?\s+z\s+dnia\s+\d{1,2}\s+\w+\s+\d{4}\s*r\.\s*[-–—]?\s*", re.IGNORECASE)


# ───────────────────────────── wspólne z v1 ─────────────────────────────────

def skroc(s: str, n: int = 150) -> str:
    s = " ".join((s or "").split())
    if len(s) <= n:
        return s
    ciete = s[:n]
    spacja = ciete.rfind(" ")
    return (ciete[:spacja] if spacja > 40 else ciete).rstrip(" ,;–-")


def nazwa_aktu(tytul: str, typ: str = "") -> str:
    """Zdejmuje formułę identyfikacyjną, zostawia to, czym akt się nazywa."""
    bez = RXFORMULA.sub("", tytul or "").strip().rstrip(".").strip()
    if bez.lower().startswith("w sprawie"):
        bez = bez[len("w sprawie"):].strip()
    if bez.lower().startswith("o ") and typ:
        bez = f"{typ.lower()} {bez}"
    return bez or (tytul or "").rstrip(".")


def norm_wersaliki(tekst: str) -> str:
    """Tytuł → postać wersalikowa z myślnikami (jak `wspolne_89.norm_wersaliki`)."""
    for a, z in zip("ąćęłńóśżźĄĆĘŁŃÓŚŻŹ", "acelnoszzACELNOSZZ"):
        tekst = tekst.replace(a, z)
    return re.sub(r"[^A-Z0-9]+", "-", tekst.upper()).strip("-")


def czlon1(oznaczenie: str, numer: str, skrot: str) -> str:
    o = (oznaczenie or "").strip()
    if skrot and o.endswith(" " + skrot):
        o = o[: -len(skrot) - 1].strip()
    return o or f"art. {numer}"


def wiersze_zst(sciezka: Path | str):
    proc = subprocess.Popen(["zstdcat", str(sciezka)], stdout=subprocess.PIPE)
    for bajty in proc.stdout:
        if bajty.strip():
            yield json.loads(bajty)
    proc.wait()


def wiersze_jsonl(sciezka: Path):
    with Path(sciezka).open(encoding="utf-8") as f:
        for linia in f:
            if linia.strip():
                yield json.loads(linia)


# ────────────────────────────── rozwiązywanie ───────────────────────────────

class Rozwiazywacz:
    """`akt_skrot` → ELI głowy łańcucha, z zapisem, którą drogą poszło."""

    def __init__(self) -> None:
        self.akt: dict[str, dict] = {}
        self.glowa: dict[str, str] = {}
        self.skrot_eli: dict[str, str] = {}
        self.zrodlo: dict[str, str] = {}
        self.w_mocy_po_nazwie: dict[str, str] = {}
        self.poprawki: dict[str, tuple[str, str]] = {}
        self.poprawka_v3: dict[str, str] = {}

    @classmethod
    def wczytaj(cls) -> Rozwiazywacz:
        self = cls()
        po_nazwie: dict[str, list[str]] = collections.defaultdict(list)
        for r in wiersze_jsonl(WYKAZ):
            eli = r.get("eli")
            if not eli:
                continue
            self.akt[eli] = r
            self.glowa[eli] = eli
            for poz in r.get("pozycje_lancucha") or []:
                adres = poz.get("eli")
                if adres:
                    self.glowa.setdefault(adres, eli)
            tytul = (r.get("tytul") or "").strip()
            if tytul and r.get("w_mocy"):
                for postac in {norm_wersaliki(tytul),
                               norm_wersaliki(nazwa_aktu(tytul, r.get("typ") or ""))}:
                    if postac:
                        po_nazwie[postac].append(eli)
        # jednoznaczne tylko wtedy, gdy w mocy jest dokładnie jeden akt tej nazwy
        self.w_mocy_po_nazwie = {k: v[0] for k, v in po_nazwie.items() if len(v) == 1}
        self.skrot_eli = json.loads((W / "skrot-eli.json").read_text(encoding="utf-8"))
        if AKTY_ZRODLO.exists():
            for r in wiersze_zst(AKTY_ZRODLO):
                s, e = r.get("skrot"), r.get("eli")
                if s and e:
                    self.zrodlo[s] = e
        if AKTY_ALIASY.exists():
            for r in wiersze_zst(AKTY_ALIASY):
                a, s = r.get("alias"), r.get("skrot")
                if a and s and a not in self.zrodlo and s in self.zrodlo:
                    self.zrodlo[a] = self.zrodlo[s]
        if POPRAWKA_SKROTOW.exists():
            for r in wiersze_jsonl(POPRAWKA_SKROTOW):
                s, e = r.get("skrot"), r.get("eli")
                if s and e:
                    self.poprawka_v3[s] = e
        return self

    def rozwiaz(self, skrot: str) -> tuple[str | None, str]:
        """(eli głowy, droga). Droga: poprawka-v3 | skrot-eli | akty-zrodlo |
        adres-wprost | poprawka-w-mocy | brak.

        `poprawka-v3` to warstwa nad `akty_zrodlo` z reguły dobierającej akt po
        treści i czasie (`baza/segmentacja/rozwiazywanie_skrotow_v3.py`). Stoi
        pierwsza, bo jest szersza od `popraw_imiennika` niżej: rozstrzyga także
        wtedy, gdy w mocy jest więcej niż jeden akt o tej nazwie (`PRAWO-BANKOWE`)
        i gdy skrót nie jest wersalikową postacią nazwy (`KKW`, `PrTel`).
        """
        if not skrot:
            return None, "brak"
        if skrot in self.poprawka_v3:
            return self.poprawka_v3[skrot], "poprawka-v3"
        for droga, kandydat in (
            ("skrot-eli", self.skrot_eli.get(skrot)),
            ("akty-zrodlo", self.zrodlo.get(skrot)),
            ("adres-wprost", skrot if skrot.startswith(("DU/", "MP/")) else None),
        ):
            if not kandydat:
                continue
            glowa = self.glowa.get(kandydat)
            if glowa:
                return self.popraw_imiennika(skrot, glowa, droga)
        return None, "brak"

    def popraw_imiennika(self, skrot: str, eli: str, droga: str) -> tuple[str, str]:
        """Skrót wersalikowy wskazujący uchylonego imiennika → akt w mocy.

        `akty_zrodlo` odwzorowuje `ORDYNACJA-PODATKOWA` na `DU/1934/346`
        (Ordynacja Podatkowa z 1934 r.), a jednostki pod tym skrótem to
        art. 14b, 119a i 306a — czyli Ordynacja podatkowa z 1997 r.
        (`DU/1997/926`). Poprawka rusza tylko wtedy, gdy wskazany akt **nie
        jest w mocy**, skrót jest wersalikową postacią nazwy, a w rejestrze
        stoi **dokładnie jeden** akt w mocy o tej nazwie.
        """
        if self.akt[eli].get("w_mocy"):
            return eli, droga
        if skrot.startswith(("DU/", "MP/")) or skrot != norm_wersaliki(skrot):
            return eli, droga
        w_mocy = self.w_mocy_po_nazwie.get(skrot)
        if not w_mocy or w_mocy == eli:
            return eli, droga
        self.poprawki[skrot] = (eli, w_mocy)
        return w_mocy, "poprawka-w-mocy"

    def rozwiaz_v1(self, skrot: str) -> str | None:
        """Dokładnie to, co robił `buduj_etykiety.py` — do pomiaru „przed”."""
        return skrot if skrot.startswith("DU/") else self.skrot_eli.get(skrot)


# ─────────────────────────────── budowanie ──────────────────────────────────

def buduj_akty(r: Rozwiazywacz) -> dict:
    """lex_akty: pełny tytuł w całości (decyzja 38) + nazwa potoczna i głowa."""
    st = {"aktow": 0, "z_nazwa_potoczna": 0, "ogniwo_tekstu_jednolitego": 0}
    with (W / "etykiety-akty-v2.jsonl").open("w", encoding="utf-8") as wa:
        for rek in wiersze_jsonl(WYKAZ):
            eli = rek.get("eli")
            tytul = (rek.get("tytul") or "").strip()
            if not (eli and tytul):
                continue
            typ = rek.get("typ") or "?"
            potoczna = nazwa_aktu(tytul, typ)
            czy_potoczna = bool(potoczna) and potoczna != tytul.rstrip(".")
            lancuch = [p.get("eli") for p in (rek.get("pozycje_lancucha") or []) if p.get("eli")]
            if len(lancuch) > 1:
                st["ogniwo_tekstu_jednolitego"] += 1
            st["aktow"] += 1
            st["z_nazwa_potoczna"] += int(czy_potoczna)
            wa.write(json.dumps({
                "eli": eli, "typ": rek.get("typ"), "rok": rek.get("rok"),
                "publikator": rek.get("publikator"),
                "w_mocy": bool(rek.get("w_mocy")), "etykieta": tytul,
                "nazwa_potoczna": potoczna if czy_potoczna else None,
                "ogniw_lancucha": len(lancuch),
                "znakow": len(tytul),
            }, ensure_ascii=False) + "\n")
    return st


def buduj_przepisy(r: Rozwiazywacz) -> dict:
    st = collections.Counter()
    drogi = collections.Counter()
    kolejka = collections.Counter()
    zebrane: list[dict] = []
    # „przed”: ta sama pętla, logika v1 — żeby porównanie szło na tym samym wejściu
    v1_wydane = 0
    v1_nazwy: set[str] = set()
    v2_nazwy: set[str] = set()

    for plik in sorted(glob.glob(ARTYKULY)):
        for rek in wiersze_zst(plik):
            skrot = rek.get("akt_skrot") or ""
            tytul_j = (rek.get("tytul") or "").strip()
            st["wierszy"] += 1
            if not tytul_j:
                st["bez_tytulu"] += 1
                continue
            st["z_tytulem_jednostki"] += 1
            tekst = rek.get("tekst") or ""

            # ── wariant v1, tylko do policzenia pokrycia „przed” ──
            eli1 = r.rozwiaz_v1(skrot)
            a1 = r.akt.get(eli1) if eli1 else None
            typ1 = (a1 or {}).get("typ") or "?"
            tyt1 = ((a1 or {}).get("tytul") or "").strip()
            if not (RXZM.search(tyt1) or RXTRESC_ZM.search(tekst) or RXWEJSCIE.search(tekst[:400])):
                if typ1 == "?" or typ1 in NORM:
                    n1 = nazwa_aktu(tyt1, typ1)
                    if n1:
                        v1_wydane += 1
                        v1_nazwy.add(n1)

            # ── wariant v2 ──
            eli, droga = r.rozwiaz(skrot)
            if not eli:
                st["bez_aktu"] += 1
                kolejka[skrot] += 1
                continue
            akt = r.akt[eli]
            typ = akt.get("typ") or "?"
            tytul_a = (akt.get("tytul") or "").strip()
            if RXZM.search(tytul_a) or RXTRESC_ZM.search(tekst) or RXWEJSCIE.search(tekst[:400]):
                st["nowelizacyjne"] += 1
                continue
            if typ not in NORM:
                st["nienormatywne"] += 1
                continue
            nazwa = nazwa_aktu(tytul_a, typ)
            if not nazwa:
                st["bez_nazwy_aktu"] += 1
                continue
            # decyzja 38: nazwy aktu się nie tnie
            etykieta = f"{czlon1(rek.get('oznaczenie'), rek.get('numer'), skrot)} · {nazwa} · {skroc(tytul_j)}"
            drogi[droga] += 1
            v2_nazwy.add(nazwa)
            zebrane.append({
                "id": rek.get("id"), "akt": skrot, "eli": eli,
                "oznaczenie": rek.get("oznaczenie"), "numer_kanon": rek.get("numer_kanon"),
                "uchylony": rek.get("uchylony"), "etykieta": etykieta,
                "znakow": len(etykieta), "nazwa_aktu": nazwa, "droga_nazwy": droga,
            })

    st["przepisy_przed_dedup"] = len(zebrane)

    # dedup: ta sama etykieta = ten sam przepis pod dwoma zapisami skrótu
    grupy: dict[str, list[dict]] = {}
    for w in zebrane:
        grupy.setdefault(w["etykieta"].lower(), []).append(w)
    zostaw, usun = [], 0
    for wpisy in grupy.values():
        wpisy.sort(key=lambda x: (len(x.get("akt") or ""), x["id"] if x["id"] is not None else 0))
        zostaw.append(wpisy[0])
        usun += len(wpisy) - 1
    zostaw.sort(key=lambda x: x["id"] if x["id"] is not None else 0)
    with (W / "etykiety-przepisy-v2.jsonl").open("w", encoding="utf-8") as wp:
        for w in zostaw:
            wp.write(json.dumps(w, ensure_ascii=False) + "\n")

    with (W / "kolejka-etykiety-v2.jsonl").open("w", encoding="utf-8") as wk:
        for skrot, ile in kolejka.most_common():
            wk.write(json.dumps({"akt_skrot": skrot, "jednostek": ile,
                                 "powod": "skrot-bez-aktu-w-rejestrze"}, ensure_ascii=False) + "\n")

    dl = [w["znakow"] for w in zostaw]
    dl.sort()
    return {
        **{k: int(v) for k, v in st.items()},
        "przepisy_po_dedup": len(zostaw),
        "usuniete_duble": usun,
        "drogi_nazwy": dict(drogi),
        "roznych_nazw_aktu": len(v2_nazwy),
        "skrotow_bez_aktu": len(kolejka),
        "znakow_mediana": dl[len(dl) // 2] if dl else 0,
        "znakow_max": dl[-1] if dl else 0,
        "znakow_srednia": round(sum(dl) / len(dl), 1) if dl else 0,
        "_v1_wydane": v1_wydane,
        "_v1_roznych_nazw": len(v1_nazwy),
    }


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--tylko-akty", action="store_true")
    args = p.parse_args()

    r = Rozwiazywacz.wczytaj()
    metryka: dict = {
        "rozwiazywacz": {
            "skrot_eli": len(r.skrot_eli),
            "akty_zrodlo_i_aliasy": len(r.zrodlo),
            "aktow_w_rejestrze": len(r.akt),
            "kluczy_mapy_glow": len(r.glowa),
            "adresow_lancucha_spoza_rejestru": len(r.glowa) - len(r.akt),
        },
        "akty": buduj_akty(r),
    }
    if not args.tylko_akty:
        metryka["przepisy"] = buduj_przepisy(r)
        metryka["poprawki_imiennika"] = {
            "skrotow": len(r.poprawki),
            "wykaz": [{"akt_skrot": s, "z_uchylonego": a, "na_w_mocy": b,
                       "nazwa": (r.akt[b].get("tytul") or "")[:120]}
                      for s, (a, b) in sorted(r.poprawki.items())],
        }
    (W / "METRYKA-etykiety-v2.json").write_text(
        json.dumps(metryka, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(metryka, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
