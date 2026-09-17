"""Drugie źródło dat na poziomie przepisu: porównanie brzmień tego samego przepisu
w kolejnych tekstach jednolitych aktu.

Materiał zastany ma 370 964 brzmień jednostek dla 287 aktów (artykuly_historyczne),
każde przypięte do wersji aktu z tabeli akty_wersje. Data wersji to data ogłoszenia
tekstu jednolitego, nie data wejścia w życie nowelizacji — sama z siebie daje więc tylko
górne ograniczenie daty zmiany przepisu. Zawężamy je, nakładając na przedział między
dwoma tekstami jednolitymi wykaz nowelizacji z osi czasu aktu: gdy w przedziale stoi
dokładnie jedna nowelizacja, data zmiany przepisu jest ustalona i znany jest akt
zmieniający; gdy stoi ich kilka, zostaje przedział i wykaz kandydatów.

Wynik: zrodla/wyciag/naprawa/przepisy-daty.czesc-wersje.jsonl
"""

import bisect
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reguly_osi_czasu as reg

KATALOG_WYNIKU = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa"
PLIK_CZESC = os.path.join(KATALOG_WYNIKU, "przepisy-daty.czesc-wersje.jsonl")
PLIK_METRYKA = os.path.join(KATALOG_WYNIKU, "METRYKA-przepisy-daty-wersje.json")
PLIK_WERSJE_AKTOW = os.path.join(KATALOG_WYNIKU, "akty-wersje.jsonl")
KAT_ART = "/danaco/projekty/danaco-lex/zrodla/02-przepisy/artykuly"
PLIK_AKTY_WERSJE = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/wykaz/akty/akty_wersje.0001.jsonl.zst"
PLIK_AKTY_ZRODLO = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/wykaz/akty/akty_zrodlo.0001.jsonl.zst"

# Indeks górny odnośnika sklejony z poprzednim znakiem („Art. 1.2)") zmienia się przy
# każdym nowym tekście jednolitym, choć brzmienie przepisu zostaje to samo. Gdyby go nie
# usunąć, porównanie zgłaszałoby zmianę tam, gdzie zmieniła się tylko numeracja przypisów.
RE_MARKER_ODNOSNIKA = re.compile(r"(?<=[^\s\d])\d{1,3}\)")
RE_BIALE = re.compile(r"\s+")


def odcisk(tekst):
    if tekst is None:
        return None
    t = RE_MARKER_ODNOSNIKA.sub("", tekst)
    t = RE_BIALE.sub(" ", t).strip()
    return hashlib.sha1(t.encode("utf-8")).hexdigest()[:16]


def czytaj_zst_jsonl(sciezka):
    proc = subprocess.Popen(["zstd", "-dc", sciezka], stdout=subprocess.PIPE)
    reszta = b""
    for kawalek in iter(lambda: proc.stdout.read(1 << 20), b""):
        reszta += kawalek
        czesci = reszta.split(b"\n")
        reszta = czesci.pop()
        for w in czesci:
            if w.strip():
                yield json.loads(w.decode("utf-8"))
    if reszta.strip():
        yield json.loads(reszta.decode("utf-8"))
    proc.stdout.close()
    proc.wait()


def dzien_wczesniej(iso):
    return (datetime.date.fromisoformat(iso) - datetime.timedelta(days=1)).isoformat()


RE_BAZA_NUMERU = re.compile(r"\d*")


def baza_numeru(kanon):
    return RE_BAZA_NUMERU.match((kanon or "").split("^")[0]).group(0)


def odtworz_indeksy_gorne(lista_w):
    """Poprawia numer_kanon spłaszczonego indeksu górnego w jednej wersji aktu.

    Pole oznaczenie skleja art. 22^1 z art. 221, a numer_kanon bywa spłaszczony tylko
    w części wersji (KSH 300^50 obok 30050). Artykuł XY uznajemy za X^Y, gdy stoi tuż za
    artykułem X i albo następny artykuł ma mniejszy numer, albo między X a XY brakuje
    ponad połowy numerów — prawdziwy art. 30050 wymagałby tysięcy poprzedników.
    """
    kanony = [a.get("numer_kanon") or a.get("numer") or "" for a in lista_w]
    bazy = sorted({int(b) for b in map(baza_numeru, kanony) if b})
    odtworzonych = 0
    for i, a in enumerate(lista_w):
        num = a.get("numer") or ""
        if not (num.isdigit() and kanony[i] == num and len(num) > 1 and i):
            continue
        x = baza_numeru(kanony[i - 1])
        y = num[len(x):]
        if not (x and num.startswith(x) and y and y[0] != "0"):
            continue
        nast = baza_numeru(kanony[i + 1]) if i + 1 < len(kanony) else ""
        miedzy = bisect.bisect_left(bazy, int(num)) - bisect.bisect_right(bazy, int(x))
        if (nast and int(num) > int(nast)) or miedzy < 0.5 * (int(num) - int(x) - 1):
            kanony[i] = a["numer_kanon"] = x + "^" + y
            odtworzonych += 1
    return odtworzonych


def klucz_jednostki(a):
    """Oznaczenie z numerem kanonicznym, bo samo oznaczenie gubi indeks górny."""
    ozn = a.get("oznaczenie") or ("art. %s" % a.get("numer"))
    num, kan = a.get("numer"), a.get("numer_kanon")
    if kan and num and kan != num and ozn.endswith(num):
        return ozn[: -len(num)] + kan
    return ozn


def main():
    wersje = {}
    for w in czytaj_zst_jsonl(PLIK_AKTY_WERSJE):
        if w.get("wersja_od"):
            wersje[w["id"]] = w

    # Repozytorium wskazuje przy skrócie adres ELI ostatniego tekstu jednolitego
    # (OP -> DU/2026/622), a nie aktu macierzystego. Oś czasu ma wiersze wyłącznie dla
    # głów łańcuchów, więc bez tego przeliczenia dwie trzecie kodeksów trafiłoby na pustą
    # listę nowelizacji i każda wykryta zmiana zostałaby bez kandydata.
    do_macierzystego, _ = reg.zbuduj_mape_lancuchow(reg.wczytaj_rejestr())
    skrot_do_eli = {}
    for w in czytaj_zst_jsonl(PLIK_AKTY_ZRODLO):
        if w.get("skrot") and w.get("eli"):
            skrot_do_eli.setdefault(w["skrot"], do_macierzystego.get(w["eli"], w["eli"]))

    # Nowelizacje z osi czasu aktu, po eli: data -> akty zmieniające.
    nowelizacje = {}
    with open(PLIK_WERSJE_AKTOW, "rb") as f:
        for b in f:
            if not b.strip():
                continue
            o = json.loads(b)
            if o.get("podstawa_zmiany") == "nowelizacja" and o.get("obowiazuje_od"):
                nowelizacje.setdefault(o["eli_lancucha"], {})[o["obowiazuje_od"]] = o.get("akt_zmieniajacy") or []

    # Brzmienia grupujemy najpierw po wersji aktu, bo spłaszczony indeks górny da się
    # odtworzyć tylko z sąsiedztwa artykułów w tej samej wersji (patrz klucz_jednostki).
    po_wersji = {}
    rekordow = 0
    for nazwa in sorted(os.listdir(KAT_ART)):
        if not nazwa.startswith("artykuly_historyczne."):
            continue
        for a in czytaj_zst_jsonl(os.path.join(KAT_ART, nazwa)):
            if not wersje.get(a.get("wersja_id")):
                continue
            rekordow += 1
            a["odcisk"] = odcisk(a.get("tekst"))
            a["tekst"] = None
            po_wersji.setdefault((a.get("akt_skrot"), a["wersja_id"]), []).append(a)

    licznik = {
        "brzmien_wczytanych": rekordow,
        "aktow": 0,
        "jednostek": 0,
        "brzmien_wyroznionych": 0,
        "zmian_wykrytych": 0,
        "zmian_z_data_dokladna": 0,
        "zmian_z_przedzialem": 0,
        "zmian_bez_kandydata_nowelizacji": 0,
        "jednostek_o_jednym_brzmieniu": 0,
        "aktow_bez_eli": 0,
        "indeksow_gornych_odtworzonych_z_numeracji": 0,
        "jednostek_nierozstrzygalnych": 0,
        "brzmien_z_luka_materialu": 0,
    }

    # (akt, jednostka) -> lista (data_wersji, wersja_id, odcisk)
    jednostki = {}
    wystapien = {}
    for (skrot, wersja_id), lista_w in po_wersji.items():
        lista_w.sort(key=lambda a: (a.get("pozycja") is None, a.get("pozycja") or 0))
        licznik["indeksow_gornych_odtworzonych_z_numeracji"] += odtworz_indeksy_gorne(lista_w)
        for a in lista_w:
            klucz = (skrot, klucz_jednostki(a))
            jednostki.setdefault(klucz, []).append((wersje[wersja_id]["wersja_od"], wersja_id, a["odcisk"]))
            wystapien[klucz + (wersja_id,)] = wystapien.get(klucz + (wersja_id,), 0) + 1
    # Dwa brzmienia tej samej jednostki w jednej wersji to tekst jednolity drukujący
    # obok siebie brzmienie obowiązujące i odroczone (np. KC art. 74 w Dz.U. 2016 poz. 380).
    # Datę odroczenia zna tylko odnośnik, którego tu nie ma, więc z takiej jednostki
    # nie budujemy osi — każda kolejność dałaby zmyślone przejścia.
    kolizje = {}
    for (skrot, ozn, wersja_id), n in wystapien.items():
        if n > 1:
            kolizje.setdefault((skrot, ozn), []).append(wersja_id)
    licznik["jednostek"] = len(jednostki)
    # Pozostałe rozszczepienia: numer_kanon spłaszczony w części wersji, a numeracja nie
    # pozwala tego odtworzyć. Klucz X^Y i płaski XY, które nigdy nie stoją w tej samej
    # wersji, to najpewniej jeden artykuł — ale bez dowodu z treści nie scalamy, tylko
    # oznaczamy obie jednostki, żeby czytający wiedział, że historia może być pocięta.
    rozszczepienia = {}
    for (skrot, ozn), lista in jednostki.items():
        plaski = (skrot, ozn.replace("^", ""))
        if "^" in ozn and plaski in jednostki:
            if not {x[1] for x in lista} & {x[1] for x in jednostki[plaski]}:
                rozszczepienia[(skrot, ozn)] = plaski[1]
                rozszczepienia[plaski] = ozn
    licznik["jednostek_z_mozliwym_rozszczepieniem"] = len(rozszczepienia)

    # Ten sam akt bywa w materiale pod dwoma skrótami (USP i PRAWO-O-USTROJU-SADOW-
    # POWSZECHNYCH wskazują jedno ELI). Baza trzyma oś po ELI, więc dwie kopie historii
    # dałyby nakładki odrzucane przez EXCLUDE. Oś buduje skrót z największą liczbą
    # wersji aktu; brzmienia pozostałych zostają w pliku, ale jako kopia poza osią.
    wersji_skrotu = {}
    for w in wersje.values():
        wersji_skrotu[w["skrot"]] = wersji_skrotu.get(w["skrot"], 0) + 1
    skroty_eli = {}
    for skrot in {k[0] for k in jednostki}:
        if skrot_do_eli.get(skrot):
            skroty_eli.setdefault(skrot_do_eli[skrot], []).append(skrot)
    skrot_glowny = {}
    for eli_, skroty in skroty_eli.items():
        glowny = sorted(skroty, key=lambda s_: (-wersji_skrotu.get(s_, 0), s_))[0]
        for s_ in skroty:
            skrot_glowny[s_] = glowny
    licznik["skrotow_zdublowanych_poza_osia"] = sorted(s_ for s_, g in skrot_glowny.items() if s_ != g)
    licznik["brzmien_w_kopiach_skrotu_poza_osia"] = 0

    akty = set()
    bez_eli = set()
    os.makedirs(KATALOG_WYNIKU, exist_ok=True)
    plik_nowy = PLIK_CZESC + ".nowy"
    wierszy = 0
    with open(plik_nowy, "w", encoding="utf-8") as wy:
        for (skrot, oznaczenie), lista in jednostki.items():
            akty.add(skrot)
            eli = skrot_do_eli.get(skrot)
            if not eli:
                bez_eli.add(skrot)
            if (skrot, oznaczenie) in kolizje:
                licznik["jednostek_nierozstrzygalnych"] += 1
                wy.write(json.dumps({
                    "rodzaj_rekordu": "jednostka_nierozstrzygalna",
                    "eli_aktu": eli, "skrot": skrot, "jednostka": oznaczenie, "brzmienie_nr": None,
                    "obowiazuje_od": None, "obowiazuje_do": None, "akt_zmieniajacy": [],
                    "zrodlo_daty": "porownanie brzmien: os nie budowana", "pewnosc": "brak",
                    "przedzial_tekstow_jednolitych": None,
                    "wersje_z_dwoma_brzmieniami": sorted(kolizje[(skrot, oznaczenie)]),
                    "powod": "dwa rozne brzmienia tej samej jednostki w jednej wersji aktu (brzmienie obowiazujace i odroczone albo nierozroznialny numer); os nie budowana",
                }, ensure_ascii=False) + "\n")
                wierszy += 1
                continue
            lista.sort()
            grupy = []
            for data_w, wersja_id, odc in lista:
                if grupy and grupy[-1]["odcisk"] == odc:
                    grupy[-1]["do_wersji"] = (data_w, wersja_id)
                else:
                    grupy.append({"odcisk": odc, "od_wersji": (data_w, wersja_id),
                                  "do_wersji": (data_w, wersja_id)})
            licznik["brzmien_wyroznionych"] += len(grupy)
            if len(grupy) == 1:
                licznik["jednostek_o_jednym_brzmieniu"] += 1
            wiersze = []
            for nr, g in enumerate(grupy, start=1):
                data_tj_od = g["od_wersji"][0]
                if nr == 1:
                    poczatek, pewnosc, zrodlo, akt_zm, przedzial = data_tj_od, "srednia", \
                        "porownanie brzmien: pierwszy dostepny tekst jednolity", [], None
                    powod = "brzmienie zastane w najstarszym dostepnym tekscie jednolitym; data zmiany wczesniejsza lub rowna"
                else:
                    poprzednia_tj = grupy[nr - 2]["do_wersji"][0]
                    kandydaci = sorted(d for d in nowelizacje.get(eli, {})
                                       if poprzednia_tj < d <= data_tj_od) if eli else []
                    licznik["zmian_wykrytych"] += 1
                    przedzial = [poprzednia_tj, data_tj_od]
                    powod = None
                    if len(kandydaci) == 1:
                        poczatek = kandydaci[0]
                        akt_zm = nowelizacje[eli][kandydaci[0]]
                        pewnosc = "wysoka"
                        zrodlo = "porownanie brzmien + jedyna nowelizacja w przedziale (ELI)"
                        licznik["zmian_z_data_dokladna"] += 1
                    elif kandydaci:
                        poczatek = data_tj_od
                        akt_zm = sorted({x for d in kandydaci for x in nowelizacje[eli][d]})
                        pewnosc = "srednia"
                        zrodlo = "porownanie brzmien; %d nowelizacji w przedziale" % len(kandydaci)
                        powod = "w przedziale miedzy tekstami jednolitymi jest %d nowelizacji, data dnia zmiany nierozstrzygnieta" % len(kandydaci)
                        licznik["zmian_z_przedzialem"] += 1
                    else:
                        poczatek = data_tj_od
                        akt_zm = []
                        pewnosc = "niska"
                        zrodlo = "porownanie brzmien; brak nowelizacji w przedziale w rejestrze ELI"
                        powod = "tekst przepisu rozni sie miedzy tekstami jednolitymi, a rejestr ELI nie zna nowelizacji w tym przedziale"
                        licznik["zmian_bez_kandydata_nowelizacji"] += 1
                wiersz = {
                    "rodzaj_rekordu": "brzmienie",
                    "eli_aktu": eli,
                    "skrot": skrot,
                    "jednostka": oznaczenie,
                    "brzmienie_nr": nr,
                    "obowiazuje_od": poczatek,
                    # wersja_do jest już końcem wyłącznym (= wersja_od następnej wersji aktu).
                    "obowiazuje_do": wersje[g["do_wersji"][1]].get("wersja_do"),
                    "akt_zmieniajacy": akt_zm,
                    "zrodlo_daty": zrodlo,
                    "pewnosc": pewnosc,
                    "przedzial_tekstow_jednolitych": przedzial,
                    "odcisk_tresci": g["odcisk"],
                }
                if powod:
                    wiersz["powod"] = powod
                wiersze.append(wiersz)
            # Jedna data przejścia N->N+1 i zakres półotwarty [od, do): koniec brzmienia N
            # jest dokładnie początkiem N+1. Dawniej koniec liczono od daty tekstu
            # jednolitego, a początek od daty nowelizacji, co dało 12 593 nakładki.
            if (skrot, oznaczenie) in rozszczepienia:
                for wiersz in wiersze:
                    wiersz["mozliwe_rozszczepienie_z"] = rozszczepienia[(skrot, oznaczenie)]
            for poprz, nast in zip(wiersze, wiersze[1:]):
                if poprz["obowiazuje_do"] and poprz["obowiazuje_do"] < nast["obowiazuje_od"]:
                    # Jednostki brak w pośrednim tekście jednolitym. To dziura w materiale,
                    # nie uchylenie (np. art. 85 ustawy o samorządzie gminnym 2001-2013),
                    # więc oś zostaje ciągła, a założenie jest jawnie oznaczone.
                    poprz["luka_materialu"] = [poprz["obowiazuje_do"], nast["obowiazuje_od"]]
                    licznik["brzmien_z_luka_materialu"] += 1
                poprz["obowiazuje_do"] = nast["obowiazuje_od"]
            if skrot_glowny.get(skrot, skrot) != skrot:
                for wiersz in wiersze:
                    wiersz["rodzaj_rekordu"] = "brzmienie_kopia_skrotu"
                    wiersz["skrot_budujacy_os"] = skrot_glowny[skrot]
                licznik["brzmien_w_kopiach_skrotu_poza_osia"] += len(wiersze)
            for wiersz in wiersze:
                wy.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
            wierszy += len(wiersze)

    kontrola = sprawdz_os(plik_nowy)
    licznik["kontrola_osi"] = kontrola
    if kontrola["wierszy"] != wierszy or kontrola["par_z_nakladka"] or kontrola["okresow_pustych_lub_ujemnych"] or kontrola["luk"]:
        raise SystemExit("os niespojna, plik zostaje jako %s: %s" % (plik_nowy, kontrola))
    os.replace(plik_nowy, PLIK_CZESC)

    licznik["aktow"] = len(akty)
    licznik["aktow_bez_eli"] = len(bez_eli)
    licznik["skroty_bez_eli"] = sorted(bez_eli)[:40]
    with open(PLIK_METRYKA + ".nowy", "w", encoding="utf-8") as f:
        json.dump(licznik, f, ensure_ascii=False, indent=1)
    os.replace(PLIK_METRYKA + ".nowy", PLIK_METRYKA)
    print(json.dumps(licznik, ensure_ascii=False, indent=1))


def sprawdz_os(sciezka):
    """Symulacja ograniczenia EXCLUDE (jednostka WITH =, obowiazuje WITH &&) na brzmieniach."""
    grupy = {}
    wierszy = 0
    with open(sciezka, "rb") as f:
        for b in f.read().split(b"\n"):
            if not b.strip():
                continue
            wierszy += 1
            o = json.loads(b)
            if o.get("rodzaj_rekordu") != "brzmienie":
                continue
            grupy.setdefault((o["eli_aktu"] or o["skrot"], o["jednostka"]), []).append(
                (o["obowiazuje_od"], o["obowiazuje_do"] or "9999-12-31"))
    nakladki = puste = luki = 0
    for zakresy in grupy.values():
        zakresy.sort()
        puste += sum(1 for od, do in zakresy if do <= od)
        for (od1, do1), (od2, do2) in zip(zakresy, zakresy[1:]):
            if od2 < do1:
                nakladki += 1
            elif od2 > do1:
                luki += 1
    return {"wierszy": wierszy, "jednostek_z_osia": len(grupy), "par_z_nakladka": nakladki,
            "okresow_pustych_lub_ujemnych": puste, "luk": luki}


if __name__ == "__main__":
    main()
