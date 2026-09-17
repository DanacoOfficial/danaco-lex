#!/usr/bin/env python3
"""Danaco LEX — przypiecie pismiennictwa do przepisow i orzeczen.

Komentarz i linia orzecznicza sa warte tyle, ile warte jest ich zaczepienie:
komentarz bez wskazanego przepisu nie wyswietli sie przy artykule, linia bez
powiazanych orzeczen nie pokaze zadnego kierunku. Ten skrypt kazda pozycje albo
przypina do konkretnej jednostki redakcyjnej i konkretnego orzeczenia, albo
zapisuje jawny powod, dla ktorego sie nie dalo. Cichej pustki nie zostawiamy.

Reguly, ktore wymagaja wyjasnienia:

* Jednostke redakcyjna bierzemy wylacznie z brzmien aktualnych (wersja_id puste).
  Brzmienia historyczne to ta sama jednostka w innym czasie — przypiecie
  komentarza do brzmienia sprzed nowelizacji ustawialoby go w przeszlosci.

* Numer jednostki bywa wieloznaczny, bo zrodlo gubi indeks gorny: art. 22(1) KC
  i art. 221 KC zapisuja sie oba jako "221". Rozroznia je pole numer_druk. Przy
  kolizji nie zgadujemy — pozycja dostaje status wieloznaczny i liste kandydatow.

* Linia orzecznicza nie ma pola z przepisem, wiec przepisy wydobywamy z tresci
  wzorcem powolania (art. N SKROT). Skroty przepuszczamy przez tabele aktow
  i aliasow, a formy z kropkami (k.c., k.p.c.) przez tabele odmian — inaczej
  odrzucilibysmy polowe powolan tylko dlatego, ze autor pisal po polsku, a nie
  po legalisowemu.

* Powiazanie linii z orzeczeniem trafiamy po lex_nr, a gdy go nie ma — po
  sygnaturze. lex_nr jest w wyciagu rzadki (4 227 na 3,18 mln), wiec sygnatura
  jest tu droga glowna, nie awaryjna.
"""
from __future__ import annotations

import json
import re
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

PROJEKT = Path("/danaco/projekty/danaco-lex")
PISM = PROJEKT / "zrodla/wyciag/pismiennictwo"
AKTY = PROJEKT / "zrodla/01-akty-prawne/wykaz/akty"
ARTYKULY = PROJEKT / "zrodla/02-przepisy/artykuly"
NAPRAWA = PROJEKT / "zrodla/wyciag/naprawa"
ROBOCZY = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/danaco-przebieg")

# Formy powolania spotykane w liniach orzeczniczych, ktorych nie ma w tabeli
# aktow jako skrot. Klucz to postac znaleziona w tekscie po sprowadzeniu do
# malych liter i usunieciu kropek, wartosc to skrot aktu albo None, gdy aktu
# w naszym wykazie nie ma i trzeba to jawnie odnotowac.
ODMIANY_SKROTOW = {
    "kc": "KC", "kpc": "KPC", "kk": "KK", "kpk": "KPK", "kpa": "KPA",
    "ksh": "KSH", "kro": "KRO", "kp": "KP", "kks": "KKS", "kkw": "KKW",
    "kw": "KW", "kpw": "KPSW", "kpsw": "KPSW",
    # skroty legalisowe: w tabeli aktow ten sam akt nosi inny skrot, wiec
    # odwzorowanie jest recznym ustaleniem po nazwie i publikatorze
    "postadmu": "PPSA", "ppsa": "PPSA",
    "ordpu": "OP", "op": "OP",
    "prupad": "PrUpadł", "prupadl": "PrUpadł",
    "vatu": "USTAWA-O-PODATKU-OD-TOWAROW-I-USLUG",
    "pdofizu": "UPDOF", "pdopru": "UPDOP",
    "przampubl": "PZP", "zampublu": "PZP", "pzp": "PZP",
    "kwu": "UKWH", "ukwh": "UKWH",
    "kscu": "UKSC", "uksc": "UKSC", "ukscu": "UKSC",
    "ugn": "UGN", "gospnieru": "UGN",
    "konstytucjarp": "Konst. RP", "konstrp": "Konst. RP",
    # aktow ponizej nie ma w tabeli aktow i nie da sie ich przypiac; wartosc
    # None znaczy "rozpoznany skrot, akt poza wykazem", a nie "nie wiem co to"
    "kh": None,      # Kodeks handlowy z 1934 r., uchylony w 2001 r.
    "kz": None,      # Kodeks zobowiazan z 1933 r., uchylony w 1965 r.
    "ekpcz": None,   # Europejska Konwencja Praw Czlowieka — umowa, nie ustawa
}

# Powolania opisowe, gdzie po numerze stoi nazwa aktu, a nie skrot. Bez tego
# przepada 300 powolan Ordynacji podatkowej i 181 Konstytucji, ktore w tekscie
# nigdy nie wystepuja jako skrot.
WZORY_OPISOWE = [
    (re.compile(r"art\.\s*(\d+[a-z]?)\s*(?:§\s*\d+[a-z]?\s*)?(?:ust\.\s*\d+\s*)?"
                r"(?:pkt\.?\s*\d+\s*)?Ordynacji\s+podatkow", re.IGNORECASE), "OP"),
    (re.compile(r"art\.\s*(\d+[a-z]?)\s*(?:ust\.\s*\d+\s*)?(?:pkt\.?\s*\d+\s*)?"
                r"Konstytucji", re.IGNORECASE), "Konst. RP"),
]

WZOR_POWOLANIA = re.compile(
    r"art\.\s*(\d+[a-z]?)\s*(?:§\s*\d+[a-z]?\s*)?(?:ust\.\s*\d+\s*)?"
    r"(?:pkt\.?\s*\d+\s*)?([A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż\.]{2,12})",
    re.IGNORECASE,
)
WZOR_NUMERU = re.compile(r"art\.?\s*(\d+[a-z]?)", re.IGNORECASE)

# Trzecia postac powolania: autor nie podaje skrotu, tylko nazwe aktu
# ("art. 3 ustawy o ksiegach wieczystych i hipotece"). W liniach jest takich
# powolan 1 650 i bez nich przepada cwierc zbioru.
WZOR_NAZWOWY = re.compile(
    r"art\.\s*(\d+[a-z]?)\s*(?:§\s*\d+[a-z]?\s*)?(?:ust\.\s*\d+\s*)?"
    r"(?:pkt\.?\s*\d+\s*)?(?:lit\.\s*\w\)?\s*)?"
    r"ustaw[yie]\s+(?:z dnia \d+ \w+ \d{4} ?r\.?\s*)?(o [^,.;:(]{5,90})",
    re.IGNORECASE,
)


def klucz_nazwy(nazwa: str) -> str:
    """Nazwa aktu sprowadzona do postaci porownywalnej.

    W tabeli aktow ten sam akt wystepuje raz jako "Ustawa z dnia 6 lipca 1982 r.
    o ksiegach wieczystych i hipotece", raz jako "Ustawa o ksiegach wieczystych
    i hipotece". W tekscie linii autor pisze trzecia postac. Odcinamy wiec
    formule datowana i nawias z publikatorem, zeby porownywac same nazwy.
    """
    n = " ".join((nazwa or "").lower().split())
    n = re.sub(r"^ustawa z dnia \d+ \w+ \d{4} ?r\.?\s*", "", n)
    n = re.sub(r"^ustawa\s+", "", n)
    n = n.split(" (")[0]
    return n.strip(" .-–")


def powolania(tekst: str, akty: dict, aliasy: dict, nazwy: dict | None = None):
    """Powolania przepisow w tekscie linii orzeczniczej.

    Zwraca licznik par (skrot aktu, numer jednostki) oraz licznik skrotow,
    ktore rozpoznalismy jako skrot aktu, ale ktorych aktu nie mamy w wykazie.
    """
    trafione: Counter = Counter()
    poza_wykazem: Counter = Counter()
    for numer, skrot_surowy in WZOR_POWOLANIA.findall(tekst):
        klucz = skrot_surowy.lower().replace(".", "").strip()
        if klucz in ODMIANY_SKROTOW:
            skrot = ODMIANY_SKROTOW[klucz]
            if skrot is None:
                poza_wykazem[skrot_surowy.rstrip(".")] += 1
                continue
        else:
            kandydat = skrot_surowy.rstrip(".")
            skrot = aliasy.get(kandydat, kandydat if kandydat in akty else None)
        if skrot:
            trafione[(skrot, numer)] += 1
    for wzor, skrot in WZORY_OPISOWE:
        for numer in wzor.findall(tekst):
            trafione[(skrot, numer)] += 1
    if nazwy is not None:
        for numer, nazwa in WZOR_NAZWOWY.findall(tekst):
            skrot = nazwy.get(klucz_nazwy(nazwa))
            if skrot:
                trafione[(skrot, numer)] += 1
            else:
                poza_wykazem["ustawa " + klucz_nazwy(nazwa)[:60]] += 1
    return trafione, poza_wykazem


def czytaj_zst(sciezka: Path):
    """Strumieniowy odczyt jsonl.zst — bez splitlines, bo U+0085 i U+2028
    wystepuja w tresci i rozerwalyby wiersz JSON w polowie."""
    proc = subprocess.Popen(["zstd", "-dc", str(sciezka)], stdout=subprocess.PIPE)
    for surowa in proc.stdout:
        if surowa.strip():
            yield json.loads(surowa.decode("utf-8"))
    proc.stdout.close()
    proc.wait()


def wczytaj_akty() -> tuple[dict, dict, dict]:
    akty, nazwy = {}, {}
    for d in czytaj_zst(AKTY / "akty.0001.jsonl.zst"):
        akty[d["skrot"]] = {"id": d["id"], "nazwa": d.get("nazwa"),
                            "dziedzina": d.get("dziedzina")}
        klucz = klucz_nazwy(d.get("nazwa") or "")
        if not klucz:
            continue
        # ta sama nazwa wraca kilka razy: raz jako akt pierwotny z publikatorem
        # z 1982 r., raz jako reprezentant tekstu jednolitego. Powolanie w tekscie
        # dotyczy stanu dzisiejszego, wiec bierzemy reprezentanta obowiazujacego
        ocena = ((d.get("rola_tj") == "reprezentant tekstu jednolitego") * 2
                 + (d.get("status") == "obowiązujący"))
        if klucz not in nazwy or ocena > nazwy[klucz][1]:
            nazwy[klucz] = (d["skrot"], ocena)
    aliasy = {}
    for d in czytaj_zst(AKTY / "akty_aliasy.0001.jsonl.zst"):
        aliasy[d["alias"]] = d["skrot"]
    return akty, aliasy, {k: v[0] for k, v in nazwy.items()}


def wczytaj_jednostki(potrzebne: set[str]) -> dict:
    """Wykaz jednostek redakcyjnych ograniczony do aktow, ktore sa komukolwiek
    potrzebne. Pelny wykaz to 982 284 pozycji i trzymanie go w calosci byloby
    kilkoma gigabajtami bez zadnego pozytku."""
    idx: dict[tuple[str, str], list] = defaultdict(list)
    for nr in range(1, 99):
        plik = ARTYKULY / f"artykuly.{nr:04d}.jsonl.zst"
        if not plik.exists():
            break
        for d in czytaj_zst(plik):
            if d.get("wersja_id") is not None:
                continue
            skrot = d.get("akt_skrot")
            if skrot not in potrzebne:
                continue
            idx[(skrot, str(d["numer"]))].append({
                "przepis_id": d["id"], "oznaczenie": d.get("oznaczenie"),
                "numer_druk": d.get("numer_druk"), "tytul": d.get("tytul"),
                "uchylony": d.get("uchylony"),
            })
    return idx


def rozstrzygnij(kandydaci: list) -> tuple[dict | None, str]:
    """Przy kolizji numeru wybieramy jednostke bez indeksu gornego, bo zapis
    'art. 221' w komentarzu oznacza artykul 221, a nie 22(1) — ten drugi autor
    zapisalby z indeksem. Kolizje i tak zglaszamy, decyzje ma Operator."""
    if len(kandydaci) == 1:
        return kandydaci[0], "jednoznaczny"
    proste = [k for k in kandydaci if not k.get("numer_druk")]
    if len(proste) == 1:
        return proste[0], "wieloznaczny-rozstrzygniety-brakiem-indeksu-gornego"
    return None, "wieloznaczny-nierozstrzygniety"


def przypnij_komentarze(akty, aliasy, jednostki, wyjscie, licznik):
    for d in czytaj_zst(PISM / "komentarze.0001.jsonl.zst"):
        skrot_zrodlowy = d.get("kodeks")
        skrot = aliasy.get(skrot_zrodlowy, skrot_zrodlowy)
        numer = d.get("numer_artykulu")
        rek = {
            "rodzaj": "komentarz", "id": d["id"],
            "akt_skrot_zrodlowy": skrot_zrodlowy, "akt_skrot": skrot,
            "akt_id": akty.get(skrot, {}).get("id"),
            "numer_artykulu": numer,
            "tytul_artykulu": d.get("tytul_artykulu"),
            "autor": d.get("autor"), "publikacja": d.get("publikacja"),
            "rok_wydania": d.get("rok_wydania"),
            "liczba_znakow": d.get("liczba_znakow"),
            "sciezka": d.get("sciezka"),
            "przepis_id": None, "przepis_oznaczenie": None,
            "kandydaci": [], "status": None, "powod": None, "pewnosc": None,
        }
        if skrot not in akty:
            rek["status"] = "akt-poza-wykazem"
            rek["powod"] = (f"skrot '{skrot_zrodlowy}' nie wystepuje ani w tabeli "
                            f"aktow, ani w tabeli aliasow")
        elif not numer:
            # komentarz calosciowy albo monografia; numer probujemy odzyskac
            # z tytulu i pierwszych zdan tresci, ale tylko jako propozycje
            zrodlo_tytulu = (d.get("tytul_artykulu") or "") + " " + (d.get("tresc") or "")[:400]
            proponowane = sorted(set(WZOR_NUMERU.findall(zrodlo_tytulu)))[:6]
            kand = []
            for p in proponowane:
                kand += [dict(k, numer=p) for k in jednostki.get((skrot, p), [])]
            rek["kandydaci"] = kand
            rek["status"] = "bez-numeru-w-zrodle"
            rek["powod"] = ("pole numer_artykulu puste w bazie zastanej; "
                            + (f"z tytulu i naglowka wynika {len(kand)} kandydatow"
                               if kand else "w tytule i naglowku nie ma powolania artykulu"))
            rek["pewnosc"] = "propozycja" if kand else None
        else:
            kandydaci = jednostki.get((skrot, str(numer)), [])
            if not kandydaci:
                ma_akt = any(k[0] == skrot for k in jednostki)
                rek["status"] = "przepis-poza-wykazem"
                rek["powod"] = (f"akt {skrot} jest w wykazie, ale jednostki "
                                f"'{numer}' w brzmieniu aktualnym nie ma"
                                if ma_akt else
                                f"akt {skrot} nie ma w wykazie zadnej jednostki redakcyjnej")
            else:
                wybrany, jak = rozstrzygnij(kandydaci)
                rek["kandydaci"] = kandydaci if len(kandydaci) > 1 else []
                if wybrany:
                    rek["przepis_id"] = wybrany["przepis_id"]
                    rek["przepis_oznaczenie"] = wybrany["oznaczenie"]
                    rek["status"] = "przypiety"
                    rek["pewnosc"] = "wysoka" if jak == "jednoznaczny" else "srednia"
                    rek["powod"] = None if jak == "jednoznaczny" else jak
                else:
                    rek["status"] = "wieloznaczny"
                    rek["powod"] = (f"numer '{numer}' w akcie {skrot} wskazuje "
                                    f"{len(kandydaci)} jednostek; zrodlo gubi indeks gorny")
        licznik[("komentarz", rek["status"])] += 1
        wyjscie.write(json.dumps(rek, ensure_ascii=False) + "\n")


def indeks_powiazan():
    powiazania = defaultdict(list)
    for d in czytaj_zst(PISM / "linia_orzeczenia.0001.jsonl.zst"):
        powiazania[d["linia_id"]].append(d)
    return powiazania


def dopasuj_orzeczenie(kur, lex_nr, sygnatura):
    if lex_nr:
        w = kur.execute(
            "SELECT danaco_id, sygnatura, sad_norm, data_wyroku, dziedzina"
            " FROM orz WHERE lex_nr = ?", (str(lex_nr),)).fetchall()
        if len(w) == 1:
            return w[0], "lex_nr", "wysoka", None
        if len(w) > 1:
            return w[0], "lex_nr", "srednia", f"lex_nr {lex_nr} wskazuje {len(w)} orzeczen"
    if sygnatura:
        # w wyciagu sygnatura_norm jest zapisana wielkimi literami ("I ACA 287/18"),
        # a w powiazaniach linii w zapisie naturalnym ("I ACa 287/18"); bez
        # zrownania wielkosci liter przepadaloby ok. 2/3 trafien
        w = kur.execute(
            "SELECT danaco_id, sygnatura, sad_norm, data_wyroku, dziedzina"
            " FROM orz WHERE sygnatura_norm = ?",
            (" ".join(sygnatura.split()).upper(),)).fetchall()
        if len(w) == 1:
            return w[0], "sygnatura", "wysoka", None
        if len(w) > 1:
            return w[0], "sygnatura", "niska", (
                f"sygnatura '{sygnatura}' wystepuje {len(w)} razy — "
                f"ta sama sygnatura w roznych sadach")
    return None, None, None, (
        f"ani lex_nr {lex_nr or '-'} ani sygnatura '{sygnatura}' nie wystepuja "
        f"w zbiorze 3 181 383 orzeczen")


def przypnij_linie(akty, aliasy, nazwy, jednostki, wyjscie, licznik, kur):
    powiazania = indeks_powiazan()
    stat_pow = Counter()
    for d in czytaj_zst(PISM / "linie.0001.jsonl.zst"):
        tekst = (d.get("tytul") or "") + "\n" + (d.get("tresc") or "")
        znalezione, nieznane = powolania(tekst, akty, aliasy, nazwy)

        przepisy = []
        nietrafione = []
        for (skrot, numer), ile in sorted(znalezione.items(), key=lambda x: -x[1]):
            kand = jednostki.get((skrot, numer), [])
            wybrany, jak = rozstrzygnij(kand) if kand else (None, "brak")
            if wybrany:
                przepisy.append({"akt_skrot": skrot, "numer": numer,
                                 "przepis_id": wybrany["przepis_id"],
                                 "oznaczenie": wybrany["oznaczenie"],
                                 "powolan": ile,
                                 "pewnosc": "wysoka" if jak == "jednoznaczny" else "srednia"})
            else:
                nietrafione.append({"akt_skrot": skrot, "numer": numer,
                                    "powolan": ile,
                                    "powod": "jednostki nie ma w wykazie brzmien aktualnych"
                                    if jak == "brak" else jak})

        orzeczenia = []
        for p in powiazania.get(d["id"], []):
            trafione, droga, pewnosc, powod = dopasuj_orzeczenie(
                kur, p.get("lex_nr"), p.get("sygnatura"))
            wpis = {"sygnatura": p.get("sygnatura"), "lex_nr": p.get("lex_nr")}
            if trafione:
                wpis.update({"danaco_id": trafione[0], "sad": trafione[2],
                             "data_wyroku": trafione[3],
                             "dziedzina_orzeczenia": trafione[4],
                             "droga": droga, "pewnosc": pewnosc,
                             "status": "przypiete", "powod": powod})
                stat_pow[f"przypiete-{droga}"] += 1
            else:
                wpis.update({"danaco_id": None, "status": "orzeczenie-poza-zbiorem",
                             "powod": powod})
                stat_pow["orzeczenie-poza-zbiorem"] += 1
            orzeczenia.append(wpis)

        dziedzina = d.get("dziedzina")
        dziedzina_zrodlo = "zrodlowa" if dziedzina else None
        if not dziedzina:
            # dziedzine odtwarzamy najpierw z aktow, ktore linia powoluje, a gdy
            # zadnego nie powoluje — z dziedzin orzeczen, ktore sa do niej wpiete
            glosy = Counter()
            for p in przepisy:
                dz = akty.get(p["akt_skrot"], {}).get("dziedzina")
                if dz:
                    glosy[dz] += p["powolan"]
            zrodlo = "powolane-akty"
            if not glosy:
                for o in orzeczenia:
                    if o.get("dziedzina_orzeczenia"):
                        glosy[o["dziedzina_orzeczenia"]] += 1
                zrodlo = "dziedziny-powiazanych-orzeczen"
            if glosy:
                dziedzina = glosy.most_common(1)[0][0]
                dziedzina_zrodlo = zrodlo

        przypietych = sum(1 for o in orzeczenia if o["status"] == "przypiete")
        if not orzeczenia:
            status = "linia-bez-powiazan"
            powod = "tabela linia_orzeczenia nie ma dla tej linii ani jednego wiersza"
        elif przypietych == 0:
            status = "linia-bez-trafionych-orzeczen"
            powod = f"wszystkie {len(orzeczenia)} powiazania wskazuja orzeczenia spoza zbioru"
        elif not przepisy:
            status = "linia-bez-przepisu"
            powod = "w tytule i tresci nie ma powolania jednostki redakcyjnej z naszego wykazu"
        else:
            status = "przypieta"
            powod = None

        rek = {
            "rodzaj": "linia", "id": d["id"], "tytul": d.get("tytul"),
            "autor": d.get("autor"), "rok": d.get("rok"),
            "status_linii": d.get("status"),
            "dziedzina": dziedzina,
            "dziedzina_zrodlo": dziedzina_zrodlo,
            "dziedzina_zrodlowa": d.get("dziedzina"),
            "sciezka": d.get("sciezka"),
            "przepisy": przepisy,
            "przepisy_nietrafione": nietrafione,
            "skroty_nierozpoznane": dict(nieznane),
            "orzeczen_powiazanych": len(orzeczenia),
            "orzeczen_przypietych": przypietych,
            "orzeczenia": orzeczenia,
            "status": status, "powod": powod,
        }
        licznik[("linia", status)] += 1
        wyjscie.write(json.dumps(rek, ensure_ascii=False) + "\n")
    return stat_pow


def main() -> None:
    NAPRAWA.mkdir(parents=True, exist_ok=True)
    akty, aliasy, nazwy = wczytaj_akty()
    print(f"aktow {len(akty)}, aliasow {len(aliasy)}, nazw {len(nazwy)}", flush=True)

    # zbior aktow, ktore w ogole moga byc potrzebne: skroty komentarzy plus
    # skroty rozpoznane w powolaniach linii
    potrzebne = set()
    for d in czytaj_zst(PISM / "komentarze.0001.jsonl.zst"):
        s = d.get("kodeks")
        potrzebne.add(aliasy.get(s, s))
    for d in czytaj_zst(PISM / "linie.0001.jsonl.zst"):
        tekst = (d.get("tytul") or "") + "\n" + (d.get("tresc") or "")
        trafione, _ = powolania(tekst, akty, aliasy, nazwy)
        for skrot, _numer in trafione:
            potrzebne.add(skrot)
    potrzebne.discard(None)
    print(f"aktow do zaindeksowania: {len(potrzebne)}", flush=True)

    jednostki = wczytaj_jednostki(potrzebne)
    print(f"jednostek redakcyjnych w indeksie: {sum(len(v) for v in jednostki.values())}",
          flush=True)

    con = sqlite3.connect(f"file:{ROBOCZY / 'idx-orz.sqlite'}?mode=ro", uri=True)
    kur = con.cursor()

    licznik = Counter()
    with open(NAPRAWA / "pismiennictwo.jsonl", "w", encoding="utf-8") as w:
        przypnij_komentarze(akty, aliasy, jednostki, w, licznik)
        stat_pow = przypnij_linie(akty, aliasy, nazwy, jednostki, w, licznik, kur)

    wynik = {"komentarze": {}, "linie": {}, "powiazania_linia_orzeczenie": dict(stat_pow)}
    for (rodzaj, status), ile in licznik.items():
        wynik[{"komentarz": "komentarze", "linia": "linie"}[rodzaj]][status] = ile
    (ROBOCZY / "stat-pismiennictwo.json").write_text(
        json.dumps(wynik, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(wynik, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
