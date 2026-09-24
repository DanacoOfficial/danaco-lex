#!/usr/bin/env python3
"""Czy pod nazwą pliku stoi ten dokument, który nazwa obiecuje — plik po pliku.

`kontrola/umowa_biblioteki.py` sprawdza postać pliku (metryczka, znacznik treści, wzór
nazwy). Ta kontrola sprawdza zawartość: czy nazwa, metryczka i treść mówią o tym samym
dokumencie i czy treść jest czytelnym tekstem. Świadkiem jest sama treść — pomiar nie
potrzebuje ani bazy, ani wykazów wydawców, których od 21.09.2026 nie ma.

Tożsamość:
  * akty — rok i pozycja z nazwy zgodne z `Oznaczenie`/`ELI`, katalog roku zgodny z nazwą,
    wyrazy tytułu z metryczki (dla prawa miejscowego: przedmiotu) obecne w nagłówku treści,
  * orzeczenia i interpretacje — sygnatura i data z nazwy zgodne z metryczką, sygnatura
    i data obecne w treści, instancja wynikająca z kodu repertorium zgodna z katalogiem
    (tylko dla kodów jednoznacznych),
  * komentarze — numer artykułu z metryczki obecny na początku treści.

Czytelność (każda gałąź): kodowanie UTF-8, język treści, udział polskich liter, znaki
zastępcze, ślady podwójnego kodowania, znaczniki HTML, „$” w miejscu „§”, niewypełnione
wzory, pieczęć podpisu elektronicznego na początku treści. Do tego odcisk treści każdego
pliku — ta sama treść pod dwiema nazwami znaczy, że co najmniej jedna nazwa jest nie ta.

Pomiar, nie naprawa: liczby na wyjściu, wykaz wad i odciski w katalogu biegów
(`baza/miejsca.py`, podkatalog `tozsamosc`).

    python-lex kontrola/tozsamosc_plikow.py
    python-lex kontrola/tozsamosc_plikow.py --galaz orzeczenia --procesy 16
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("miejsca", KORZEN / "baza" / "miejsca.py")
miejsca = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(miejsca)

BIBLIOTEKA = KORZEN / "zrodla_biblioteka"
GALEZIE = ("akty", "orzeczenia", "interpretacje-podatkowe", "komentarze",
           "linie-orzecznicze", "wzory-pism", "pismiennictwo")
WYNIKI = miejsca.katalog_roboczy("tozsamosc")

ZNACZNIK_TRESCI = "\nTreść:"
ZNACZNIK_ORYGINALU = "\nTreść oryginalna ("
BRAK_TRESCI = "Treści nie ma u źródła"
GLOWA = 20_000
OKNO_TYTULU = 8_000

W_METRYKA = re.compile(r"^([A-ZĄĆĘŁŃÓŚŹŻ][^:\n]{0,40}):[ \t]?(.*)$", re.MULTILINE)
W_WYRAZ = re.compile(r"[0-9a-ząćęłńóśźżäöüéèàâçêëîïôûùÿœæß]+")
W_TYTUL_WYRAZ = re.compile(r"[0-9a-ząćęłńóśźż]{4,}")
W_NIE_ALNUM = re.compile(r"[^0-9a-ząćęłńóśźż]+")
W_LITERY = re.compile(r"[^\W\d_]", re.UNICODE)
W_HTML = re.compile(r"</?(?:p|div|span|br|td|tr|table|a|b|i|strong|em|font|li|ul)\b[^>]{0,200}>", re.IGNORECASE)
W_DOLAR = re.compile(r"(?:^|\s)\$\s?\d+[a-z]?\.?(?=\s)", re.MULTILINE)
W_POLE_WZORU = re.compile(r"\{\{\s*[A-Za-ząćęłńóśźżĄĆĘŁŃÓŚŹŻ_.]+\s*\}\}|\$\{[A-Za-z_.]+\}|\$data\b")
W_NAZWA_SYGN = re.compile(r"^(.+?)_(\d{4}-\d{2}-\d{2}|bez-daty)(?:_(.+))?$")
W_NAZWA_AKTU = re.compile(r"^(.+)_(\d{4})_([^_]+)$")
W_NAZWA_UE = re.compile(r"^DzUrzUE_(\d{4})_(.+)$")
# Sygnatura w nagłówku treści — świadek silniejszy niż sama obecność sygnatury z metryczki:
# inna sygnatura na początku treści znaczy, że pod nazwą stoi inne orzeczenie.
W_SYGN_NAGLOWEK = re.compile(
    r"sygn\.?\s*(?:akt)?\s*:?\s*([IVXL]+\s+[A-Za-z]+(?:/[A-Za-z]+)?\s+\d+/\d+)", re.IGNORECASE)
W_ROK_POZ = re.compile(r"(\d{4}).*?poz\.\s*(\d+)", re.IGNORECASE | re.DOTALL)

# Ślady postaci źródła, nie wady tożsamości: pieczęć podpisu elektronicznego przed treścią
# stoi w każdym dzienniku wojewódzkim z PDF-a, drzewo nawigacji jest świadomie zostawione
# (naprawa 133), a brak sygnatury albo daty w treści to postać wielu portali — treść bywa
# samym uzasadnieniem bez nagłówka. Liczone osobno, żeby nie zagłuszały wad.
SLADY = {"pieczec-podpisu-na-poczatku", "drzewo-nawigacji", "sygnatura-nieobecna-w-tresci",
         "data-nieobecna-w-tresci"}
POLSKIE = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
PODWOJNE_KODOWANIE = ("Ä…", "Ä™", "Ä‡", "Ĺ‚", "Ĺ›", "Ĺş", "Ăł", "Ã³", "Å‚", "Å›", "Å¼", "Ä\u0099", "â€ž", "â€\u009d")
SLOWA = {
    "pl": {"się", "nie", "jest", "oraz", "przez", "dla", "lub", "który", "która", "które",
           "że", "na", "do", "od", "ze", "art", "ust", "pkt", "w", "z", "i", "sąd", "został"},
    "en": {"the", "of", "and", "in", "is", "that", "for", "which", "by", "be", "this", "with",
           "was", "were", "applicant", "court"},
    "fr": {"le", "la", "les", "des", "et", "du", "une", "que", "dans", "est", "pour", "par",
           "qui", "aux", "sur", "requérant", "requérante"},
    "de": {"der", "die", "und", "das", "den", "von", "zu", "mit", "ist", "des", "nicht", "dem",
           "für", "auf"},
}
MIESIACE = ("stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia",
            "września", "października", "listopada", "grudnia")

# Kody repertorium, które wskazują instancję jednoznacznie. Wielkość liter rozróżnia
# kody: „KZ” to Sąd Najwyższy, „Kz” — sąd okręgowy. Kodów pierwszej instancji wspólnych
# dla sądów rejonowych i okręgowych („C”, „K”, „P”) nie ma tu celowo.
KODY_SN = {"CSK", "CNP", "CZ", "CO", "CZP", "CKN", "CKU", "CRN", "CN", "CNPP", "CSKP", "PK",
           "PZ", "PZP", "PKN", "PKU", "PRN", "UK", "UZ", "UZP", "UKN", "UKU", "URN", "KK", "KZ",
           "KO", "KS", "KZP", "KRN", "KN", "KP", "KSP", "SNO", "SNP", "SDI", "NSK", "NO", "NZP",
           "NSNc", "NSNk", "NSNu", "NSNp", "NSZP", "NW", "BSA", "RN", "ZP", "IZP", "CZN"}
KODY_NSA = {"FSK", "OSK", "GSK", "FZ", "OZ", "GZ", "FPS", "OPS", "GPS", "FW", "OW", "GW"}
KODY_SA = {"ACa", "ACz", "AKa", "AKz", "AKo", "APa", "APz", "AUa", "AUz", "AGa", "AGz", "ACr",
           "AKzw", "ACo", "AGo", "APo", "AUo"}
# „Gz” poza wykazem: sąd okręgowy tak oznacza zażalenia gospodarcze, a źródła zapisują
# tak samo zażalenia NSA („I GZ”) — kod jest niejednoznaczny.
KODY_SO = {"Ca", "Cz", "Ka", "Kz", "Pa", "Pz", "Ua", "Uz", "Ga", "Kzw"}
KODY_SR = {"W", "RC", "RNs", "Nsm", "Nkd", "RCps"}
W_SYGN_SADU = re.compile(r"^(?:[IVXL]+\s+)?([A-Za-z]+(?:/[A-Za-z]+)?)\s+\d+/\d+")


def normuj(tekst: str) -> str:
    """Małe litery, przeniesienia wyrazu sklejone, białe znaki ściśnięte do spacji."""
    tekst = tekst.replace("\u00ad", "").replace("-\n", "")
    return " ".join(tekst.split()).lower()


def bez_ogonkow(tekst: str) -> str:
    return tekst.translate(str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ"))


def alnum(tekst: str) -> str:
    return W_NIE_ALNUM.sub("", tekst.lower())


def metryczka(tekst: str) -> tuple[dict[str, str], str, str]:
    """Rozkłada plik na metryczkę, tezę i treść. Plik bez znacznika treści ma pustą metryczkę."""
    poz = tekst.find(ZNACZNIK_TRESCI)
    if poz < 0:
        return {}, "", tekst
    glowa = tekst[:poz]
    tresc = tekst[poz + len(ZNACZNIK_TRESCI):].lstrip("\n")
    teza = ""
    t = glowa.find("\nTeza:")
    if t >= 0:
        teza = glowa[t + 6:].strip()
        glowa = glowa[:t]
    meta = {k.strip(): v.strip() for k, v in W_METRYKA.findall(glowa)}
    return meta, teza, tresc


def jezyk(glowa: str) -> str:
    licz = Counter()
    for w in W_WYRAZ.findall(glowa.lower()):
        for j, zbior in SLOWA.items():
            if w in zbior:
                licz[j] += 1
    if not licz:
        return "nieustalony"
    (j1, n1), *reszta = licz.most_common(2) + [("", 0)]
    n2 = reszta[0][1]
    if n1 < 10 or n1 < 2 * n2:
        return "nieustalony"
    return j1


def czytelnosc(tresc: str, wady: list[tuple[str, str]], z_jezykiem: bool = True) -> None:
    # Plik z przekładem niesie pod przekładem oryginał (baza/tlumaczenie/wstaw_tlumaczenia.py);
    # czytelność i język mierzy się na treści, którą plik podaje jako swoją — na przekładzie.
    tresc = tresc.split(ZNACZNIK_ORYGINALU, 1)[0]
    glowa = tresc[:GLOWA]
    zast = tresc.count("\ufffd")
    if zast >= 20 or (zast and zast > len(tresc) * 0.005):
        wady.append(("znaki-zastepcze", str(zast)))
    podw = sum(glowa.count(z) for z in PODWOJNE_KODOWANIE)
    if podw >= 5:
        wady.append(("podwojne-kodowanie", str(podw)))
    html = len(W_HTML.findall(glowa)) + glowa.count("&nbsp;") + glowa.count("&amp;")
    if html >= 5:
        wady.append(("znaczniki-html", str(html)))
    if "§" not in tresc:
        dolar = len(W_DOLAR.findall(glowa))
        if dolar >= 2:
            wady.append(("dolar-zamiast-paragrafu", str(dolar)))
    # Pole wzoru bez wartości („{{nazwa}}”, „${data}”, „$data”); wzór matematyczny w TeX-u
    # („{{C_n } \\over {C_i }}”) wzorem pisma nie jest.
    if W_POLE_WZORU.search(glowa):
        wady.append(("wzor-niewypelniony", ""))
    if "Elektronicznie podpisany" in tresc[:400]:
        wady.append(("pieczec-podpisu-na-poczatku", ""))
    if "var tree" in tresc:
        wady.append(("drzewo-nawigacji", ""))
    if not z_jezykiem or len(glowa) < 300:
        return
    j = jezyk(glowa)
    if j == "nieustalony" and len(glowa) < 3000:
        return
    if j != "pl":
        wady.append((f"jezyk-{j}", ""))
        return
    if len(glowa) >= 2000:
        litery = len(W_LITERY.findall(glowa))
        pl = sum(1 for z in glowa if z in POLSKIE)
        if litery and pl / litery < 0.003:
            wady.append(("bez-polskich-liter", f"{pl}/{litery}"))


def tytul_w_tresci(tytul: str, tresc: str) -> float | None:
    wyrazy = set(W_TYTUL_WYRAZ.findall(normuj(tytul)))
    if len(wyrazy) < 3:
        return None
    okno = normuj(tresc[:OKNO_TYTULU])
    return sum(1 for w in wyrazy if w in okno) / len(wyrazy)


def zbadaj_akt(sciezka: str, czesci: tuple[str, ...], meta: dict[str, str], tresc: str,
               wady: list[tuple[str, str]], miary: Counter) -> None:
    publikator = czesci[1]
    stem = czesci[-1][:-4]
    m = (W_NAZWA_UE if publikator == "dziennik-urzedowy-unii-europejskiej" else W_NAZWA_AKTU).match(stem)
    if m and publikator == "dziennik-urzedowy-unii-europejskiej":
        m_rok, m_poz = m.groups()
    if not m:
        if publikator != "samorzady-zawodowe":
            wady.append(("nazwa-poza-wzorem", stem))
        rok = poz = None
    else:
        rok, poz = (m_rok, m_poz) if publikator == "dziennik-urzedowy-unii-europejskiej" else m.groups()[1:]
        if publikator != "samorzady-zawodowe" and czesci[-2] != rok:
            wady.append(("rok-katalogu-inny-niz-w-nazwie", czesci[-2]))
    ozn = meta.get("Oznaczenie", "")
    eli = meta.get("ELI", "")
    if publikator in ("dziennik-ustaw", "monitor-polski") and rok:
        pref = "DU" if publikator == "dziennik-ustaw" else "MP"
        if not ozn and not eli:
            wady.append(("metryczka-bez-oznaczenia", ""))
        elif eli:
            if eli != f"{pref}/{rok}/{poz}":
                wady.append(("metryczka-inna-pozycja", eli))
        else:
            mm = W_ROK_POZ.search(ozn)
            if not mm or (mm.group(1), mm.group(2)) != (rok, poz):
                wady.append(("metryczka-inna-pozycja", ozn))
    elif publikator == "dziennik-urzedowy-unii-europejskiej" and m:
        if alnum(ozn) != alnum(poz):
            wady.append(("metryczka-inna-pozycja", ozn))
    elif publikator == "samorzady-zawodowe":
        if ozn and ozn != stem:
            wady.append(("metryczka-inna-pozycja", ozn))
    elif rok and not ozn:
        wady.append(("metryczka-bez-oznaczenia", ""))
    elif rok:
        # Do 2011 dzienniki numerowały pozycje w obrębie numeru: nazwa niesie „<nr>-<poz>”.
        nr, _, poz_sama = poz.rpartition("-")
        mm = W_ROK_POZ.search(ozn)
        mnr = re.search(r"\bnr\s*(\d+)", ozn, re.IGNORECASE)
        zgodna = mm and (mm.group(1), mm.group(2)) == (rok, poz_sama) and not (
            nr and mnr and mnr.group(1) != nr)
        # Metryczka niepełna (z samej nazwy) powtarza oznaczenie z nazwy dosłownie, a dzienniki
        # resortowe zapisują pozycję po kropce: „DZ. URZ. Min. Zdr. 2018.92”, „… 2010.15.21”.
        if not zgodna and f"poz. {poz}" not in ozn and not re.search(
                rf"\b{rok}\.(?:\d+\.)?{re.escape(poz_sama)}\b", ozn):
            wady.append(("metryczka-inna-pozycja", ozn))
        if publikator == "dzienniki-urzedowe-wojewodztw":
            woj = stem.split("_", 1)[0].split("-", 1)[1]
            z_metryczki = bez_ogonkow(meta.get("Województwo", woj).lower())
            if czesci[2] != woj or z_metryczki != woj:
                wady.append(("wojewodztwo-inne", meta.get("Województwo", "")))
    if publikator == "dzienniki-urzedowe-wojewodztw":
        tytul = meta.get("Przedmiot", "")
    else:
        tytul = meta.get("Tytuł", "")
        if "#" in tytul:
            # Artykuł traktatu: tytuł to ścieżka w hierarchii, treść niesie tylko ostatni człon.
            tytul = tytul.rsplit("#", 1)[-1]
    udzial = tytul_w_tresci(tytul, tresc) if tytul else None
    if udzial is None:
        miary["tytul-nie-do-sprawdzenia"] += 1
        return
    kosz = min(int(udzial * 10), 9)
    miary[f"tytul-w-tresci-{kosz}0%"] += 1
    if udzial < 0.5:
        poz_w_tresci = bool(poz and re.search(rf"poz\.\s*{re.escape(poz)}\b", tresc[:4000], re.IGNORECASE))
        wady.append(("tytul-nieobecny-w-tresci" + ("-poz-jest" if poz_w_tresci else ""),
                     f"{udzial:.2f}"))


def instancja_z_sygnatury(sygn: str, data: str) -> str | None:
    s = sygn.strip()
    if s.startswith("KIO"):
        return "krajowa-izba-odwolawcza"
    if re.match(r"^[CTF][-‑–]\d+/\d+", s):
        return "trybunal-sprawiedliwosci-ue"
    if re.match(r"^\d+/\d+$", s):
        # Sam numer i rok nosi skarga do ETPCz, ale też dawne wyroki KIO — niejednoznaczne.
        return None
    # „W” bez numeru wydziału to uchwała wykładnicza Trybunału sprzed 1997 r.
    m = re.match(r"^(K|P|SK|U|Kp|Ts|Tw|Kpt|Pp|Tp|W)\.?\s+\d+/\d+", s)
    if m:
        return "trybunal-konstytucyjny"
    m = W_SYGN_SADU.match(s)
    if not m:
        return None
    kod = m.group(1)
    if kod.startswith(("SA/", "SAB/", "SAN/")):
        return "wojewodzkie-sady-administracyjne" if data >= "2004-01-01" else "naczelny-sad-administracyjny"
    if kod in KODY_NSA:
        return "naczelny-sad-administracyjny"
    if kod in KODY_SN:
        return "sad-najwyzszy"
    if kod in KODY_SA:
        return "sady-apelacyjne"
    if kod in KODY_SO:
        return "sady-okregowe"
    if kod in KODY_SR:
        return "sady-rejonowe"
    return None


def formy_daty(data: str) -> list[str]:
    r, m, d = data.split("-")
    mi, di = int(m), int(d)
    return [f"{di} {MIESIACE[mi - 1]} {r}", f"{d} {MIESIACE[mi - 1]} {r}", f"{d}.{m}.{r}",
            f"{di}.{m}.{r}", f"{di}.{mi}.{r}", data, f"{d}-{m}-{r}", f"{di} {MIESIACE[mi - 1][:3]}"]


def zbadaj_sygnature(czesci: tuple[str, ...], meta: dict[str, str], teza: str, tresc: str,
                     wady: list[tuple[str, str]], miary: Counter) -> None:
    galaz = czesci[0]
    stem = czesci[-1][:-4]
    m = W_NAZWA_SYGN.match(stem)
    if not m:
        wady.append(("nazwa-poza-wzorem", stem))
        return
    sygn_nazwa, data, _ = m.groups()
    bez_tresci = tresc.lstrip().startswith(BRAK_TRESCI)
    if bez_tresci:
        miary["tylko-teza-albo-metryczka"] += 1
        if "tezą" in tresc[:120] and len(teza) < 20:
            wady.append(("teza-pusta", ""))
    if data != "bez-daty" and not (1 <= int(data[5:7]) <= 12 and 1 <= int(data[8:10]) <= 31):
        wady.append(("data-niemozliwa", data))
        data = "bez-daty"
    rok_kat = czesci[-2]
    if data != "bez-daty" and rok_kat != data[:4]:
        wady.append(("rok-katalogu-inny-niz-data", rok_kat))
    if meta.get("Data") and data != "bez-daty" and meta["Data"] != data:
        wady.append(("data-nazwa-metryczka", meta["Data"]))
    if sygn_nazwa == "bez-sygnatury":
        miary["bez-sygnatury"] += 1
        return
    sygn = meta.get("Sygnatura", "")
    if not sygn:
        wady.append(("metryczka-bez-sygnatury", ""))
    elif alnum(sygn) != alnum(sygn_nazwa.replace("_", " ")):
        wady.append(("sygnatura-nazwa-metryczka", sygn))
    sygn = sygn or sygn_nazwa.replace("_", " ")
    if galaz == "orzeczenia":
        oczekiwana = instancja_z_sygnatury(sygn, data)
        if oczekiwana is None:
            miary["instancja-kod-niejednoznaczny"] += 1
        elif oczekiwana != czesci[1]:
            wady.append((f"instancja-z-sygnatury:{oczekiwana}", sygn))
        else:
            miary["instancja-zgodna"] += 1
    if bez_tresci or len(tresc) < 500:
        return
    # Tylko pierwsza wzmianka o sygnaturze i tylko na początku treści: dalej wyrok
    # odwoławczy cytuje sygnaturę sprawy z pierwszej instancji.
    pierwsza = tresc.lower().find("sygn", 0, 200)
    naglowek = W_SYGN_NAGLOWEK.match(tresc, pierwsza) if pierwsza >= 0 else None
    if naglowek and galaz == "orzeczenia":
        a, b = alnum(naglowek.group(1)), alnum(sygn)
        if not (a.startswith(b) or b.startswith(a)):
            wady.append(("inna-sygnatura-w-naglowku-tresci", f"{sygn} | {naglowek.group(1)}"))
    organ = meta.get("Organ", "")
    if galaz == "interpretacje-podatkowe" and organ:
        wyrazy = set(W_TYTUL_WYRAZ.findall(normuj(organ)))
        okno = normuj(tresc[:6000]) + " " + normuj(tresc[-3000:])
        if len(wyrazy) >= 2 and sum(1 for w in wyrazy if w in okno) / len(wyrazy) < 0.6:
            wady.append(("organ-nieobecny-w-tresci", organ))
    s = alnum(sygn)
    if len(s) >= 4:
        if s in alnum(tresc[:5000]) or s in alnum(tresc):
            miary["sygnatura-w-tresci"] += 1
        else:
            wady.append(("sygnatura-nieobecna-w-tresci", sygn))
    if data != "bez-daty":
        t = normuj(tresc[:30_000])
        if any(f in t for f in formy_daty(data)):
            miary["data-w-tresci"] += 1
        else:
            wady.append(("data-nieobecna-w-tresci", data))


def zbadaj_komentarz(meta: dict[str, str], tresc: str, wady: list[tuple[str, str]],
                     miary: Counter) -> None:
    art = meta.get("Artykuł", "").strip()
    if not art:
        # Wstęp, wykaz skrótów i komentarz ogólny stoją jawnie bez artykułu — to postać, nie wada.
        miary["komentarz-bez-artykulu-jawnie"] += 1
        return
    # Indeks górny w numerze („125_4” = art. 125⁴) tekst oddaje sklejony: „Art. 1254.”.
    # Rozporządzenia komentuje się paragrafami („§ 12”), nie artykułami.
    numer = art.lower().replace("_", "")
    if re.search(rf"(?:art\.|§)\s*{re.escape(numer)}(?![0-9])", normuj(tresc[:5000])):
        return
    # Komentarz zaczynający się od tezy albo tekstu bez nagłówka to postać, nie wada; wadą jest
    # nagłówek innego artykułu na początku treści.
    inny = re.match(r"(?:art\.|§)\s*(\d+[a-z]*)", normuj(tresc[:300]))
    if inny and inny.group(1) != numer:
        wady.append(("artykul-inny-niz-w-metryczce", f"{art} / {inny.group(1)}"))
    else:
        miary["komentarz-bez-naglowka-artykulu"] += 1


def kategoria(czesci: tuple[str, ...]) -> str:
    if czesci[0] in ("akty", "orzeczenia", "pismiennictwo") and len(czesci) > 2:
        return f"{czesci[0]}/{czesci[1]}"
    return czesci[0]


# Polskie litery z kodowania 1250 odczytane jako Latin-1 („uchwa³y”, „okreœlenia”).
ZEPSUTE_W_METRYCZCE = set("³¹¿œæñêŸ¥Œ£")


def zbadaj_katalog(katalog: str) -> tuple[dict, list[str], list[str]]:
    liczby: dict[str, Counter] = defaultdict(Counter)
    wiersze: list[str] = []
    odciski: list[str] = []
    for wpis in os.scandir(katalog):
        if not wpis.is_file(follow_symlinks=False):
            continue
        sciezka = wpis.path
        wzgl = os.path.relpath(sciezka, BIBLIOTEKA)
        czesci = tuple(wzgl.split(os.sep))
        kat = kategoria(czesci)
        miary = liczby[kat]
        miary["plikow"] += 1
        with open(sciezka, "rb") as f:
            surowe = f.read()
        wady: list[tuple[str, str]] = []
        try:
            tekst = surowe.decode("utf-8")
        except UnicodeDecodeError:
            wady.append(("kodowanie-nie-utf8", ""))
            tekst = surowe.decode("utf-8", errors="replace")
        galaz = czesci[0]
        if galaz == "pismiennictwo":
            meta, teza, tresc = {}, "", tekst
        else:
            meta, teza, tresc = metryczka(tekst)
            if not meta:
                wady.append(("brak-metryczki-albo-znacznika-tresci", ""))
            elif any(z in ZEPSUTE_W_METRYCZCE for v in meta.values() for z in v):
                wady.append(("metryczka-zepsute-polskie-litery", ""))
        bez_tresci = tresc.lstrip().startswith(BRAK_TRESCI)
        if not bez_tresci:
            if len(tresc.strip()) < 200:
                wady.append(("tresc-krotsza-niz-200-znakow", str(len(tresc.strip()))))
            czytelnosc(tresc, wady)
        if galaz == "akty":
            zbadaj_akt(sciezka, czesci, meta, tresc, wady, miary)
        elif galaz in ("orzeczenia", "interpretacje-podatkowe"):
            zbadaj_sygnature(czesci, meta, teza, tresc, wady, miary)
        elif galaz == "komentarze":
            zbadaj_komentarz(meta, tresc, wady, miary)
        if not bez_tresci and len(tresc) >= 200:
            b = tresc.encode("utf-8").translate(None, b" \t\r\n\x0b\x0c")
            odciski.append(f"{hashlib.blake2b(b, digest_size=12).hexdigest()}\t{wzgl}")
        prawdziwe = 0
        for kod, opis in wady:
            if kod in SLADY:
                miary[f"slad:{kod}"] += 1
            else:
                miary[f"wada:{kod}"] += 1
                prawdziwe += 1
            wiersze.append(f"{wzgl}\t{kod}\t{opis}")
        if not prawdziwe:
            miary["bez-uwag"] += 1
    return {k: dict(v) for k, v in liczby.items()}, wiersze, odciski


def katalogi(galezie: tuple[str, ...]) -> list[str]:
    wynik = []
    for g in galezie:
        for korzen, podkatalogi, pliki in os.walk(BIBLIOTEKA / g):
            if pliki:
                wynik.append(korzen)
    return wynik


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--galaz", action="append", choices=GALEZIE)
    a.add_argument("--procesy", type=int, default=16)
    arg = a.parse_args()
    galezie = tuple(arg.galaz or GALEZIE)
    lista = katalogi(galezie)
    razem: dict[str, Counter] = defaultdict(Counter)
    przyrostek = "" if not arg.galaz else "-" + "-".join(galezie)
    plik_wad = WYNIKI / f"WADY{przyrostek}.tsv"
    plik_odc = WYNIKI / f"ODCISKI{przyrostek}.tsv"
    with open(plik_wad, "w", encoding="utf-8") as fw, open(plik_odc, "w", encoding="utf-8") as fo, \
            ProcessPoolExecutor(arg.procesy) as pula:
        zadania = [pula.submit(zbadaj_katalog, k) for k in lista]
        for i, z in enumerate(as_completed(zadania), 1):
            liczby, wiersze, odciski = z.result()
            for kat, c in liczby.items():
                razem[kat].update(c)
            if wiersze:
                fw.write("\n".join(wiersze) + "\n")
            if odciski:
                fo.write("\n".join(odciski) + "\n")
            if i % 500 == 0:
                print(f"… {i}/{len(lista)} katalogów", flush=True)
    wynik = {kat: dict(sorted(c.items())) for kat, c in sorted(razem.items())}
    (WYNIKI / f"PODSUMOWANIE{przyrostek}.json").write_text(
        json.dumps(wynik, ensure_ascii=False, indent=1), encoding="utf-8")
    for kat, c in wynik.items():
        print(f"\n{kat}: plików {c.get('plikow', 0):,}, bez uwag {c.get('bez-uwag', 0):,}".replace(",", " "))
        for k, v in c.items():
            if k not in ("plikow", "bez-uwag"):
                print(f"  {k}: {v:,}".replace(",", " "))
    print(f"\nwykaz wad: {plik_wad}\nodciski: {plik_odc}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
