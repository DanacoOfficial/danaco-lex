"""Etap 3 — złożenie zweryfikowanego wykazu orzeczeń.

Bierze wynik skanu treści (etap 1), wynik skanu Portalu Orzeczeń (etap 2) i tabele
poboczne wyciągu, po czym wypisuje trzy rzeczy:

- `orzeczenia-wykaz.jsonl` — po wierszu na orzeczenie, z oznaczonymi wadami
  i duplikatami; nic nie jest usuwane, wszystko jest opisane;
- `interpretacje-podatkowe-wykaz.jsonl` — pozycje, które orzeczeniem nie są;
- `METRYKA-orzeczenia-wykaz.json` — rachunek zbiorczy.

Przebieg jest dwufazowy, bo tak wymaga wykrywanie duplikatów: w pierwszej fazie trzeba
zobaczyć wszystkie sumy kontrolne i wszystkie trójki, żeby w drugiej wiedzieć, który
rekord grupy jest wzorcem, a który odsyłaczem. Treści nie wczytujemy ani razu — etap 1
zostawił po niej sam odcisk.
"""

import json
import os
import subprocess
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne import normalizuj_sygnature, rdzen_sygnatury  # noqa: E402

KATALOG_WYCIAGU = "/danaco/projekty/danaco-lex/zrodla/wyciag"
KATALOG_ETAP1 = sys.argv[1]
KATALOG_ETAP2 = sys.argv[2]
KATALOG_WYNIKU = sys.argv[3]

# Organy, których pozycje nie są orzeczeniami sądowymi. `interpretacja` to interpretacje
# indywidualne Dyrektora Krajowej Informacji Skarbowej — akt stosowania prawa podatkowego
# wydawany przez organ administracji, nie orzeczenie sądu. W bazie zastanej leżą w jednej
# tabeli z wyrokami i muszą wyjść do osobnego zbioru, żeby nie wychodziły w wynikach
# wyszukiwania obok wyroku sądu.
ORGANY_NIE_ORZECZENIA = {"interpretacja"}

# Kody repertorium interpretacji podatkowych. Sprawdzamy je niezależnie od organu, bo
# przypisanie organu w bazie zastanej bywa zgadywane, a kod jest w sygnaturze wprost.
PRZEDROSTKI_INTERPRETACJI = (
    "IPPB", "IPPP", "IPPT", "IBPB", "IBPP", "IBPBI", "ILPB", "ILPP", "ITPB", "ITPP",
    "IPTPB", "IPTPP", "DD", "PT", "ITPD", "IBPBII", "IBPBIII", "AKP", "DKI",
)

# Nazwa rodzajowa zamiast konkretnej jednostki. Taki sąd nie jest przypięciem do
# rejestru, tylko informacją o szczeblu, i musi być oznaczony jako brak przypięcia.
NAZWY_RODZAJOWE = {
    "sąd powszechny", "sąd apelacyjny", "sąd okręgowy", "sąd rejonowy",
    "sąd wojskowy", "wojewódzki sąd administracyjny", "sąd",
}


def _wiersze(sciezka_zst):
    """Strumień wierszy bajtowych z pliku zstd. Dzielimy po b'\\n', nigdy przez
    splitlines(), który łamie także na U+0085 i U+2028 obecnych w treści orzeczeń."""
    proces = subprocess.Popen(
        ["zstd", "-dcq", sciezka_zst], stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, bufsize=1024 * 1024)
    reszta = b""
    while True:
        porcja = proces.stdout.read(8 * 1024 * 1024)
        if not porcja:
            break
        czesci = (reszta + porcja).split(b"\n")
        reszta = czesci.pop()
        for w in czesci:
            if w.strip():
                yield w
    if reszta.strip():
        yield reszta
    proces.stdout.close()
    proces.wait()


def _pliki_etapu(katalog):
    return sorted(
        os.path.join(katalog, n) for n in os.listdir(katalog)
        if n.endswith(".jsonl") and not n.startswith("_"))


def _wiersze_jsonl(sciezka):
    with open(sciezka, "rb") as f:
        for w in f.read().split(b"\n"):
            if w.strip():
                yield w


class Slownik:
    """Zamiana powtarzalnych napisów na liczby. Nazwa sądu powtarza się w milionach
    rekordów; trzymana jako napis zjadłaby kilka gigabajtów pamięci bez żadnego zysku."""

    def __init__(self):
        self.na_numer = {}
        self.na_napis = []

    def numer(self, napis):
        n = self.na_numer.get(napis)
        if n is None:
            n = len(self.na_napis)
            self.na_numer[napis] = n
            self.na_napis.append(napis)
        return n

    def napis(self, numer):
        return self.na_napis[numer] if numer is not None and numer >= 0 else None


def wczytaj_galezie():
    """Gałąź prawa i źródło jej przypisania, kluczowane identyfikatorem orzeczenia."""
    sl_galaz, sl_zrodlo, sl_kod = Slownik(), Slownik(), Slownik()
    mapa = {}
    for w in _wiersze(os.path.join(KATALOG_WYCIAGU, "galezie-orzeczen.jsonl.zst")):
        try:
            o = json.loads(w)
        except Exception:
            continue
        mapa[o["id"]] = (
            sl_galaz.numer(o.get("galaz")),
            sl_zrodlo.numer(o.get("zrodlo_przypisania")),
            sl_kod.numer(o.get("kod")),
        )
    return mapa, sl_galaz, sl_zrodlo, sl_kod


def wczytaj_sady_norm():
    """Znormalizowana nazwa sądu i sposób jej ustalenia. Metoda `fallback` oznacza, że
    nazwa pochodzi z drogi zapasowej i jest rodzajowa, nie jednostkowa."""
    sl_nazwa, sl_metoda = Slownik(), Slownik()
    mapa = {}
    katalog = os.path.join(KATALOG_WYCIAGU, "powiazania")
    for nazwa in sorted(os.listdir(katalog)):
        if not nazwa.startswith("orzeczenia_sad_norm."):
            continue
        for w in _wiersze(os.path.join(katalog, nazwa)):
            try:
                o = json.loads(w)
            except Exception:
                continue
            mapa[o["orz_id"]] = (sl_nazwa.numer(o.get("sad_norm")),
                                 sl_metoda.numer(o.get("metoda")))
    return mapa, sl_nazwa, sl_metoda


def wczytaj_jednostki():
    """Nazwa sądu → identyfikator jednostki rejestru."""
    mapa = {}
    with open(os.path.join(KATALOG_WYCIAGU, "indeks-sadow.jsonl"), "rb") as f:
        for w in f.read().split(b"\n"):
            if not w.strip():
                continue
            o = json.loads(w)
            mapa[_klucz_sadu(o.get("sad_norm"))] = (o.get("jednostka_id"),
                                                    o.get("nazwa_urzedowa"))
    return mapa


def _klucz_sadu(nazwa):
    """Nazwa sądu sprowadzona do postaci porównywalnej między bazą zastaną a Portalem.
    Portal pisze „Sąd Rejonowy w Kętrzynie", baza zastana bywa pisze „SĄD REJONOWY
    W KETRZYNIE" — bez zrównania zapisu część wspólna wyszłaby sztucznie mała."""
    if not nazwa:
        return ""
    import unicodedata
    s = unicodedata.normalize("NFKD", str(nazwa))
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("ł", "l").replace("Ł", "L")
    s = s.lower()
    s = "".join(c if c.isalnum() else " " for c in s)
    return " ".join(s.split())


def jest_interpretacja(rek):
    """Czy pozycja jest interpretacją podatkową, a nie orzeczeniem sądu."""
    if rek.get("organ") in ORGANY_NIE_ORZECZENIA:
        return True, "organ-interpretacja"
    syg = (rek.get("sygnatura_norm") or "").replace(" ", "")
    for p in PRZEDROSTKI_INTERPRETACJI:
        if syg.startswith(p) and "/" in syg:
            return True, "kod-interpretacji-w-sygnaturze"
    rodzaj = (rek.get("rodzaj") or "").lower()
    if "interpretacja" in rodzaj:
        return True, "rodzaj-interpretacja"
    return False, None


def main():
    os.makedirs(KATALOG_WYNIKU, exist_ok=True)
    print("wczytuję gałęzie...", flush=True)
    galezie, sl_galaz, sl_zrodlo_gal, sl_kod = wczytaj_galezie()
    print(f"  gałęzi: {len(galezie)}", flush=True)
    print("wczytuję znormalizowane sądy...", flush=True)
    sady, sl_sad, sl_metoda = wczytaj_sady_norm()
    print(f"  sądów: {len(sady)}", flush=True)
    jednostki = wczytaj_jednostki()
    print(f"  jednostek rejestru: {len(jednostki)}", flush=True)

    pliki1 = _pliki_etapu(KATALOG_ETAP1)
    print(f"plików etapu 1: {len(pliki1)}", flush=True)

    # ---- faza pierwsza: grupy duplikatów i klucze dopasowania Portalu ----
    pierwszy_po_sumie = {}
    licznosc_sumy = Counter()
    pierwszy_po_trojce = {}
    licznosc_trojki = Counter()
    licznosc_syg_sad = Counter()
    klucz_syg_data = {}
    klucz_syg_sad = defaultdict(list)
    stat = Counter()

    for sciezka in pliki1:
        for w in _wiersze_jsonl(sciezka):
            r = json.loads(w)
            did = r.get("danaco_id") or r.get("id")
            stat["wierszy_etap1"] += 1
            interp, _ = jest_interpretacja(r)
            if interp:
                stat["interpretacji"] += 1
                continue

            suma = r.get("suma_tresci")
            if suma:
                licznosc_sumy[suma] += 1
                pierwszy_po_sumie.setdefault(suma, did)

            syg_n = normalizuj_sygnature(r.get("sygnatura_norm") or r.get("sygnatura"))
            id_orz = r.get("id")
            wpis_sadu = sady.get(id_orz)
            sad_nazwa = sl_sad.napis(wpis_sadu[0]) if wpis_sadu else (r.get("sad_norm") or r.get("sad"))
            sad_k = _klucz_sadu(sad_nazwa)
            data = str(r.get("data_wyroku"))[:10] if r.get("data_wyroku") else None

            if syg_n and data:
                trojka = (syg_n, data, sad_k)
                licznosc_trojki[trojka] += 1
                pierwszy_po_trojce.setdefault(trojka, did)
                klucz_syg_data.setdefault((syg_n, data), did)
            if syg_n:
                licznosc_syg_sad[(syg_n, sad_k)] += 1
                if len(klucz_syg_sad[(syg_n, sad_k)]) < 8:
                    klucz_syg_sad[(syg_n, sad_k)].append(did)
            # Data odczytana z treści też jest kluczem dopasowania: jeśli metryka niesie
            # datę błędną, to właśnie odczyt z treści zgra się z datą Portalu.
            for d in (r.get("odczyty_daty") or {}).values():
                if syg_n and d and d != data:
                    klucz_syg_data.setdefault((syg_n, d), did)

    print(f"faza 1 gotowa: {stat['wierszy_etap1']} wierszy, "
          f"{stat['interpretacji']} interpretacji", flush=True)

    grup_sumy = sum(1 for v in licznosc_sumy.values() if v > 1)
    nadmiar_sumy = sum(v - 1 for v in licznosc_sumy.values() if v > 1)
    grup_trojki = sum(1 for v in licznosc_trojki.values() if v > 1)
    nadmiar_trojki = sum(v - 1 for v in licznosc_trojki.values() if v > 1)

    # ---- dopasowanie Portalu Orzeczeń do bazy zastanej ----
    print("dopasowuję Portal Orzeczeń...", flush=True)
    portal_stat = Counter()
    portal_nowe = []
    for sciezka in _pliki_etapu(KATALOG_ETAP2):
        for w in _wiersze_jsonl(sciezka):
            p = json.loads(w)
            portal_stat["pozycji"] += 1
            syg_n = p.get("sygnatura_norm")
            data = p.get("data")
            sad_k = _klucz_sadu(p.get("sad"))
            trafienie, sposob = None, None
            if syg_n and data:
                trafienie = klucz_syg_data.get((syg_n, data))
                if trafienie:
                    sposob = "sygnatura-i-data"
            if trafienie is None and syg_n and sad_k:
                lista = klucz_syg_sad.get((syg_n, sad_k))
                if lista:
                    trafienie, sposob = lista[0], "sygnatura-i-sad"
            if trafienie is None:
                portal_stat["nowych"] += 1
                p["dopasowanie"] = None
                portal_nowe.append(p)
            else:
                portal_stat["juz_mamy"] += 1
                portal_stat["dopasowanie_" + sposob] += 1
    print(f"  Portal: {portal_stat['pozycji']} pozycji, "
          f"{portal_stat['juz_mamy']} już mamy, {portal_stat['nowych']} nowych", flush=True)

    # ---- faza druga: zapis wykazu ----
    print("zapisuję wykaz...", flush=True)
    sciezka_wykazu = os.path.join(KATALOG_WYNIKU, "orzeczenia-wykaz.jsonl")
    sciezka_interp = os.path.join(KATALOG_WYNIKU, "interpretacje-podatkowe-wykaz.jsonl")

    m = {
        "organy": Counter(), "roczniki": Counter(), "galezie": Counter(),
        "wady": Counter(), "duplikaty": Counter(), "rodzaje": Counter(),
        "powody_niepewnej_daty": Counter(), "organ_data_pewna": Counter(),
        "organ_data_sprzeczna": Counter(), "organ_data_bez_odczytu": Counter(),
        "organ_razem": Counter(), "organ_dwa_odczyty_przeciw": Counter(),
        "metody_sadu": Counter(),
    }
    licz = Counter()

    with open(sciezka_wykazu, "w", encoding="utf-8") as wy, \
            open(sciezka_interp, "w", encoding="utf-8") as wy_i:
        for sciezka in pliki1:
            for w in _wiersze_jsonl(sciezka):
                r = json.loads(w)
                wiersz, interp = zbuduj_wiersz(
                    r, galezie, sl_galaz, sl_zrodlo_gal, sl_kod, sady, sl_sad, sl_metoda,
                    jednostki, licznosc_sumy, pierwszy_po_sumie, licznosc_trojki,
                    pierwszy_po_trojce, licznosc_syg_sad)
                if interp:
                    licz["interpretacje"] += 1
                    wy_i.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
                    continue
                zlicz(wiersz, m, licz)
                wy.write(json.dumps(wiersz, ensure_ascii=False) + "\n")

        # Pozycje Portalu Orzeczeń, których baza zastana nie ma. Wchodzą do tego samego
        # wykazu, bo pytanie brzmi „ile realnie mamy orzeczeń", a nie „ile ma stara baza".
        for p in portal_nowe:
            wiersz = wiersz_z_portalu(p, jednostki)
            zlicz(wiersz, m, licz)
            licz["z_portalu"] += 1
            wy.write(json.dumps(wiersz, ensure_ascii=False) + "\n")

    metryka = zbuduj_metryke(licz, m, portal_stat, stat, grup_sumy, nadmiar_sumy,
                             grup_trojki, nadmiar_trojki)
    with open(os.path.join(KATALOG_WYNIKU, "METRYKA-orzeczenia-wykaz.json"), "w",
              encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in metryka.items() if not isinstance(v, dict)},
                     ensure_ascii=False, indent=1), flush=True)


def zbuduj_wiersz(r, galezie, sl_galaz, sl_zrodlo_gal, sl_kod, sady, sl_sad, sl_metoda,
                  jednostki, licznosc_sumy, pierwszy_po_sumie, licznosc_trojki,
                  pierwszy_po_trojce, licznosc_syg_sad):
    did = r.get("danaco_id") or r.get("id")
    id_orz = r.get("id")
    wady = list(r.get("wady_tresci") or [])
    if not r.get("danaco_id"):
        wady.append("brak-danaco-id")

    syg_n = normalizuj_sygnature(r.get("sygnatura_norm") or r.get("sygnatura"))
    data = str(r.get("data_wyroku"))[:10] if r.get("data_wyroku") else None

    wpis_sadu = sady.get(id_orz)
    if wpis_sadu:
        sad_nazwa = sl_sad.napis(wpis_sadu[0])
        metoda = sl_metoda.napis(wpis_sadu[1])
    else:
        sad_nazwa = r.get("sad_norm") or r.get("sad")
        metoda = "brak-wpisu-normalizacji"
    sad_k = _klucz_sadu(sad_nazwa)

    jednostka_id, nazwa_urzedowa = jednostki.get(sad_k, (None, None))
    if sad_k in NAZWY_RODZAJOWE:
        wady.append("sad-rodzajowy-bez-jednostki")
        jednostka_id = None
    elif jednostka_id is None:
        wady.append("sad-bez-dopasowania-do-rejestru")
    if metoda == "fallback":
        wady.append("nazwa-sadu-z-drogi-zapasowej")

    wpis_galezi = galezie.get(id_orz)
    if wpis_galezi:
        galaz = sl_galaz.napis(wpis_galezi[0])
        zrodlo_gal = sl_zrodlo_gal.napis(wpis_galezi[1])
        kod = sl_kod.napis(wpis_galezi[2])
    else:
        galaz, zrodlo_gal, kod = None, None, None
    if not galaz or galaz == "_nieprzypisane":
        galaz = None
        zrodlo_gal = zrodlo_gal or "brak-przypisania"
        wady.append("brak-galezi")

    duplikat_do, rodzaj_dup = None, None
    suma = r.get("suma_tresci")
    if suma and licznosc_sumy.get(suma, 0) > 1:
        wzorzec = pierwszy_po_sumie.get(suma)
        if wzorzec != did:
            duplikat_do, rodzaj_dup = wzorzec, "identyczna-tresc"
        else:
            rodzaj_dup = "wzorzec-identycznej-tresci"
    if duplikat_do is None and syg_n and data:
        trojka = (syg_n, data, sad_k)
        if licznosc_trojki.get(trojka, 0) > 1:
            wzorzec = pierwszy_po_trojce.get(trojka)
            if wzorzec != did:
                duplikat_do, rodzaj_dup = wzorzec, "sygnatura-data-sad"
            elif rodzaj_dup is None:
                rodzaj_dup = "wzorzec-trojki"
    if r.get("duplikat_danaco_id"):
        # Oznaczenie z bazy zastanej zachowujemy, nawet gdy nasze reguły duplikatu nie
        # wykryły — to ślad wcześniejszej decyzji, a nie nasze ustalenie.
        wady.append("oznaczony-duplikatem-w-bazie-zastanej")
        if duplikat_do is None:
            duplikat_do, rodzaj_dup = r["duplikat_danaco_id"], "oznaczenie-bazy-zastanej"
    if syg_n and licznosc_syg_sad.get((syg_n, sad_k), 0) > 1 and duplikat_do is None:
        wady.append("sygnatura-powtorzona-w-tym-sadzie")

    odczyty = r.get("odczyty_daty") or {}
    data_pewna = bool(r.get("data_pewna"))
    powod = r.get("powod_oceny_daty")

    interp, powod_interp = jest_interpretacja(r)

    wiersz = {
        "danaco_id": did,
        "sygnatura": r.get("sygnatura"),
        "sygnatura_norm": syg_n or None,
        "data_wyroku": data,
        "data_z_naglowka": r.get("data_z_naglowka"),
        "data_pewna": data_pewna,
        "organ": r.get("organ"),
        "sad": sad_nazwa,
        "jednostka_id": jednostka_id,
        "wydzial": None,
        "galaz": galaz,
        "zrodlo_przypisania_galezi": zrodlo_gal,
        "rodzaj": r.get("rodzaj"),
        "ma_teze": bool(r.get("ma_teze")),
        "znakow_tresci": r.get("znakow_tresci"),
        "plik": r.get("plik"),
        "duplikat_do": duplikat_do,
        "wady": wady,
        "zrodlo_pozycji": "wyciag-starej-bazy",
        "kod_repertorium": kod,
        "sposob_odczytu_daty": r.get("sposob_odczytu_daty"),
        "odczyty_daty": odczyty,
        "powod_oceny_daty": powod,
        "sygnatura_z_naglowka": r.get("sygnatura_z_naglowka"),
        "metoda_nazwy_sadu": metoda,
        "rodzaj_duplikatu": rodzaj_dup,
        # Wydziału nie ma w wyciągu starej bazy; pozycja nie dostaje cichej pustki,
        # tylko jawny powód braku.
        "powod_braku_wydzialu": "wyciag-starej-bazy-nie-niesie-wydzialu",
    }
    if interp:
        wiersz["powod_wydzielenia"] = powod_interp
    return wiersz, interp


def wiersz_z_portalu(p, jednostki):
    """Pozycja Portalu Orzeczeń, której baza zastana nie zawiera. Pełnej treści jeszcze
    nie ma — pobieranie trwa — więc suma kontrolna i liczba znaków dotyczą wyciągu."""
    sad_k = _klucz_sadu(p.get("sad"))
    jednostka_id, _ = jednostki.get(sad_k, (None, None))
    wady = ["tresc-jeszcze-niepobrana"]
    if not p.get("sad"):
        wady.append("sad-nieodczytany-z-wyciagu")
    if jednostka_id is None and p.get("sad"):
        wady.append("sad-bez-dopasowania-do-rejestru")
    return {
        "danaco_id": None,
        "sygnatura": p.get("sygnatura"),
        "sygnatura_norm": p.get("sygnatura_norm"),
        "data_wyroku": p.get("data"),
        "data_z_naglowka": None,
        # Data Portalu pochodzi z rejestru sądu, nie z przepisania przez pośrednika,
        # ale bez treści nie ma czym jej potwierdzić — więc nie jest jeszcze pewna.
        "data_pewna": False,
        "organ": "powszechny",
        "sad": p.get("sad"),
        "jednostka_id": jednostka_id,
        "wydzial": p.get("wydzial"),
        "galaz": None,
        "zrodlo_przypisania_galezi": "brak-przypisania",
        "rodzaj": p.get("rodzaj"),
        "ma_teze": bool(p.get("ma_teze")),
        "znakow_tresci": p.get("znakow_wyciagu"),
        "plik": p.get("plik"),
        "duplikat_do": None,
        "wady": wady,
        "zrodlo_pozycji": "portal-ms-indeks",
        "kod_repertorium": None,
        "sposob_odczytu_daty": "metryka-portalu",
        "odczyty_daty": {},
        "powod_oceny_daty": "brak-tresci-do-potwierdzenia",
        "sygnatura_z_naglowka": None,
        "metoda_nazwy_sadu": "odczyt-z-wyciagu-tresci",
        "rodzaj_duplikatu": None,
        "portal_id": p.get("portal_id"),
        "powod_braku_wydzialu": None if p.get("wydzial") else "nie-odczytano-z-wyciagu",
    }


def zlicz(wiersz, m, licz):
    licz["wykaz_wierszy"] += 1
    organ = wiersz.get("organ") or "brak"
    m["organy"][organ] += 1
    m["organ_razem"][organ] += 1
    rocznik = (wiersz.get("data_wyroku") or "")[:4] or "brak"
    m["roczniki"][rocznik] += 1
    m["galezie"][wiersz.get("galaz") or "_brak"] += 1
    m["rodzaje"][(wiersz.get("rodzaj") or "brak").lower()[:40]] += 1
    m["metody_sadu"][wiersz.get("metoda_nazwy_sadu") or "brak"] += 1
    for w in wiersz.get("wady") or []:
        m["wady"][w] += 1
    if wiersz.get("duplikat_do"):
        licz["duplikatow"] += 1
        m["duplikaty"][wiersz.get("rodzaj_duplikatu") or "brak"] += 1
    else:
        licz["bez_duplikatu"] += 1
    if wiersz.get("data_pewna"):
        licz["data_pewna"] += 1
        m["organ_data_pewna"][organ] += 1
    else:
        m["powody_niepewnej_daty"][wiersz.get("powod_oceny_daty") or "brak"] += 1
        if wiersz.get("powod_oceny_daty") == "sprzeczna-z-trescia":
            m["organ_data_sprzeczna"][organ] += 1
        else:
            m["organ_data_bez_odczytu"][organ] += 1
    if "data-podwazona-dwoma-odczytami" in (wiersz.get("wady") or []):
        m["organ_dwa_odczyty_przeciw"][organ] += 1
    if wiersz.get("jednostka_id"):
        licz["z_jednostka"] += 1
    if wiersz.get("galaz"):
        licz["z_galezia"] += 1
    if wiersz.get("ma_teze"):
        licz["z_teza"] += 1


def zbuduj_metryke(licz, m, portal_stat, stat, grup_sumy, nadmiar_sumy, grup_trojki,
                   nadmiar_trojki):
    w_wykazie = licz["wykaz_wierszy"]
    dupl = licz["duplikatow"]
    return {
        "opis": "Zweryfikowany wykaz orzeczeń — wyciąg starej bazy złączony ze świeżym "
                "indeksem Portalu Orzeczeń; duplikaty i wady oznaczone, nic nie usunięte.",
        "pozycji_w_wykazie": w_wykazie,
        "orzeczen_po_odjeciu_duplikatow": w_wykazie - dupl,
        "oznaczonych_duplikatow": dupl,
        "interpretacji_podatkowych_wydzielonych": licz["interpretacje"],
        "pozycji_wniesionych_przez_portal": licz["z_portalu"],
        "z_data_pewna": licz["data_pewna"],
        "z_konkretnym_sadem": licz["z_jednostka"],
        "z_galezia": licz["z_galezia"],
        "z_teza": licz["z_teza"],
        "duplikaty_grupy_identycznej_tresci": grup_sumy,
        "duplikaty_nadmiar_identycznej_tresci": nadmiar_sumy,
        "duplikaty_grupy_sygnatura_data_sad": grup_trojki,
        "duplikaty_nadmiar_sygnatura_data_sad": nadmiar_trojki,
        "portal_pozycji": portal_stat["pozycji"],
        "portal_juz_w_bazie": portal_stat["juz_mamy"],
        "portal_nowych": portal_stat["nowych"],
        "portal_dopasowanie_sygnatura_i_data": portal_stat["dopasowanie_sygnatura-i-data"],
        "portal_dopasowanie_sygnatura_i_sad": portal_stat["dopasowanie_sygnatura-i-sad"],
        "wedlug_organow": dict(m["organy"].most_common()),
        "wedlug_rocznikow": dict(sorted(m["roczniki"].items())),
        "wedlug_galezi": dict(m["galezie"].most_common()),
        "wedlug_rodzajow": dict(m["rodzaje"].most_common(30)),
        "wady": dict(m["wady"].most_common()),
        "rodzaje_duplikatow": dict(m["duplikaty"].most_common()),
        "powody_niepewnej_daty": dict(m["powody_niepewnej_daty"].most_common()),
        "metody_nazwy_sadu": dict(m["metody_sadu"].most_common()),
        "data_wedlug_organow": {
            organ: {
                "razem": m["organ_razem"][organ],
                "pewna": m["organ_data_pewna"][organ],
                "sprzeczna_z_trescia": m["organ_data_sprzeczna"][organ],
                "bez_odczytu_z_tresci": m["organ_data_bez_odczytu"][organ],
                "podwazona_dwoma_odczytami": m["organ_dwa_odczyty_przeciw"][organ],
                "udzial_sprzecznych_procent": round(
                    100.0 * m["organ_data_sprzeczna"][organ] / max(1, m["organ_razem"][organ]), 2),
                "udzial_sprzecznych_wsrod_sprawdzalnych_procent": round(
                    100.0 * m["organ_data_sprzeczna"][organ]
                    / max(1, m["organ_data_pewna"][organ] + m["organ_data_sprzeczna"][organ]), 2),
            }
            for organ in sorted(m["organ_razem"])
        },
    }


if __name__ == "__main__":
    main()
