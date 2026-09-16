#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Dociągnięcie tekstu ogłoszonego dla aktów, pod którymi leży wydanie scalone.

Materiał: wiersze `akty.akt_tekst` o postaci `tekst jednolity`, przy aktach,
które obwieszczeniem o ogłoszeniu tekstu jednolitego nie są. Pod pozycją
wydania pierwotnego leży tam tekst wydania późniejszego, scalonego przez
wydawcę. Objętość się zgadza, wydanie nie.

Decyzja Operatora nr 49: trzymamy wydania ogłoszone przez wydawcę, każde pod
własną metryką. Stąd pod pozycją ma leżeć tekst ogłoszony, a urzędowy tekst
jednolity — pod własną pozycją obwieszczenia.

Krok pierwszy (ten plik): zebranie od wydawcy metryki ELI i postaci ogłoszonej
(typ `O` — skan pozycji dziennika; typ `H` — postać HTML rejestru). Pomiar
liczy objętość i zawartość pobranego pliku, nie samą flagę: dla starych
roczników postać HTML bywa zaślepką na kilkaset bajtów, a skan bywa odczytem
całej strony dziennika z kilkoma pozycjami naraz.

Akty obecne w `naprawy.sklad_strony_przed_20260917` są pomijane — to działka
biegu rozcinania stron dziennika.

Tryby: probka <ile> | pelny
"""
import collections
import datetime as dt
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import psycopg

KORZEN = "/danaco/projekty/danaco-lex"
ZRODLA = f"{KORZEN}/zrodla/01-akty-prawne"
SKLAD = f"{KORZEN}/zrodla/00-tekst-jednolity"
BIEG = "tekst-ogloszony-pod-wydaniem-scalonym-2026-09-17"
POBRANE = f"{ZRODLA}/eli-O-pod-scalonym-20260917"
WYKAZ = f"{KORZEN}/kontrola/dociag-tekstu-ogloszonego-20260917.tsv"
WADA_ETYKIETY_ELI_T = "tekst-z-eli-T-nie-tekst-jednolity"
API = "https://api.sejm.gov.pl/eli/acts"
WATKI = 10
# skany ponad ten próg to zszyte tomy załączników — pojedyncze pozycje mają
# po 200-300 MB. Dla nich tekst aktu bierzemy z postaci HTML rejestru.
LIMIT_SKANU = 80 * 1024 * 1024
# postać HTML rejestru urywa się na zapowiedzi załącznika tymi słowami —
# wtedy tekstu aktu szukamy w skanie pozycji, mimo jego kosztu
ZAPOWIEDZ_ZALACZNIKA = ("patrz oryginał", "patrz oryginal", "Pokaż całość",
                        "Pokaz calosc")

_parser = None


def parser_html():
    global _parser
    if _parser is None:
        opis = importlib.util.spec_from_file_location(
            "parsuj_eli_html", f"{KORZEN}/pozyskiwanie/eli-sejm/parsuj_eli_html.py")
        modul = importlib.util.module_from_spec(opis)
        opis.loader.exec_module(modul)
        _parser = modul
    return _parser


def z_html(sciezka: str) -> str:
    akapity = []
    for jednostka in parser_html().parsuj(sciezka):
        tresc = (jednostka.get("tekst") or "").strip()
        if not tresc:
            continue
        oznaczenie = (jednostka.get("oznaczenie") or "").strip()
        akapity.append(f"{oznaczenie} {tresc}".strip() if oznaczenie else tresc)
    return "\n\n".join(akapity)


def z_pdf(sciezka: str) -> str:
    return subprocess.run(["pdftotext", "-layout", sciezka, "-"],
                          capture_output=True, text=True, timeout=900).stdout


def wydobyte(cache: str, zrob) -> str:
    """Odczyt wydobycia z pliku obok źródła — pdftotext na zszytym tomie
    potrafi liczyć minuty, a bieg bywa wznawiany."""
    if os.path.exists(cache) and os.path.getsize(cache) > 0:
        with open(cache, encoding="utf-8", errors="replace") as f:
            return f.read()
    tresc = zrob()
    with open(cache, "w", encoding="utf-8") as f:
        f.write(tresc)
    return tresc


def niebiale(tekst: str) -> int:
    return sum(1 for znak in tekst if not znak.isspace())


def objetosc(url: str) -> int:
    """Rozmiar pliku u wydawcy — bez pobierania go."""
    zadanie = urllib.request.Request(url, method="HEAD",
                                     headers={"User-Agent": "danaco-lex/1.0"})
    with urllib.request.urlopen(zadanie, timeout=120) as odp:
        return int(odp.headers.get("Content-Length") or 0)


def pobierz(url: str) -> bytes:
    zadanie = urllib.request.Request(url, headers={"User-Agent": "danaco-lex/1.0"})
    with urllib.request.urlopen(zadanie, timeout=180) as odp:
        return odp.read()


def bez_znakow(tekst: str) -> str:
    tekst = unicodedata.normalize("NFKD", tekst.lower())
    tekst = "".join(z for z in tekst if not unicodedata.combining(z))
    return re.sub(r"[^a-z0-9 ]+", " ", tekst)


def zgodnosc_tytulu(tytul: str, tresc: str) -> float:
    """Udział słów tytułu wydawcy odnalezionych w nagłówku dokumentu."""
    slowa = [s for s in bez_znakow(tytul or "").split() if len(s) > 4][:25]
    if not slowa:
        return 1.0
    glowa = bez_znakow(tresc[:6000])
    return sum(1 for s in slowa if s in glowa) / len(slowa)


def pozycja_dokumentu(tresc: str, poz: str) -> tuple[str, float]:
    """Czy nagłówki bieżące stron mówią o tej pozycji, czy o cudzej."""
    naglowki = re.findall(r"Poz\.\s*(\d{1,4})\s*$", tresc, re.M)
    if not naglowki:
        return "bez-naglowkow-biezacych", 1.0
    licznik = collections.Counter(naglowki)
    udzial = licznik[poz] / sum(licznik.values())
    if udzial >= 0.9:
        return "jedna-pozycja", udzial
    if udzial >= 0.5:
        return "przewaga-tej-pozycji", udzial
    return "obca-pozycja-przewaza", udzial


def material(con: psycopg.Connection) -> list[tuple]:
    pomijane = {r[0] for r in con.execute(
        "SELECT akt_id FROM naprawy.sklad_strony_przed_20260917")}
    wiersze = con.execute(
        "SELECT a.id, a.eli, a.publikator, a.rok, a.pozycja, a.typ, a.tytul, "
        "       t.znakow, t.stan_na "
        "FROM akty.akt_tekst t JOIN akty.akt a ON a.id = t.akt_id "
        "WHERE t.postac = 'tekst jednolity' "
        "  AND NOT (%s = ANY(coalesce(a.wady, '{}'))) "
        "  AND a.typ <> 'Obwieszczenie' ORDER BY a.id",
        (WADA_ETYKIETY_ELI_T,)).fetchall()
    return [w for w in wiersze if w[0] not in pomijane]


def katalog(pub: str, rok: int) -> str:
    sciezka = f"{POBRANE}/{pub}/{rok}"
    os.makedirs(sciezka, exist_ok=True)
    return sciezka


def bufor_wydawcy(pub: str, rok: int, poz: int) -> str | None:
    for wzor in (f"{ZRODLA}/eli-sejm-pdf/*/{pub}_{rok}_{poz}.pdf",):
        trafienia = glob.glob(wzor)
        if trafienia:
            return trafienia[0]
    return None


def jeden(wiersz: tuple) -> dict:
    akt_id, eli, pub, rok, poz, typ, tytul, znakow_bazy, stan_na = wiersz
    wynik = {"akt_id": akt_id, "eli": eli, "typ": typ,
             "znakow_bazy": znakow_bazy,
             "stan_na": str(stan_na) if stan_na else ""}
    kat = katalog(pub, rok)
    plik_meta = f"{kat}/{poz}.json"
    try:
        if os.path.exists(plik_meta) and os.path.getsize(plik_meta) > 2:
            meta = json.load(open(plik_meta, encoding="utf-8"))
        else:
            meta = json.loads(pobierz(f"{API}/{pub}/{rok}/{poz}"))
            with open(plik_meta, "w", encoding="utf-8") as f:
                json.dump(meta, f, ensure_ascii=False)
    except Exception as blad:
        wynik["stan"] = "blad-metryki"
        wynik["blad"] = str(blad)[:120]
        return wynik

    wynik["obwieszczenia"] = [p["id"] for p in
                              (meta.get("references") or {}).get("Inf. o tekście jednolitym", [])]
    postacie = {t.get("type"): t.get("fileName") for t in (meta.get("texts") or [])}
    wynik["postacie"] = "".join(sorted(k for k in postacie if k))

    kandydaci = []

    if "H" in postacie:
        cel = f"{kat}/{poz}-H.html"
        try:
            lokalny = f"{ZRODLA}/eli-sejm-html/{pub}/{rok}/{poz}.html"
            if os.path.exists(lokalny):
                sciezka, skad = lokalny, "eli-sejm-html"
            else:
                if not os.path.exists(cel) or os.path.getsize(cel) < 100:
                    with open(cel, "wb") as f:
                        f.write(pobierz(f"{API}/{pub}/{rok}/{poz}/text.html"))
                sciezka, skad = cel, "pobrane-H"
            kandydaci.append(("H", skad, sciezka,
                              wydobyte(f"{kat}/{poz}-H.wydobyte.txt",
                                       lambda: z_html(sciezka))))
        except Exception as blad:
            wynik["blad_H"] = str(blad)[:120]

    # skan pozycji ściągamy dopiero wtedy, gdy postać HTML nie wystarcza:
    # nie ma jej, jest zaślepką, mówi o cudzej pozycji albo urywa się na
    # zapowiedzi załącznika. Skany bywają zszytymi tomami po kilkaset MB.
    tekst_h = kandydaci[0][3] if kandydaci else ""
    html_wystarcza = (
        bool(kandydaci)
        and niebiale(tekst_h) >= 300
        and zgodnosc_tytulu(tytul, tekst_h) >= 0.3
        and pozycja_dokumentu(tekst_h, str(poz))[0] != "obca-pozycja-przewaza"
        and not any(z in tekst_h[-400:] for z in ZAPOWIEDZ_ZALACZNIKA)
    )
    wynik["html_wystarcza"] = html_wystarcza

    if not html_wystarcza:
        if "O" in postacie:
            cel = f"{kat}/{poz}-O.pdf"
            zrodlo_o = bufor_wydawcy(pub, rok, poz)
            try:
                if zrodlo_o:
                    sciezka = zrodlo_o
                    skad = "bufor-wydawcy"
                else:
                    adres = f"{API}/{pub}/{rok}/{poz}/text/O/{postacie['O']}"
                    if not os.path.exists(cel) or os.path.getsize(cel) < 100:
                        rozmiar = objetosc(adres)
                        if rozmiar > LIMIT_SKANU:
                            wynik["skan_bajtow"] = rozmiar
                            wynik["skan_pominiety"] = "ponad-limitem"
                            raise StopIteration("skan ponad limitem")
                        with open(cel, "wb") as f:
                            f.write(pobierz(adres))
                    sciezka = cel
                    skad = "pobrane-O"
                kandydaci.append(("O", skad, sciezka,
                                  wydobyte(f"{kat}/{poz}-O.wydobyte.txt",
                                           lambda: z_pdf(sciezka))))
            except StopIteration:
                pass
            except Exception as blad:
                wynik["blad_O"] = str(blad)[:120]

    oceny = []
    for postac, skad, sciezka, tresc in kandydaci:
        znakow = niebiale(tresc)
        zgodny = zgodnosc_tytulu(tytul, tresc)
        rozklad, udzial = pozycja_dokumentu(tresc, str(poz))
        wynik[f"znakow_{postac}"] = znakow
        wynik[f"tytul_{postac}"] = round(zgodny, 2)
        wynik[f"pozycja_{postac}"] = rozklad
        if znakow < 300:
            continue
        if zgodny < 0.3:
            continue
        if rozklad == "obca-pozycja-przewaza":
            continue
        oceny.append((znakow, postac, skad, sciezka, tresc))

    if not oceny:
        powody = []
        for postac, _, _, tresc in kandydaci:
            if niebiale(tresc) < 300:
                powody.append(f"{postac}:bez-warstwy-tekstowej")
            elif zgodnosc_tytulu(tytul, tresc) < 0.3:
                powody.append(f"{postac}:tytul-niezgodny")
            else:
                powody.append(f"{postac}:obca-pozycja")
        wynik["stan"] = "wydawca-nie-oddaje-tekstu-ogloszonego"
        wynik["powod"] = ";".join(powody) or "brak-postaci-ogloszonej"
        return wynik

    # postać HTML jest czystsza — nie niesie nagłówków bieżących stron ani
    # szumu odczytu skanu — więc wygrywa wszędzie tam, gdzie wystarcza.
    # Gdy nie wystarcza, pierwszeństwo ma skan pozycji, choćby był krótszy:
    # to on niesie załącznik, na którego zapowiedzi HTML się urywa.
    skany = [o for o in oceny if o[1] == "O"]
    if html_wystarcza:
        najlepszy = next(o for o in oceny if o[1] == "H")
    elif skany:
        najlepszy = skany[0]
    else:
        najlepszy = max(oceny, key=lambda o: o[0])
    znakow, postac, skad, sciezka, tresc = najlepszy

    plik_tekstu = f"{kat}/{poz}-ogloszony.txt"
    with open(plik_tekstu, "w", encoding="utf-8") as f:
        f.write(tresc if tresc.endswith("\n") else tresc + "\n")
    wynik.update({"stan": "tekst-ogloszony-dostepny", "wybrana_postac": postac,
                  "zrodlo": os.path.relpath(sciezka, KORZEN),
                  "plik_tekstu": os.path.relpath(plik_tekstu, KORZEN),
                  "znakow_ogloszony": znakow})
    return wynik


def main() -> None:
    tryb = sys.argv[1] if len(sys.argv) > 1 else "probka"
    ile = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    con = psycopg.connect(os.environ["DANACO_LEX_DSN"])
    wiersze = material(con)
    print(f"materiał: {len(wiersze)} aktów")
    if tryb == "probka":
        import random
        random.seed(49)
        wiersze = random.sample(wiersze, min(ile, len(wiersze)))
        print(f"próbka losowa: {len(wiersze)}")

    czas = dt.datetime.now().replace(microsecond=0).isoformat()
    os.makedirs(POBRANE, exist_ok=True)
    with ThreadPoolExecutor(max_workers=WATKI) as pula:
        wyniki = []
        for i, w in enumerate(pula.map(jeden, wiersze), 1):
            wyniki.append(w)
            if i % 250 == 0:
                print(f"  {i}/{len(wiersze)}", flush=True)

    licznik = collections.Counter(w["stan"] for w in wyniki)
    for nazwa, liczba in licznik.most_common():
        print(f"  {nazwa:40s} {liczba:6d}  {liczba / len(wyniki) * 100:5.1f} %")
    postaci = collections.Counter(w.get("wybrana_postac") for w in wyniki
                                  if w["stan"] == "tekst-ogloszony-dostepny")
    print("wybrana postać:", dict(postaci))
    print("powody odmowy:", dict(collections.Counter(
        w.get("powod") for w in wyniki if w["stan"] != "tekst-ogloszony-dostepny")))

    nazwa_wykazu = WYKAZ if tryb == "pelny" else WYKAZ.replace(".tsv", "-probka.tsv")
    kolumny = ["akt_id", "eli", "typ", "stan", "wybrana_postac", "postacie",
               "znakow_bazy", "znakow_ogloszony", "znakow_O", "znakow_H",
               "tytul_O", "tytul_H", "pozycja_O", "pozycja_H", "stan_na",
               "zrodlo", "plik_tekstu", "powod", "blad", "blad_O", "blad_H",
               "skan_pominiety", "skan_bajtow", "html_wystarcza"]
    with open(nazwa_wykazu, "w", encoding="utf-8") as f:
        f.write("\t".join(kolumny + ["obwieszczenia"]) + "\n")
        for w in wyniki:
            pola = [str(w.get(k, "")) for k in kolumny]
            pola.append(",".join(w.get("obwieszczenia", [])))
            f.write("\t".join(p.replace("\t", " ") for p in pola) + "\n")
    print(f"wykaz: {nazwa_wykazu}")

    if tryb == "pelny":
        con.execute(
            "INSERT INTO wspolne.dziennik_biegow (etap, skrypt, start, koniec, "
            "wejscie, wyjscie, odrzucone, metryka, wynik) "
            "VALUES (%s, %s, %s, now(), %s, %s, %s, %s, %s)",
            (BIEG, "baza/naprawy/44_dociag_tekstu_ogloszonego.py", czas,
             len(wiersze), licznik["tekst-ogloszony-dostepny"],
             len(wyniki) - licznik["tekst-ogloszony-dostepny"],
             psycopg.types.json.Jsonb(
                 {"licznik": dict(licznik), "postaci": dict(postaci),
                  "opis": "dociąg tekstu ogłoszonego od wydawcy",
                  "pobrane": os.path.relpath(POBRANE, KORZEN),
                  "wykaz": os.path.relpath(nazwa_wykazu, KORZEN)}),
             "ok"))
        con.commit()


if __name__ == "__main__":
    main()
