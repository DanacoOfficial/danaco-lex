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
KAT_ART = "/danaco/projekty/danaco-lex/zrodla/wyciag/artykuly"
PLIK_AKTY_WERSJE = "/danaco/projekty/danaco-lex/zrodla/wyciag/akty/akty_wersje.0001.jsonl.zst"
PLIK_AKTY_ZRODLO = "/danaco/projekty/danaco-lex/zrodla/wyciag/akty/akty_zrodlo.0001.jsonl.zst"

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

    # (akt, jednostka) -> lista (data_wersji, wersja_id, odcisk, uchylony_tekst)
    jednostki = {}
    rekordow = 0
    for nazwa in sorted(os.listdir(KAT_ART)):
        if not nazwa.startswith("artykuly_historyczne."):
            continue
        for a in czytaj_zst_jsonl(os.path.join(KAT_ART, nazwa)):
            w = wersje.get(a.get("wersja_id"))
            if not w:
                continue
            rekordow += 1
            klucz = (a.get("akt_skrot"), a.get("oznaczenie") or ("art. %s" % a.get("numer")))
            jednostki.setdefault(klucz, []).append((w["wersja_od"], a["wersja_id"], odcisk(a.get("tekst"))))

    licznik = {
        "brzmien_wczytanych": rekordow,
        "aktow": 0,
        "jednostek": len(jednostki),
        "brzmien_wyroznionych": 0,
        "zmian_wykrytych": 0,
        "zmian_z_data_dokladna": 0,
        "zmian_z_przedzialem": 0,
        "zmian_bez_kandydata_nowelizacji": 0,
        "jednostek_o_jednym_brzmieniu": 0,
        "aktow_bez_eli": 0,
    }
    akty = set()
    bez_eli = set()

    os.makedirs(KATALOG_WYNIKU, exist_ok=True)
    with open(PLIK_CZESC, "w", encoding="utf-8") as wy:
        for (skrot, oznaczenie), lista in jednostki.items():
            akty.add(skrot)
            eli = skrot_do_eli.get(skrot)
            if not eli:
                bez_eli.add(skrot)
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
            for nr, g in enumerate(grupy, start=1):
                data_tj_od = g["od_wersji"][0]
                nastepna_tj = grupy[nr][ "od_wersji"][0] if nr < len(grupy) else None
                w_ost = wersje[g["do_wersji"][1]]
                koniec = dzien_wczesniej(nastepna_tj) if nastepna_tj else w_ost.get("wersja_do")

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
                    "eli_aktu": eli,
                    "skrot": skrot,
                    "jednostka": oznaczenie,
                    "brzmienie_nr": nr,
                    "obowiazuje_od": poczatek,
                    "obowiazuje_do": koniec,
                    "akt_zmieniajacy": akt_zm,
                    "zrodlo_daty": zrodlo,
                    "pewnosc": pewnosc,
                    "przedzial_tekstow_jednolitych": przedzial,
                    "odcisk_tresci": g["odcisk"],
                }
                if powod:
                    wiersz["powod"] = powod
                wy.write(json.dumps(wiersz, ensure_ascii=False) + "\n")

    licznik["aktow"] = len(akty)
    licznik["aktow_bez_eli"] = len(bez_eli)
    licznik["skroty_bez_eli"] = sorted(bez_eli)[:40]
    with open(PLIK_METRYKA, "w", encoding="utf-8") as f:
        json.dump(licznik, f, ensure_ascii=False, indent=1)
    print(json.dumps(licznik, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
