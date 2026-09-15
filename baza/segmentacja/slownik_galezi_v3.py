#!/usr/bin/env python3
"""Slownik galezi v3 — dokonczenie po kontroli taksonomii v2 (N5, 15.09).

Co bylo zle w v2 i w pierwszym podejsciu v3
-------------------------------------------
Taksonomia v2 jest dobra jako TAKSONOMIA, ale nie jako slownik wykonawczy: 57 z 465 kodow
repertorium i ZADNEJ mapy organ->galaz, choc organ niesie 62 % sygnalu. Pierwsze podejscie v3
czytalo kod z pola `kod_repertorium` i dalo ZERO przypisan, bo to pole jest puste w 311 006
z 381 782 rekordow bez galezi.

Co robi ta wersja
-----------------
1. Kod repertorium PARSUJE Z SYGNATURY (`sygnatura_norm`, zapasowo `sygnatura`, zapasowo pole
   `kod_repertorium`). `sygnatura_norm` jest zapisana wersalikami, wiec kod normalizujemy do
   wersalikow — inaczej „ACa" i „ACA" bylyby dwoma kluczami.
2. Uczy mapy z 2,49 mln rekordow JUZ przypisanych w wykazie v4 — trzy klucze o malejacej
   szczegolowosci: (organ, kod) -> galaz, kod -> galaz, organ -> galaz.
3. Stosuje mapy do rekordow bez galezi. Zachowuje wielokrotnosc: galaz wiodaca + poboczne,
   pewnosc, zrodlo przypisania.
4. Kontroluje sie sam: 10 % rekordow przypisanych (danaco_id % 10 == 7) jest wylaczone z nauki
   i sluzy za probe kontrolna — trafnosc map liczona na materiale, ktorego nie widzialy.

Progi (polecenie): udzial >= 0,60 uzywalne, >= 0,90 pewne, minimum 20 probek na klucz.

Wejscie:  zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl  (2 871 304 wiersze)
Wyjscie (NOWE pliki, nic nie nadpisuja cudzej pracy):
  zrodla/03-orzecznictwo/pomocnicze/slownik-galezi-v3.json      — mapy + metryki + kontrola
  zrodla/03-orzecznictwo/pomocnicze/orzeczenia-galezie-v3.jsonl — wiersz na KAZDY rekord z luki
                                                                  (przypisany albo z powodem braku)
Tylko czyta v4. Nie dotyka baza/, bazy/, uslugi/.
"""
import os
import re
import sys
import time
from collections import Counter, defaultdict

import orjson

KORZEN = "/danaco/projekty/danaco-lex"
V4 = f"{KORZEN}/zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl"
POM = f"{KORZEN}/zrodla/03-orzecznictwo/pomocnicze"
SLOWNIK = f"{POM}/slownik-galezi-v3.json"
PRZYPISANIA = f"{POM}/orzeczenia-galezie-v3.jsonl"

PROG_PEWNA = 0.90      # udzial dominujacej galezi w kluczu -> pewnosc wysoka
PROG_UZYWALNA = 0.60   # ponizej -> z tego sygnalu nie przypisujemy
MIN_PROBEK = 20        # klucz o mniejszej liczbie przykladow jest nieuzywalny
PROG_POBOCZNA = 0.10   # udzial galezi w rozkladzie klucza -> trafia do galezi pobocznych
PROG_SPORNA = 0.25     # udzial galezi drugiej w kolejnosci -> klucz oznaczony jako sporny
HOLDOUT = 7            # danaco_id % 10 == HOLDOUT -> proba kontrolna, wylaczona z nauki
PROG_RODZINY = 0.90    # udzial jednej rodziny sadow w kodzie -> kodu nie wolno przenosic dalej

# Symbol repertorium nadaje sad wedle wlasnego wykazu, wiec to samo oznaczenie znaczy co innego
# w innym pionie sadownictwa („S" w TK to skarga konstytucyjna, w sadzie powszechnym skarga na
# przewleklosc). Rodzina pozwala zarazem scalic material nowy ze starym: Portal MS oznacza organ
# zbiorczo jako „powszechny", stara baza rozbija go na SO, SR, SA i „inny".
RODZINA_ORGANU = {
    "SN": "sn",
    "TK": "tk",
    "NSA": "sady-administracyjne", "WSA": "sady-administracyjne",
    "SA": "powszechne", "SO": "powszechne", "SR": "powszechne",
    "powszechny": "powszechne", "inny": "powszechne",
    "KIO": "kio",
    "TSUE": "europejskie", "ETPCz": "europejskie",
    "interpretacja": "interpretacje",
}


def rodzina(organ):
    return RODZINA_ORGANU.get(organ)

# ---------------------------------------------------------------- parsowanie sygnatury

LITERY = "A-Za-zĄĆĘŁŃÓŚŹŻĮąćęłńóśźż"
RE_TSUE = re.compile(r"^([CTF])[-‐-―]\s?\d")
RE_TOKEN = re.compile(rf"^[{LITERY}]{{1,8}}(?:[/\-][{LITERY}]{{1,8}})?$")
# czlon sklejony z liczba — „IPPB2/415-1/10", „SA/Wa123/20", „BSA-I-4110-4/13"
RE_PRZEDROSTEK = re.compile(rf"^([{LITERY}]{{1,8}}(?:/[{LITERY}]{{1,8}})?)")
# numery wydzialow spotykane w sygnaturach — tylko te wolno odciac od zlepionego czlonu
RZYMSKIE = [
    "XXX", "XXIX", "XXVIII", "XXVII", "XXVI", "XXV", "XXIV", "XXIII", "XXII", "XXI", "XX",
    "XIX", "XVIII", "XVII", "XVI", "XV", "XIV", "XIII", "XII", "XI", "X",
    "IX", "VIII", "VII", "VI", "V", "IV", "III", "II", "I",
]
RZYMSKIE_SET = set(RZYMSKIE)


def kody_z_sygnatury(syg):
    """Zwraca (kod_calosc, kod_rozbity, powod) — oba wersalikami albo None.

    kod_calosc  — czlony literowe przed pierwszym czlonem z cyfra, sklejone, numer wydzialu odciety
                  tylko wtedy, gdy stoi osobnym czlonem („I ACa 2/13" -> ACA).
    kod_rozbity — dodatkowo odcina numer wydzialu zlepiony z kodem („IC 1563/03" -> C,
                  „IXGC 12/11" -> GC). Wariant zapasowy, bo tak samo wygladaja kody interpretacji
                  (IPPB, ILPB), ktorych rozbijac nie wolno — o wyborze rozstrzyga liczba probek.
    """
    s = (syg or "").strip().strip(":;,.()[] \t")
    if not s:
        return None, None, "brak-sygnatury"
    m = RE_TSUE.match(s)
    if m:
        return m.group(1).upper() + "-", None, None
    czlony = []
    znaleziono_liczbe = False
    for tok in s.replace("\t", " ").replace(" ", " ").split(" "):
        tok = tok.strip().strip(":;,.")
        if not tok:
            continue
        if any(ch.isdigit() for ch in tok):
            znaleziono_liczbe = True
            m = RE_PRZEDROSTEK.match(tok)   # kod sklejony z liczba, np. IPPB2/415-1/10
            if m:
                czlony.append(m.group(1))
            break
        if not RE_TOKEN.match(tok):
            return None, None, "czlon-nieczytelny"
        czlony.append(tok)
    if not znaleziono_liczbe:
        return None, None, "sygnatura-bez-czlonu-liczbowego"
    # osobny czlon bedacy numerem wydzialu odpada zawsze
    czlony = [t for t in czlony if t.upper() not in RZYMSKIE_SET]
    if not czlony:
        return None, None, "sygnatura-bez-kodu"
    calosc = "".join(czlony).upper()
    rozbity = None
    pierwszy = czlony[0].upper()
    for rz in RZYMSKIE:                      # najdluzszy pasujacy przedrostek
        if pierwszy.startswith(rz) and len(pierwszy) > len(rz):
            rozbity = (pierwszy[len(rz):] + "".join(czlony[1:])).upper()
            break
    if rozbity == calosc:
        rozbity = None
    return calosc, rozbity, None


def kandydaci_kodu(rek):
    """Kolejnosc: kod z sygnatury (calosc, rozbity), potem pole kod_repertorium."""
    syg = rek.get("sygnatura_norm") or rek.get("sygnatura") or ""
    calosc, rozbity, powod = kody_z_sygnatury(syg)
    if calosc is None and rek.get("sygnatura") and syg != rek.get("sygnatura"):
        calosc, rozbity, powod = kody_z_sygnatury(rek.get("sygnatura"))
    kand = [k for k in (calosc, rozbity) if k]
    pole = (rek.get("kod_repertorium") or "").strip().upper()
    if pole and pole not in kand:
        kand.append(pole)
    return kand, powod


# ---------------------------------------------------------------- budowa map

def buduj_mape(licznik):
    """licznik[klucz][galaz]=n  ->  {klucz: {galaz, udzial, n, pewnosc, rozklad, sporny}}."""
    mapa = {}
    for klucz, rozkl in licznik.items():
        suma = sum(rozkl.values())
        if suma < MIN_PROBEK:
            continue
        posortowane = rozkl.most_common()
        galaz, n = posortowane[0]
        udzial = n / suma
        if udzial < PROG_UZYWALNA:
            continue
        drugi = posortowane[1][1] / suma if len(posortowane) > 1 else 0.0
        mapa[klucz] = {
            "galaz": galaz,
            "udzial": round(udzial, 4),
            "n": suma,
            "pewnosc": "wysoka" if udzial >= PROG_PEWNA else "srednia",
            "sporny": drugi >= PROG_SPORNA,
            "rozklad": {g: c for g, c in posortowane[:4]},
            "poboczne": [g for g, c in posortowane[1:] if c / suma >= PROG_POBOCZNA],
        }
    return mapa


def odrzucone(licznik):
    """Klucze, ktore progow nie przeszly — do raportu, zeby bylo widac, czego brakuje."""
    male, rozmyte = [], []
    for klucz, rozkl in licznik.items():
        suma = sum(rozkl.values())
        if suma < MIN_PROBEK:
            male.append((klucz, suma))
        elif rozkl.most_common(1)[0][1] / suma < PROG_UZYWALNA:
            rozmyte.append((klucz, suma, round(rozkl.most_common(1)[0][1] / suma, 3)))
    male.sort(key=lambda x: -x[1])
    rozmyte.sort(key=lambda x: -x[1])
    return male, rozmyte


# ---------------------------------------------------------------- morfologia kodu
# Symbole repertoriow skladaja sie: przedrostek „A" = apelacja, koncowka „Z" = zazalenie,
# „W" = wykonawcze, „P"/„O" = tryby wpadkowe. Zadnej z tych regul nie przyjmujemy na wiare —
# kazda sprawdzamy na kodach, dla ktorych obie strony sa zmierzone, i przyjmujemy tylko te,
# ktore sie nie myla. Reguly sluza WYLACZNIE jako zapas, gdy kodu nie ma wprost w mapie.
MIN_PAR_REGULY = 2      # minimum par kod->kod, na ktorych regule wolno sprawdzic
PROG_REGULY = 0.95      # zgodnosc galezi w tych parach

REGULY = [
    ("odetnij-koncowke-ZW", lambda k: k[:-2] if len(k) > 3 and k.endswith("ZW") else None),
    ("odetnij-przedrostek-A", lambda k: k[1:] if len(k) > 2 and k.startswith("A") else None),
    ("dodaj-przedrostek-A", lambda k: "A" + k if 1 <= len(k) <= 5 else None),
    ("odetnij-koncowke-Z", lambda k: k[:-1] if len(k) > 2 and k.endswith("Z") else None),
    ("odetnij-koncowke-W", lambda k: k[:-1] if len(k) > 2 and k.endswith("W") else None),
    ("odetnij-koncowke-N", lambda k: k[:-1] if len(k) > 2 and k.endswith("N") else None),
    ("odetnij-koncowke-P", lambda k: k[:-1] if len(k) > 2 and k.endswith("P") else None),
    ("odetnij-koncowke-O", lambda k: k[:-1] if len(k) > 2 and k.endswith("O") else None),
    ("odetnij-koncowke-A", lambda k: k[:-1] if len(k) > 2 and k.endswith("A") else None),
]


def prosty(kod):
    """Reguly morfologiczne dotycza tylko kodow jednoczlonowych, bez „/" i „-"."""
    return kod and "/" not in kod and "-" not in kod


def zbadaj_reguly(mapa_kod):
    """Sprawdza kazda regule na parach, w ktorych obie strony sa zmierzone."""
    raport, przyjete = {}, []
    for nazwa, fn in REGULY:
        pary = []
        for k, v in mapa_kod.items():
            if not prosty(k):
                continue
            y = fn(k)
            if not y or y == k or y not in mapa_kod:
                continue
            pary.append((k, y, v["galaz"], mapa_kod[y]["galaz"]))
        zgodne = [p for p in pary if p[2] == p[3]]
        n = len(pary)
        ok = n >= MIN_PAR_REGULY and len(zgodne) / n >= PROG_REGULY
        if ok:
            przyjete.append((nazwa, fn))
        raport[nazwa] = {
            "par_sprawdzonych": n,
            "zgodnych": len(zgodne),
            "zgodnosc": round(len(zgodne) / n, 4) if n else None,
            "przyjeta": ok,
            "przyklady": [f"{a}->{b} = {c}" for a, b, c, _d in zgodne[:6]],
            "kontrprzyklady": [f"{a}={c} ale {b}={d}" for a, b, c, d in pary if c != d][:6],
        }
    return raport, przyjete


class Mapy:
    def __init__(self, organ_kod, rodzina_kod, kod, organ, kod_rodzina=None):
        self.organ_kod = organ_kod
        self.rodzina_kod = rodzina_kod
        self.kod = kod
        self.organ = organ
        self.kod_rodzina = kod_rodzina or {}
        self.raport_regul, self.przyjete_reguly = zbadaj_reguly(kod)
        self._pamiec = {}
        self.zablokowane = Counter()

    def przenosny(self, kod, rodz):
        """Czy kod wolno przeniesc na rodzine sadow, ktora go w nauce nie uzywala."""
        if not rodz:
            return True
        rozkl = self.kod_rodzina.get(kod)
        if not rozkl:
            return True
        if rozkl.get(rodz):
            return True
        suma = sum(rozkl.values())
        return rozkl.most_common(1)[0][1] / suma < PROG_RODZINY

    def _szukaj(self, kod, mapa, kroki=2):
        """Przeglad wszerz po przyjetych regulach — najkrotsza droga do kodu zmierzonego."""
        if not prosty(kod) or kod in mapa:
            return None, None
        granica, widziane = [(kod, [])], {kod}
        for _ in range(kroki):
            nastepna = []
            for biezacy, sciezka in granica:
                for nazwa, fn in self.przyjete_reguly:
                    y = fn(biezacy)
                    if not y or y in widziane or not prosty(y):
                        continue
                    widziane.add(y)
                    droga = sciezka + [nazwa]
                    if y in mapa:
                        return y, "+".join(droga)
                    nastepna.append((y, droga))
            if not nastepna:
                break
            granica = nastepna
        return None, None

    def morfologia(self, kod, kroki=2):
        """Sprowadza nieznany kod do znanego wedle przyjetych regul. (kod_docelowy, sciezka)."""
        if kod not in self._pamiec:
            self._pamiec[kod] = self._szukaj(kod, self.kod, kroki)
        return self._pamiec[kod]

    def sygnaly(self, organ, kand):
        """Wszystkie uzywalne sygnaly: (poziom, n, galaz, zrodlo, wpis). Poziom malejaco:
        4 organ+kod, 3 rodzina sadow+kod, 2 sam kod, 1 sam organ, 0 morfologia kodu."""
        out = []
        rodz = rodzina(organ)
        for k in kand:
            w = self.organ_kod.get(f"{organ}\t{k}") if organ else None
            if w:
                out.append((4, w["n"], w["galaz"], f"organ+kod:{organ}/{k}", w))
            w = self.rodzina_kod.get(f"{rodz}\t{k}") if rodz else None
            if w:
                out.append((3, w["n"], w["galaz"], f"rodzina+kod:{rodz}/{k}", w))
            w = self.kod.get(k)
            if w:
                if self.przenosny(k, rodz):
                    out.append((2, w["n"], w["galaz"], f"kod:{k}", w))
                else:
                    self.zablokowane[f"{k}|{organ} (kod uzywany tylko przez: "
                                     f"{self.kod_rodzina[k].most_common(1)[0][0]})"] += 1
        w = self.organ.get(organ) if organ else None
        if w:
            out.append((1, w["n"], w["galaz"], f"organ:{organ}", w))
        if out:
            return out
        for k in kand:                       # zapas: dopiero gdy kodu nie ma wprost
            cel, sciezka = self.morfologia(k)
            if not cel or not self.przenosny(cel, rodz):
                continue
            zr = f"morfologia:{k}->{cel} ({sciezka})"
            w = self.organ_kod.get(f"{organ}\t{cel}") if organ else None
            if not w and rodz:
                w = self.rodzina_kod.get(f"{rodz}\t{cel}")
            if not w:
                w = self.kod.get(cel)
            if w:
                out.append((0, w["n"], w["galaz"], zr, w))
                break
        return out

    def kontrola_morfologii(self):
        """Na kodach zmierzonych: co powiedzialaby morfologia, gdyby kodu w mapie nie bylo."""
        lic = Counter()
        mylne = {}
        for k, v in self.kod.items():
            if not prosty(k):
                continue
            bez = {kk: vv for kk, vv in self.kod.items() if kk != k}
            cel, sciezka = self._szukaj(k, bez)
            if not cel:
                lic["bez-rozstrzygniecia"] += 1
                lic["bez-rozstrzygniecia-wazone"] += v["n"]
                continue
            if bez[cel]["galaz"] == v["galaz"]:
                lic["trafne"] += 1
                lic["trafne-wazone"] += v["n"]
            else:
                lic["mylne"] += 1
                lic["mylne-wazone"] += v["n"]
                mylne[f"{k}={v['galaz']}"] = f"{cel}={bez[cel]['galaz']} ({sciezka})"
        return dict(lic), mylne

    def rozstrzygnij(self, organ, kand):
        sygnaly = self.sygnaly(organ, kand)
        if not sygnaly:
            return None, sygnaly
        sygnaly.sort(key=lambda s: (-s[0], -s[1]))
        return sygnaly[0], sygnaly


# ---------------------------------------------------------------- przebiegi

def przebieg_nauki():
    def puste():
        return {"organ_kod": defaultdict(Counter), "rodzina_kod": defaultdict(Counter),
                "kod": defaultdict(Counter), "organ": defaultdict(Counter)}

    licz, licz_t = puste(), puste()
    kod_rodzina = defaultdict(Counter)
    stat = Counter()
    zrodla_v4 = Counter()
    galezie_v4 = Counter()
    luka_organ = Counter()
    luka_kod = Counter()
    luka_powod_kodu = Counter()
    n = 0
    with open(V4, "rb") as f:
        for linia in f:
            if not linia.strip():
                continue
            r = orjson.loads(linia)
            n += 1
            galaz = (r.get("galaz") or "").strip()
            organ = (r.get("organ") or "").strip()
            kand, powod = kandydaci_kodu(r)
            if not galaz:
                stat["bez_galezi"] += 1
                luka_organ[organ or "(brak organu)"] += 1
                luka_kod[kand[0] if kand else "(brak kodu)"] += 1
                luka_powod_kodu[powod or "kod-odczytany"] += 1
                continue
            galezie_v4[galaz] += 1
            zrodla_v4[(r.get("zrodlo_przypisania_galezi") or "(brak)")] += 1
            do_nauki = [licz]
            did = r.get("danaco_id")
            if not (isinstance(did, int) and did % 10 == HOLDOUT):
                do_nauki.append(licz_t)
            else:
                stat["proba_kontrolna"] += 1
            rodz = rodzina(organ)
            for k in kand:
                if rodz:
                    kod_rodzina[k][rodz] += 1
            for L in do_nauki:
                if organ:
                    L["organ"][organ][galaz] += 1
                for k in kand:
                    L["kod"][k][galaz] += 1
                    if organ:
                        L["organ_kod"][f"{organ}\t{k}"][galaz] += 1
                    if rodz:
                        L["rodzina_kod"][f"{rodz}\t{k}"][galaz] += 1
            if n % 500_000 == 0:
                print(f"  nauka ... {n:,}".replace(",", " "), flush=True)
    return (n, licz, licz_t, kod_rodzina, stat, zrodla_v4, galezie_v4,
            luka_organ, luka_kod, luka_powod_kodu)


def przebieg_stosowania(mapy, mapy_t):
    stat = Counter()
    pewnosci = Counter()
    zrodla = Counter()
    galezie = Counter()
    powody = Counter()
    kolizje = Counter()
    morf_uzycia = Counter()
    nierozpoznane = Counter()
    przyklady_braku = []
    przyklady_kolizji = []
    kontrola = Counter()
    kontrola_mylne = Counter()
    n = 0
    tmp = PRZYPISANIA + ".part"
    with open(tmp, "wb") as w, open(V4, "rb") as f:
        for linia in f:
            if not linia.strip():
                continue
            r = orjson.loads(linia)
            n += 1
            galaz = (r.get("galaz") or "").strip()
            organ = (r.get("organ") or "").strip()
            did = r.get("danaco_id")

            # --- proba kontrolna: rekordy przypisane, wylaczone z nauki map treningowych
            if galaz:
                if isinstance(did, int) and did % 10 == HOLDOUT:
                    kand, _ = kandydaci_kodu(r)
                    naj, _sy = mapy_t.rozstrzygnij(organ, kand)
                    if naj is None:
                        kontrola["bez-rozstrzygniecia"] += 1
                    elif naj[2] == galaz:
                        kontrola["trafne"] += 1
                        kontrola[f"trafne:{naj[4]['pewnosc']}"] += 1
                    else:
                        kontrola["mylne"] += 1
                        kontrola[f"mylne:{naj[4]['pewnosc']}"] += 1
                        kontrola_mylne[f"{galaz} -> {naj[2]} ({naj[3]})"] += 1
                continue

            # --- luka
            kand, powod_kodu = kandydaci_kodu(r)
            naj, sygnaly = mapy.rozstrzygnij(organ, kand)
            if naj is None:
                stat["bez_przypisania"] += 1
                nierozpoznane[f"{kand[0]}|{organ}" if kand else f"(brak kodu)|{organ}"] += 1
                p = ("brak sygnatury — kod nieodtwarzalny z metryki" if powod_kodu == "brak-sygnatury"
                     else "kod z sygnatury nierozpoznany i organ niejednoznaczny" if kand
                     else f"sygnatura nieczytelna ({powod_kodu})")
                powody[p] += 1
                if len(przyklady_braku) < 40:
                    przyklady_braku.append({
                        "danaco_id": did,
                        "sygnatura": r.get("sygnatura"),
                        "sygnatura_norm": r.get("sygnatura_norm"),
                        "organ": organ or None,
                        "kod_odczytany": kand[0] if kand else None,
                        "powod": p,
                    })
                w.write(orjson.dumps({
                    "danaco_id": did,
                    "galaz_wiodaca": None,
                    "galezie_poboczne": [],
                    "pewnosc": None,
                    "zrodlo_przypisania": None,
                    "kod_odczytany": kand[0] if kand else None,
                    "organ": organ or None,
                    "powod_braku": p,
                }) + b"\n")
                continue

            _poz, _n, wiodaca, zrodlo, wpis = naj
            poboczne = list(wpis["poboczne"])
            sporne_pewne = False
            for poz2, n2, g2, zr2, w2 in sygnaly:
                if g2 == wiodaca:
                    continue
                if g2 not in poboczne:
                    poboczne.append(g2)
                kolizje["sygnaly-rozne"] += 1
                if wpis["pewnosc"] == "wysoka" and w2["pewnosc"] == "wysoka":
                    sporne_pewne = True
            poboczne = [g for g in poboczne if g != wiodaca]
            if sporne_pewne:
                kolizje["pewne-sprzeczne"] += 1
                if len(przyklady_kolizji) < 20:
                    przyklady_kolizji.append({
                        "danaco_id": did,
                        "sygnatura_norm": r.get("sygnatura_norm"),
                        "organ": organ or None,
                        "sygnaly": [{"zrodlo": s[3], "galaz": s[2], "udzial": s[4]["udzial"],
                                     "n": s[4]["n"]} for s in sygnaly],
                    })
            pewnosc = wpis["pewnosc"]
            if sporne_pewne or wpis["sporny"] or _poz == 0:
                pewnosc = "srednia"   # morfologia to wnioskowanie, nie pomiar wprost
            if _poz == 0:
                morf_uzycia[f"{zrodlo} => {wiodaca}"] += 1
            stat["przypisane"] += 1
            pewnosci[pewnosc] += 1
            zrodla[zrodlo.split(":")[0]] += 1
            galezie[wiodaca] += 1
            w.write(orjson.dumps({
                "danaco_id": did,
                "galaz_wiodaca": wiodaca,
                "galezie_poboczne": poboczne,
                "pewnosc": pewnosc,
                "udzial_klucza": wpis["udzial"],
                "probek_klucza": wpis["n"],
                "zrodlo_przypisania": zrodlo,
                "poziom_sygnalu": _poz,
                "kod_odczytany": kand[0] if kand else None,
                "organ": organ or None,
            }) + b"\n")
            if n % 500_000 == 0:
                print(f"  stosowanie ... {n:,}".replace(",", " "), flush=True)
    os.replace(tmp, PRZYPISANIA)
    return (stat, pewnosci, zrodla, galezie, powody, kolizje, morf_uzycia, nierozpoznane,
            przyklady_braku, przyklady_kolizji, kontrola, kontrola_mylne)


def main():
    t0 = time.time()
    os.makedirs(POM, exist_ok=True)
    print("przebieg 1 — nauka map z rekordow juz przypisanych", flush=True)
    (n, licz, licz_t, kod_rodzina, stat1, zrodla_v4, galezie_v4,
     luka_organ, luka_kod, luka_powod_kodu) = przebieg_nauki()

    mapy = Mapy(buduj_mape(licz["organ_kod"]), buduj_mape(licz["rodzina_kod"]),
                buduj_mape(licz["kod"]), buduj_mape(licz["organ"]), kod_rodzina)
    mapy_t = Mapy(buduj_mape(licz_t["organ_kod"]), buduj_mape(licz_t["rodzina_kod"]),
                  buduj_mape(licz_t["kod"]), buduj_mape(licz_t["organ"]), kod_rodzina)
    male_kod, rozmyte_kod = odrzucone(licz["kod"])
    male_ok, rozmyte_ok = odrzucone(licz["organ_kod"])

    raport_regul = mapy.raport_regul
    morf_lic, morf_mylne = mapy.kontrola_morfologii()
    print(f"  klucze: organ+kod {len(mapy.organ_kod)}, rodzina+kod {len(mapy.rodzina_kod)}, "
          f"kod {len(mapy.kod)}, organ {len(mapy.organ)}; regul przyjetych "
          f"{len(mapy.przyjete_reguly)}/{len(REGULY)}", flush=True)
    print("przebieg 2 — stosowanie do luki i kontrola na probie", flush=True)
    (stat2, pewnosci, zrodla, galezie, powody, kolizje, morf_uzycia, nierozpoznane,
     przyklady_braku, przyklady_kolizji, kontrola, kontrola_mylne) = przebieg_stosowania(mapy, mapy_t)

    bez = stat1["bez_galezi"]
    przypisane = stat2["przypisane"]
    pokrycie = przypisane / bez if bez else None
    trafne = kontrola["trafne"]
    mylne = kontrola["mylne"]
    trafnosc = trafne / (trafne + mylne) if (trafne + mylne) else None

    slownik = {
        "nazwa": "slownik-galezi-v3",
        "wersja": "3.0.0",
        "data": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "luka": "N5 — galezie prawa dla orzeczen bez przypisania",
        "podstawa": ("taksonomia-galezi-v2 daje nazwy galezi; mapy wykonawcze wyliczone "
                     "z wykazu v4 — kod repertorium PARSOWANY Z SYGNATURY, nie z pola "
                     "kod_repertorium (puste w wiekszosci luki)"),
        "wykaz": V4,
        "progi": {
            "uzywalna": PROG_UZYWALNA, "pewna": PROG_PEWNA, "min_probek_klucza": MIN_PROBEK,
            "poboczna": PROG_POBOCZNA, "sporna": PROG_SPORNA,
        },
        "pierwszenstwo_sygnalow": ["organ+kod", "rodzina-sadow+kod", "kod", "organ",
                                   "morfologia-kodu (zapas)"],
        "rodziny_organow": RODZINA_ORGANU,
        "zapora_przenoszenia_kodu": {
            "opis": ("symbol repertorium nadaje sad wedle wlasnego wykazu, wiec kodu uzywanego "
                     f"w nauce przez jedna rodzine sadow (udzial >= {PROG_RODZINY}) nie wolno "
                     "przenosic na rekord z innej rodziny — lepiej zostawic bez galezi niz "
                     "przypisac cudze znaczenie"),
            "zablokowanych_sygnalow": dict(mapy.zablokowane.most_common(30)),
        },
        "liczby": {
            "rekordow_w_v4": n,
            "przypisanych_w_v4": n - bez,
            "bez_galezi_w_v4_przed": bez,
            "przypisane_teraz": przypisane,
            "nadal_bez_przypisania": stat2["bez_przypisania"],
            "pokrycie_luki": round(pokrycie, 4) if pokrycie is not None else None,
            "galezi_w_v4_po": (n - bez) + przypisane,
            "udzial_calosci_po": round(((n - bez) + przypisane) / n, 4),
        },
        "przypisane_wg_pewnosci": dict(pewnosci),
        "przypisane_wg_zrodla": dict(zrodla),
        "przypisane_wg_galezi": dict(galezie.most_common()),
        "powody_braku": dict(powody.most_common()),
        "kody_nierozpoznane_do_uzupelnienia": dict(nierozpoznane.most_common(60)),
        "kolizje": {
            "rekordow_z_sygnalami_rozbieznymi": kolizje["sygnaly-rozne"],
            "rekordow_ze_sprzecznoscia_dwoch_sygnalow_pewnych": kolizje["pewne-sprzeczne"],
            "kluczy_spornych_kod": sum(1 for v in mapy.kod.values() if v["sporny"]),
            "kluczy_spornych_organ_kod": sum(1 for v in mapy.organ_kod.values() if v["sporny"]),
            "przyklady": przyklady_kolizji,
        },
        "kontrola_na_probie": {
            "opis": (f"rekordy przypisane o danaco_id % 10 == {HOLDOUT} wylaczono z nauki map "
                     "treningowych i przewidziano nimi galaz"),
            "probek": trafne + mylne + kontrola["bez-rozstrzygniecia"],
            "trafne": trafne,
            "mylne": mylne,
            "bez_rozstrzygniecia": kontrola["bez-rozstrzygniecia"],
            "trafnosc": round(trafnosc, 4) if trafnosc is not None else None,
            "trafne_pewnosc_wysoka": kontrola["trafne:wysoka"],
            "mylne_pewnosc_wysoka": kontrola["mylne:wysoka"],
            "trafnosc_pewnosci_wysokiej": (
                round(kontrola["trafne:wysoka"] /
                      (kontrola["trafne:wysoka"] + kontrola["mylne:wysoka"]), 4)
                if (kontrola["trafne:wysoka"] + kontrola["mylne:wysoka"]) else None),
            "najczestsze_pomylki": dict(kontrola_mylne.most_common(20)),
        },
        "reguly_morfologiczne": {
            "opis": ("zapasowy sygnal dla kodow, ktorych w mapie nie ma wprost; kazda regula "
                     "sprawdzona na parach kodow zmierzonych, przyjeta tylko przy zgodnosci "
                     f">= {PROG_REGULY} i co najmniej {MIN_PAR_REGULY} parach"),
            "przyjetych": [n for n, _ in mapy.przyjete_reguly],
            "odrzuconych": [n for n in raport_regul if not raport_regul[n]["przyjeta"]],
            "zastosowane_w_luce": dict(morf_uzycia.most_common()),
            "sprawdzenie": raport_regul,
            "kontrola_na_kodach_zmierzonych": {
                "opis": ("dla kazdego kodu z mapy: co powiedzialaby morfologia, gdyby tego kodu "
                         "w mapie nie bylo (proba wewnetrzna, nie niezalezna)"),
                **morf_lic,
                "trafnosc": (round(morf_lic.get("trafne", 0) /
                                   (morf_lic.get("trafne", 0) + morf_lic.get("mylne", 0)), 4)
                             if (morf_lic.get("trafne", 0) + morf_lic.get("mylne", 0)) else None),
                "pomylki": morf_mylne,
            },
        },
        "stan_wejscia": {
            "zrodlo_przypisania_w_v4": dict(zrodla_v4.most_common()),
            "galezie_w_v4": dict(galezie_v4.most_common()),
            "luka_wg_organu": dict(luka_organ.most_common()),
            "luka_wg_kodu_z_sygnatury": dict(luka_kod.most_common(60)),
            "luka_wg_odczytu_kodu": dict(luka_powod_kodu.most_common()),
        },
        "przyklady_nieprzypisanych": przyklady_braku,
        "mapa_organ_kod": {k.replace("\t", "|"): v for k, v in
                           sorted(mapy.organ_kod.items(), key=lambda kv: -kv[1]["n"])},
        "mapa_kod": dict(sorted(mapy.kod.items(), key=lambda kv: -kv[1]["n"])),
        "mapa_organ": dict(sorted(mapy.organ.items(), key=lambda kv: -kv[1]["n"])),
        "klucze_odrzucone": {
            "kod_za_malo_probek": dict(male_kod[:40]),
            "kod_rozklad_rozmyty": {k: {"n": s, "udzial": u} for k, s, u in rozmyte_kod[:40]},
            "organ_kod_za_malo_probek_ile": len(male_ok),
            "organ_kod_rozklad_rozmyty_ile": len(rozmyte_ok),
        },
        "mapa_rodzina_kod": {k.replace("\t", "|"): v for k, v in
                             sorted(mapy.rodzina_kod.items(), key=lambda kv: -kv[1]["n"])},
        "liczebnosc_map": {
            "organ_kod": len(mapy.organ_kod), "rodzina_kod": len(mapy.rodzina_kod),
            "kod": len(mapy.kod), "organ": len(mapy.organ),
        },
        "wynik_przypisan": PRZYPISANIA,
        "czas_biegu_sekund": round(time.time() - t0, 1),
    }
    with open(SLOWNIK, "wb") as f:
        f.write(orjson.dumps(slownik, option=orjson.OPT_INDENT_2))

    skrot = {k: v for k, v in slownik.items()
             if k not in ("mapa_organ_kod", "mapa_rodzina_kod", "mapa_kod", "mapa_organ",
                          "klucze_odrzucone", "przyklady_nieprzypisanych", "stan_wejscia",
                          "reguly_morfologiczne", "rodziny_organow")}
    skrot["reguly_morfologiczne"] = {
        "przyjetych": slownik["reguly_morfologiczne"]["przyjetych"],
        "odrzuconych": slownik["reguly_morfologiczne"]["odrzuconych"],
        "zastosowane_w_luce": slownik["reguly_morfologiczne"]["zastosowane_w_luce"],
        "kontrola": {k: v for k, v in
                     slownik["reguly_morfologiczne"]["kontrola_na_kodach_zmierzonych"].items()
                     if k not in ("opis", "pomylki")},
    }
    skrot["przyklady_nieprzypisanych"] = przyklady_braku[:10]
    print(orjson.dumps(skrot, option=orjson.OPT_INDENT_2).decode())
    print(f"\nzapisano: {SLOWNIK}\n          {PRZYPISANIA}", flush=True)
    if pokrycie is not None and pokrycie >= 0.80 and kolizje["pewne-sprzeczne"] == 0:
        print("WERDYKT: pokrycie >= 80 % i brak sprzecznosci miedzy sygnalami pewnymi — "
              "slownik nadaje sie do zatwierdzenia.")
    else:
        print("WERDYKT: warunki zatwierdzenia niespelnione — patrz kolizje i pokrycie.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
