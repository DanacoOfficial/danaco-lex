#!/usr/bin/env python3
"""Rozwiązywanie `akt_skrot` → ELI po **treści i czasie**, nie po samej nazwie (v3).

Po co
-----
Tablica `akty_zrodlo` (42 969 par `skrot → eli`) odwzorowuje część skrótów na
**akty-imienniki ze złych lat**: `ORDYNACJA-PODATKOWA` na Ordynację Podatkową
z **1934 r.** (`DU/1934/346`), `PRAWO-BANKOWE` na Prawo bankowe z **1975 r.**
(`DU/1975/108`), `KKW` na Kodeks karny wykonawczy z **1969 r.** (`DU/1969/98`).
Jednostki pod tymi skrótami pochodzą z aktów nowszych — art. 14b, 119a i 306a
Ordynacji z 1997 r., art. 4a Prawa bankowego z 1997 r. (mówi o Komisji Nadzoru
Finansowego, powołanej w 2006 r.).

Wąska reguła z `buduj_etykiety_v2.py::popraw_imiennika` łapała tylko część
przypadków, bo wymagała naraz trzech rzeczy: akt nie w mocy, skrót w postaci
wersalikowej nazwy i **dokładnie jeden** akt w mocy o tej nazwie. Odpadały przez
to: `PRAWO-BANKOWE` (rejestr trzyma jako obowiązujące i `DU/1989/21`,
i `DU/1997/939`) oraz wszystkie skróty kodowe w rodzaju `KKW`, `PrTel`, `UDzUb`,
które nie są wersalikową postacią nazwy.

Reguła v3
---------
Wybór aktu opiera się na trzech przesłankach, w tej kolejności:

1. **Pokrycie zbioru numerów jednostek.** Zbiór numerów artykułów (albo
   paragrafów) jednostek stojących pod skrótem musi się mieścić w akcie.
   Inwentarz jednostek kandydata bierzemy z **jego własnego tekstu**
   (`akty.akt_tekst`, nagłówki `Art. N.` / `§ N.` na początku wiersza) — źródła
   niezależnego od `akty_zrodlo`, więc rozumowanie nie jest okrężne.
2. **Czas.** Okno czasu jednostek skrótu (`akty_wersje`: `wersja_od`…`wersja_do`)
   musi zachodzić na okres obowiązywania kandydata
   (`wejscie_w_zycie`…`data_uchylenia`). Kandydat sprzeczny czasowo odpada.
3. **Remis.** Gdy pokrycia są równe w granicach marginesu — wygrywa akt
   **nieuchylony**, a przy dalszym remisie **nowszy** (po `data_aktu`).

Reguła działa również wtedy, gdy rejestr trzyma **więcej niż jeden** akt w mocy
o tej samej nazwie: pokrycie rozstrzyga między nimi po treści, nie po liczności.

Czego reguła NIE rusza
----------------------
- skrótów będących **adresem publikacyjnym** (`DU/2024/1568`, `DU2026.519`) —
  te kotwiczy łańcuch tożsamości aktu z wykazu i są wiarygodne;
- przypadków bez dowodu: gdy żaden kandydat nie wyprzedza aktu bazowego
  o `MARGINES` pokrycia, zostaje akt bazowy.

Warstwa poprawki
----------------
Moduł **nie zmienia `akty_zrodlo`**. Czyta plik poprawek (JSONL,
`baza/dane-posrednie/skroty-v3/poprawka-skrotow.jsonl`) i nakłada go na rozwiązanie
bazowe. Plik poprawek wytwarza `baza/segmentacja/napraw_imienniki_skrotow.py`.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
ZRODLA = KORZEN / "zrodla_biblioteka"
WYKAZ = ZRODLA / "akty-prawne" / "wykaz" / "akty-wykaz.jsonl"
AKTY = ZRODLA / "akty-prawne" / "wykaz" / "akty"
AKTY_ZRODLO = AKTY / "akty_zrodlo.0001.jsonl.zst"
AKTY_ALIASY = AKTY / "akty_aliasy.0001.jsonl.zst"
AKTY_WERSJE = AKTY / "akty_wersje.0001.jsonl.zst"
SKROT_ELI = ZRODLA / "wyciag" / "wektory" / "skrot-eli.json"
POPRAWKA = KORZEN / "baza" / "dane-posrednie" / "skroty-v3" / "poprawka-skrotow.jsonl"

NORM = {"Ustawa", "Rozporządzenie", "Dekret", "Kodeks"}

# Progi reguły. Dobrane tak, żeby zmiana wymagała wyraźnego dowodu z treści.
PROG_POKRYCIA = 0.50   # zwycięzca musi mieć w swoim tekście co najmniej tyle jednostek skrótu
MARGINES = 0.15        # i wyprzedzać akt bazowy co najmniej o tyle
MIN_NUMEROW = 3        # poniżej tylu numerów pokrycie jest zbyt przypadkowe
MIN_ROZNIC = 3         # tyle numerów musi kandydatów różnić, żeby liczyć pokrycie rozróżniające
TOLERANCJA_REMISU = 0.05  # o tyle wolno być gorszym, żeby to jeszcze był remis
MIESIACE = {m: i + 1 for i, m in enumerate(
    ["STYCZNIA", "LUTEGO", "MARCA", "KWIETNIA", "MAJA", "CZERWCA", "LIPCA",
     "SIERPNIA", "WRZESNIA", "PAZDZIERNIKA", "LISTOPADA", "GRUDNIA"])}
# Skrót bywa całą wersalikową nazwą wraz z datą: `USTAWA-Z-DNIA-29-STYCZNIA-2004-R-…`.
# Data w nazwie jest wiążąca — akt o innej dacie nie jest tym aktem.
RX_DATA_W_SKROCIE = re.compile(r"Z-DNIA-(\d{1,2})-([A-Z]+)-(\d{4})")

RXFORMULA = re.compile(
    r"^(?:Ustawa|Rozporządzenie|Dekret|Obwieszczenie|Uchwała|Zarządzenie|Postanowienie)"
    r"(?:\s+[^,]{0,80}?)?\s+z\s+dnia\s+\d{1,2}\s+\w+\s+\d{4}\s*r\.\s*[-–—]?\s*",
    re.IGNORECASE,
)
RXZM = re.compile(r"\bo\s+zmianie\b|zmieniaj[ąa]c", re.IGNORECASE)
RX_NOWELIZACJA = re.compile(
    r"o\s+zmianie\s+(?:ustawy|rozporządzenia|dekretu)\s*[-–—]?\s*(?P<nazwa>[^,;]+?)"
    r"(?=\s+oraz\b|\s+i\s+niektórych\b|\s*[,;]|$)",
    re.IGNORECASE,
)
RE_ADRES_SKROTU = re.compile(r"^(DU|MP)[/ .]?\d{4}[./]\d+[A-Za-z]*$")
RE_OZNACZENIE = re.compile(r"^\s*(art|§|ust|pkt)\.?\s*([0-9]+[a-zA-Z0-9]*)", re.IGNORECASE)

DALEKA_PRZYSZLOSC = dt.date(2999, 12, 31)
DALEKA_PRZESZLOSC = dt.date(1, 1, 1)


# ─────────────────────────────── pomocnicze ─────────────────────────────────


def nazwa_aktu(tytul: str, typ: str = "") -> str:
    """Tytuł bez formuły identyfikacyjnej — to, czym akt się nazywa."""
    bez = RXFORMULA.sub("", tytul or "").strip().rstrip(".").strip()
    if bez.lower().startswith("w sprawie"):
        bez = bez[len("w sprawie"):].strip()
    if bez.lower().startswith("o ") and typ:
        bez = f"{typ.lower()} {bez}"
    return bez or (tytul or "").rstrip(".")


def norm_wersaliki(tekst: str) -> str:
    for a, z in zip("ąćęłńóśżźĄĆĘŁŃÓŚŻŹ", "acelnoszzACELNOSZZ"):
        tekst = tekst.replace(a, z)
    return re.sub(r"[^A-Z0-9]+", "-", tekst.upper()).strip("-")


def data(tekst: str | None) -> dt.date | None:
    if not tekst:
        return None
    try:
        return dt.date.fromisoformat(tekst[:10])
    except ValueError:
        return None


def wiersze_jsonl(sciezka: Path):
    sciezka = Path(sciezka)
    if str(sciezka).endswith(".zst"):
        proc = subprocess.Popen(["zstd", "-dcq", str(sciezka)],
                                stdout=subprocess.PIPE, bufsize=1 << 22)
        strumien, zamknij = proc.stdout, lambda: (proc.stdout.close(), proc.wait())
    else:
        f = sciezka.open("rb")
        strumien, zamknij = f, f.close
    try:
        for surowy in strumien:
            surowy = surowy.strip()
            if surowy:
                yield json.loads(surowy.decode("utf-8", "replace"))
    finally:
        zamknij()


def rozbierz_oznaczenie(oznaczenie: str | None, numer: str | None) -> tuple[str, str] | None:
    """`§ 1 RPSW` → ('par', '1'); `art. 14b KC` → ('art', '14b')."""
    dop = RE_OZNACZENIE.match(oznaczenie or "")
    if dop:
        rodzaj = dop.group(1).lower().rstrip(".")
        return ("par" if rodzaj == "§" else "art" if rodzaj == "art" else rodzaj), dop.group(2).lower()
    n = (numer or "").strip().lower()
    return ("art", n) if n else None


# ─────────────────────────────── struktury ──────────────────────────────────


@dataclass
class Kandydat:
    eli: str
    tytul: str
    rok: int | None
    w_mocy: bool
    data_aktu: dt.date | None
    od: dt.date | None
    do: dt.date | None
    ma_tekst: bool = False
    pokrycie: float | None = None
    trafionych: int = 0
    czas_ok: bool | None = None


@dataclass
class Decyzja:
    skrot: str
    eli_bazowy: str
    eli: str
    droga: str
    zmiana: bool
    powod: str
    przeslanki: dict = field(default_factory=dict)


# ─────────────────────────────── rozwiązywacz ───────────────────────────────


class RozwiazywaczV3:
    """`akt_skrot` → ELI głowy łańcucha, z warstwą poprawki nad `akty_zrodlo`."""

    def __init__(self) -> None:
        self.akt: dict[str, dict] = {}
        self.glowa: dict[str, str] = {}
        self.skrot_eli: dict[str, str] = {}
        self.zrodlo: dict[str, str] = {}
        self.po_nazwie: dict[str, list[str]] = {}
        self.okno_wersji: dict[str, tuple[dt.date | None, dt.date | None]] = {}
        self.poprawka: dict[str, str] = {}

    # — wczytanie —

    @classmethod
    def wczytaj(cls, z_poprawka: bool = True) -> RozwiazywaczV3:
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
            if tytul:
                for postac in self._nazwy_aktu(r):
                    po_nazwie[postac].append(eli)
        self.po_nazwie = dict(po_nazwie)

        if SKROT_ELI.exists():
            self.skrot_eli = json.loads(SKROT_ELI.read_text(encoding="utf-8"))
        for r in wiersze_jsonl(AKTY_ZRODLO):
            s, e = r.get("skrot"), r.get("eli")
            if s and e:
                self.zrodlo[s] = e
        if AKTY_ALIASY.exists():
            for r in wiersze_jsonl(AKTY_ALIASY):
                a, s = r.get("alias"), r.get("skrot")
                if a and s and a not in self.zrodlo and s in self.zrodlo:
                    self.zrodlo[a] = self.zrodlo[s]
        if AKTY_WERSJE.exists():
            zakresy: dict[str, list[tuple[dt.date | None, dt.date | None]]] = collections.defaultdict(list)
            for r in wiersze_jsonl(AKTY_WERSJE):
                for klucz in (r.get("skrot"), r.get("akt_skrot_wersji")):
                    if klucz:
                        zakresy[klucz].append((data(r.get("wersja_od")), data(r.get("wersja_do"))))
            for klucz, lista in zakresy.items():
                od = min((a for a, _ in lista if a), default=None)
                do_ = None if any(b is None for _, b in lista) else max(b for _, b in lista if b)
                self.okno_wersji[klucz] = (od, do_)
        if z_poprawka and POPRAWKA.exists():
            for r in wiersze_jsonl(POPRAWKA):
                s, e = r.get("skrot"), r.get("eli")
                if s and e:
                    self.poprawka[s] = e
        return self

    @staticmethod
    def _nazwy_aktu(rekord: dict) -> set[str]:
        tytul = (rekord.get("tytul") or "").strip()
        typ = rekord.get("typ") or ""
        return {p for p in (norm_wersaliki(tytul), norm_wersaliki(nazwa_aktu(tytul, typ))) if p}

    # — rozwiązanie —

    def rozwiaz_bazowo(self, skrot: str) -> tuple[str | None, str]:
        """Rozwiązanie sprzed poprawki: `skrot-eli` → `akty_zrodlo` → adres wprost."""
        if not skrot:
            return None, "brak"
        for droga, kandydat in (
            ("skrot-eli", self.skrot_eli.get(skrot)),
            ("akty-zrodlo", self.zrodlo.get(skrot)),
            ("adres-wprost", skrot if skrot.startswith(("DU/", "MP/")) else None),
        ):
            if not kandydat:
                continue
            glowa = self.glowa.get(kandydat)
            if glowa:
                return glowa, droga
        return None, "brak"

    def rozwiaz(self, skrot: str) -> tuple[str | None, str]:
        """Rozwiązanie po nałożeniu warstwy poprawki (to woła reszta kodu)."""
        poprawiony = self.poprawka.get(skrot)
        if poprawiony:
            return poprawiony, "poprawka-v3"
        return self.rozwiaz_bazowo(skrot)

    # — kandydaci —

    def czy_adres(self, skrot: str) -> bool:
        return bool(RE_ADRES_SKROTU.match(skrot or ""))

    def kandydaci(self, skrot: str, eli: str) -> list[str]:
        """Akty, które mogą kryć się pod tym skrótem: imiennicy aktu bazowego."""
        rekord = self.akt[eli]
        nazwy = set(self._nazwy_aktu(rekord))
        if skrot and skrot == norm_wersaliki(skrot) and not self.czy_adres(skrot):
            nazwy.add(skrot)
        tytul = (rekord.get("tytul") or "").strip()
        if RXZM.search(tytul):
            # akt bazowy jest nowelizacją — kandydatem jest akt nowelizowany
            dop = RX_NOWELIZACJA.search(tytul)
            if dop:
                nazwy.add(norm_wersaliki(dop.group("nazwa").strip(" -–—.")))
        kandydaci = {eli}
        for nazwa in nazwy:
            for k in self.po_nazwie.get(nazwa, ()):
                if (self.akt[k].get("typ") or "?") in NORM or k == eli:
                    kandydaci.add(k)
        return sorted(kandydaci)

    # — ocena —

    def okno(self, skrot: str) -> tuple[dt.date | None, dt.date | None]:
        return self.okno_wersji.get(skrot, (None, None))

    def opisz(self, eli: str) -> Kandydat:
        r = self.akt[eli]
        return Kandydat(
            eli=eli, tytul=(r.get("tytul") or "").strip(), rok=r.get("rok"),
            w_mocy=bool(r.get("w_mocy")), data_aktu=data(r.get("data_aktu")),
            od=data(r.get("wejscie_w_zycie")) or data(r.get("wazny_od")) or data(r.get("data_aktu")),
            do=data(r.get("data_uchylenia")),
        )

    @staticmethod
    def _czas_zgodny(k: Kandydat, od: dt.date | None, do_: dt.date | None) -> bool | None:
        """Czy okres obowiązywania aktu zachodzi na okno czasu jednostek skrótu."""
        if od is None and do_ is None:
            return None
        akt_od = k.od or DALEKA_PRZESZLOSC
        akt_do = k.do or DALEKA_PRZYSZLOSC
        jed_od = od or DALEKA_PRZESZLOSC
        jed_do = do_ or DALEKA_PRZYSZLOSC
        return akt_od <= jed_do and jed_od <= akt_do

    @staticmethod
    def data_z_skrotu(skrot: str) -> dt.date | None:
        """`USTAWA-Z-DNIA-29-STYCZNIA-2004-R-…` → 2004-01-29. Inaczej None."""
        dop = RX_DATA_W_SKROCIE.search(skrot or "")
        if not dop:
            return None
        miesiac = MIESIACE.get(dop.group(2))
        if not miesiac:
            return None
        try:
            return dt.date(int(dop.group(3)), miesiac, int(dop.group(1)))
        except ValueError:
            return None

    def ocen(self, skrot: str, numery_art: set[str], numery_par: set[str],
             inwentarz: dict[str, tuple[set[str], set[str]]]) -> Decyzja:
        """Wybór aktu dla skrótu. `inwentarz`: eli → (artykuły, paragrafy) z tekstu aktu."""
        eli_bazowy, droga = self.rozwiaz_bazowo(skrot)
        if not eli_bazowy:
            return Decyzja(skrot, "", "", "brak", False, "brak-rozwiazania")
        if self.czy_adres(skrot):
            return Decyzja(skrot, eli_bazowy, eli_bazowy, droga, False, "adres-publikacyjny")

        szukane = numery_art if len(numery_art) >= MIN_NUMEROW else numery_par
        rodzaj = "art" if szukane is numery_art else "par"
        od, do_ = self.okno(skrot)
        data_nazwy = self.data_z_skrotu(skrot)

        oceny: list[Kandydat] = []
        for e in self.kandydaci(skrot, eli_bazowy):
            k = self.opisz(e)
            inw = inwentarz.get(e)
            k.ma_tekst = inw is not None
            if inw is not None and szukane:
                zbior = inw[0] if rodzaj == "art" else inw[1]
                k.trafionych = len(szukane & zbior)
                k.pokrycie = k.trafionych / len(szukane)
            k.czas_ok = self._czas_zgodny(k, od, do_)
            oceny.append(k)

        po_eli = {k.eli: k for k in oceny}
        baza = po_eli[eli_bazowy]

        # Pokrycie **rozróżniające**: numery obecne u każdego kandydata z tekstem nie
        # niosą żadnego sygnału (art. 1–10 stoją w niemal każdej ustawie). Liczymy
        # tylko te, którymi kandydaci się różnią.
        z_tekstem = [k for k in oceny if k.ma_tekst]
        rozrozniajace: set[str] = set()
        if len(z_tekstem) >= 2 and szukane:
            i = 0 if rodzaj == "art" else 1
            wspolne = set.intersection(*(inwentarz[k.eli][i] for k in z_tekstem))
            rozrozniajace = szukane - wspolne
        uzyj_rozn = len(rozrozniajace) >= MIN_ROZNIC

        def miara(k: Kandydat) -> float:
            if not uzyj_rozn:
                return k.pokrycie or 0.0
            if not k.ma_tekst:
                return 0.0
            i = 0 if rodzaj == "art" else 1
            return len(rozrozniajace & inwentarz[k.eli][i]) / len(rozrozniajace)

        przeslanki = {
            "numerow": len(szukane), "rodzaj_numerow": rodzaj,
            "numerow_rozrozniajacych": len(rozrozniajace) if uzyj_rozn else 0,
            "okno_jednostek": [str(od) if od else None, str(do_) if do_ else None],
            "data_z_nazwy_skrotu": str(data_nazwy) if data_nazwy else None,
            "kandydaci": [
                {"eli": k.eli, "rok": k.rok, "w_mocy": k.w_mocy, "ma_tekst": k.ma_tekst,
                 "pokrycie": None if k.pokrycie is None else round(k.pokrycie, 3),
                 "miara": round(miara(k), 3), "trafionych": k.trafionych,
                 "czas_ok": k.czas_ok, "tytul": k.tytul[:100]}
                for k in sorted(oceny, key=lambda x: -miara(x))
            ],
        }

        def bez_zmian(powod: str) -> Decyzja:
            return Decyzja(skrot, eli_bazowy, eli_bazowy, droga, False, powod, przeslanki)

        def zmien(zwyciezca: Kandydat, powod: str) -> Decyzja:
            if not baza.w_mocy and zwyciezca.w_mocy:
                powod += "+w-mocy"
            if baza.czas_ok is False and zwyciezca.czas_ok:
                powod += "+czas"
            return Decyzja(skrot, eli_bazowy, zwyciezca.eli, droga, True, powod, przeslanki)

        if len(oceny) == 1:
            return bez_zmian("jedyny-kandydat")
        if not szukane:
            return bez_zmian("brak-numerow-jednostek")

        # 1) przesłanka czasu — kandydat sprzeczny z oknem jednostek odpada;
        #    data zapisana w samej nazwie skrótu jest wiążąca.
        dopuszczalni = [k for k in oceny if k.czas_ok is not False]
        if data_nazwy:
            zgodni = [k for k in dopuszczalni if k.data_aktu == data_nazwy]
            if zgodni:
                dopuszczalni = zgodni
        if not dopuszczalni:
            dopuszczalni = oceny

        # 2) przesłanka pokrycia zbioru numerów jednostek
        najlepsze = max(miara(k) for k in dopuszczalni)
        czolo = [k for k in dopuszczalni if miara(k) >= najlepsze - 1e-9]
        # 3) remis rozstrzyga akt nieuchylony, a dalej nowszy
        czolo.sort(key=lambda k: (not k.w_mocy, -(k.data_aktu or DALEKA_PRZESZLOSC).toordinal()))
        zwyciezca = czolo[0]
        baza_miara = miara(baza)
        przewaga = najlepsze - baza_miara
        przeslanki["przewaga"] = round(przewaga, 3)

        dowod_z_tresci = (zwyciezca.eli != eli_bazowy
                          and (zwyciezca.pokrycie or 0.0) >= PROG_POKRYCIA
                          and przewaga >= MARGINES)
        # Zejście na akt uchylony wymaga uczciwego porównania (akt bazowy też
        # z tekstem) i dwukrotnego marginesu.
        wolno = zwyciezca.w_mocy or (baza.ma_tekst and przewaga >= 2 * MARGINES)
        if dowod_z_tresci and wolno:
            return zmien(zwyciezca, "pokrycie-artykulow" if rodzaj == "art"
                         else "pokrycie-paragrafow")

        # 4) brak rozstrzygnięcia z treści, a akt bazowy jest uchylony: remis
        #    rozstrzygamy na korzyść aktu nieuchylonego i nowszego.
        if not baza.w_mocy:
            w_mocy = [k for k in dopuszczalni
                      if k.w_mocy and k.eli != eli_bazowy and miara(k) >= baza_miara - TOLERANCJA_REMISU]
            if w_mocy:
                w_mocy.sort(key=lambda k: (-miara(k), -(k.data_aktu or DALEKA_PRZESZLOSC).toordinal()))
                naj = max(miara(k) for k in w_mocy)
                rowni = [k for k in w_mocy if miara(k) >= naj - TOLERANCJA_REMISU]
                rowni.sort(key=lambda k: -(k.data_aktu or DALEKA_PRZESZLOSC).toordinal())
                return zmien(rowni[0], "remis-akt-w-mocy-nowszy")
        return bez_zmian("baza-najlepsza" if zwyciezca.eli == eli_bazowy else "brak-dowodu")


# ─────────────────────────── inwentarz z tekstu aktu ────────────────────────

RE_ART_NAGLOWEK = re.compile(r"(?:^|\n)[ \t]*Art\.[ \t]*([0-9]+[a-zA-Z]*)")
RE_PAR_NAGLOWEK = re.compile(r"(?:^|\n)[ \t]*§[ \t]*([0-9]+[a-zA-Z]*)")


def inwentarz_z_tekstu(tekst: str) -> tuple[set[str], set[str]]:
    return ({m.lower() for m in RE_ART_NAGLOWEK.findall(tekst or "")},
            {m.lower() for m in RE_PAR_NAGLOWEK.findall(tekst or "")})
