"""Etap 2 gałęzi wersjonowania: daty na poziomie PRZEPISU z tekstów ujednoliconych.

Teksty w zrodla/01-akty-prawne/eli-U to pliki PDF Kancelarii Sejmu. Część z nich niesie
przy przepisie odnośnik postaci „W brzmieniu ustalonym przez art. 4 pkt 1 ustawy z dnia
6 marca 2018 r. (Dz. U. poz. 650), która weszła w życie z dniem 30 kwietnia 2018 r.".
Taki odnośnik jest jedynym miejscem w całym materiale, gdzie data zmiany stoi przy
konkretnej jednostce redakcyjnej, a nie przy całym akcie.

Kotwiczenie odnośnika: w treści odnośnik jest wydrukowany jako indeks górny sklejony
z poprzednim znakiem („Art. 4.1)", „2.3)", „4500 zł2)"). Wzorzec wymaga więc, by cyfrę
poprzedzał znak niebędący spacją ani cyfrą — inaczej złapalibyśmy numerację wyliczeń
(„1) prowadzenie działalności") i końcówki publikatorów („poz. 1808)").
"""

import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reguly_osi_czasu as reg

MIESIACE = {
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5, "czerwca": 6,
    "lipca": 7, "sierpnia": 8, "września": 9, "wrzesnia": 9, "października": 10,
    "pazdziernika": 10, "listopada": 11, "grudnia": 12,
}
_NAZWY = "|".join(sorted(MIESIACE, key=len, reverse=True))

# Czasowniki otwierające odnośnik nowelizacyjny. Wymagamy ich, bo sam wzorzec „N)" na
# początku wiersza łapie też numerację wyliczeń wewnątrz przepisu — a ta jest w każdym
# akcie i dałaby tysiące fałszywych odnośników.
RE_ODNOSNIK_ZMIANY = re.compile(
    r"^(?:W brzmieniu ustalonym|W brzmieniu nadanym|Dodan[ye]|Dodany,|Uchylon[yae]|"
    r"Ze zmian[ąa] wprowadzon[ąa]|Wprowadzenie do wyliczenia w brzmieniu|"
    r"Oznaczenie .{0,60} w brzmieniu|Zdanie .{0,40} w brzmieniu|"
    r"Cz[ęe][śs][ćc] wsp[óo]lna .{0,40} w brzmieniu|"
    r"Przez .{0,60} dodan|Tytu[łl] .{0,60} w brzmieniu|"
    r"Nag[łl][óo]wek .{0,60} w brzmieniu)",
    re.IGNORECASE,
)
RE_ODNOSNIK_OBECNIE = re.compile(r"^(?:Obecnie|Na podstawie|Zgodnie z)", re.IGNORECASE)

RE_START_ODNOSNIKA = re.compile(r"^\s{0,10}(\d{1,3})\)\s*(.*)$")

# Siła dopasowania definicji odnośnika; wyższa wygrywa z zapisaną wcześniej.
RANGA_ODNOSNIKA = {None: 0, "cytujacy akt": 1, "objasniajacy": 2,
                   "odnosnik z data wejscia": 3, "nowelizacyjny": 4}
RE_DATA_WEJSCIA = re.compile(
    r"w\s+życie\s+z\s+dniem\s+(\d{1,2})\s+(" + _NAZWY + r")\s+((?:19|20)\d{2})", re.IGNORECASE)
RE_PUBLIKATOR = re.compile(
    r"\(\s*Dz\.\s*U\.\s*(?:z\s+(?P<rok>(?:19|20)\d{2})\s*r\.\s*)?(?:Nr\s+\d+,\s*)?poz\.\s*(?P<poz>\d+)")
RE_ROK_USTAWY = re.compile(r"z\s+dnia\s+\d{1,2}\s+(?:" + _NAZWY + r")\s+((?:19|20)\d{2})\s*r\.")
# Odesłanie bywa zapisane inaczej niż „o której mowa w odnośniku 10": spotyka się
# „w zdaniu pierwszym odnośnika 17" i „odnośnika nr 1". Kotwicą jest samo słowo
# „odnośnik" z numerem, bo tylko ono jest w każdej z tych postaci.
RE_ODESLANIE = re.compile(r"odno[śs]nik[au]?\s+(?:nr\s+)?(\d{1,3})", re.IGNORECASE)
# Część odnośników sama nazywa zmienianą jednostkę („Dodany ust. 1aa w art. 20 wejdzie
# w życie…"). To wskazanie jest pewniejsze od kotwiczenia po indeksie górnym, bo nie
# zależy od tego, jak pdftotext ułożył indeks w wierszu — bierzemy je w pierwszej kolejności.
RE_JEDNOSTKA_Z_ODNOSNIKA = re.compile(
    r"^.{0,90}?\bart\.\s*(\d+[a-z]*)\b", re.IGNORECASE)
RE_USTEP_Z_ODNOSNIKA = re.compile(r"^.{0,60}?\b(?:ust\.|§)\s*(\d+[a-z]*)\b", re.IGNORECASE)

RE_ARTYKUL = re.compile(r"^\s*Art\.\s*(\d+[a-z]*)\s*\.")
RE_PARAGRAF_JAKO_ARTYKUL = re.compile(r"^\s*§\s*(\d+[a-z]*)\s*\.")
RE_PARAGRAF_W_WIERSZU = re.compile(r"§\s*(\d+[a-z]*)\s*\.")
RE_USTEP = re.compile(r"^\s*(\d{1,3}[a-z]*)\s*\.(?:\d{1,3}\))?\s")
RE_MARKER = re.compile(r"(?<=[^\s\d])(\d{1,3})\)")
# W części plików pdftotext wyrzuca indeks górny do osobnego wiersza („      14)"),
# bo w PDF stoi wyżej niż linia bazowa. Taki wiersz jest kotwicą tak samo jak indeks
# sklejony ze słowem; wiersze zajęte przez definicje odnośników są już odsiane wcześniej.
RE_MARKER_SAMOTNY = re.compile(r"^\s*(\d{1,3})\)\s*$")

# Śmieci strony: nagłówek wydawcy, numer strony, data wydruku. Nie wolno ich czytać ani
# jako treści przepisu, ani jako odnośnika, bo rozrywają ciągłość numeracji artykułów.
RE_SMIECI = re.compile(
    r"^\s*(?:©Kancelaria Sejmu|Kancelaria Sejmu|Dziennik Ustaw|Monitor Polski|"
    r"[-–—\s]*\d{1,4}[-–—\s]*$|\d{4}-\d{2}-\d{2}\s*$|\d{2}\.\d{2}\.\d{4}\s*$|"
    r"Poz\.\s*\d+\s*$|s\.\s*\d+/\d+\s*$)")


def tekst_pdf(sciezka):
    wynik = subprocess.run(["pdftotext", "-layout", sciezka, "-"],
                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    # Czytamy bajty i dzielimy po b"\n": splitlines() łamie także na U+0085 i U+2028,
    # które pdftotext wypuszcza z tekstów przeniesionych ze skanów.
    return [w.decode("utf-8", "replace") for w in wynik.stdout.split(b"\n")]


def data_z_tekstu(tekst):
    """Ostatnia data wejścia w życie w odnośniku. Ostatnia, a nie pierwsza, bo przy
    odroczonym wejściu w życie samego przepisu odnośnik ma dwie daty: najpierw dzień
    wejścia w życie całej nowelizacji, potem dzień skutku dla tego przepisu."""
    trafienia = RE_DATA_WEJSCIA.findall(tekst)
    if not trafienia:
        return None
    d, m, r = trafienia[-1]
    return "%04d-%02d-%02d" % (int(r), MIESIACE[m.lower()], int(d))


def akt_z_tekstu(tekst):
    m = RE_PUBLIKATOR.search(tekst)
    if not m:
        return None, None
    poz = int(m.group("poz"))
    rok = m.group("rok")
    if rok:
        return "DU/%s/%d" % (rok, poz), "publikator z rokiem"
    # „(Dz. U. poz. 650)" bez roku znaczy rocznik zgodny z rokiem uchwalenia ustawy
    # wskazanej w tym samym odnośniku. Zapisujemy to jako niższą pewność i sprawdzamy
    # istnienie pozycji w rejestrze — jeśli jej nie ma, nie zgadujemy dalej.
    mr = RE_ROK_USTAWY.search(tekst)
    if mr:
        return "DU/%s/%d" % (mr.group(1), poz), "publikator bez roku, rok z daty ustawy"
    return None, None


def zbierz_odnosniki(wiersze):
    """Zwraca (odnosniki, indeksy_wierszy_odnosnikow).

    odnosniki: numer -> {"tekst", "rodzaj"}. Definicję bierzemy pierwszą, bo numeracja
    odnośników w tekście Kancelarii Sejmu biegnie przez cały akt i nie powtarza się;
    powtórzone dopasowanie to numeracja wyliczenia, nie druga definicja.
    """
    odnosniki = {}
    zajete = set()
    i = 0
    while i < len(wiersze):
        m = RE_START_ODNOSNIKA.match(wiersze[i])
        if not m:
            i += 1
            continue
        numer = int(m.group(1))
        czesci = [m.group(2).strip()]
        indeksy = [i]
        j = i + 1
        while j < len(wiersze) and len(czesci) < 7:
            nast = wiersze[j]
            if (RE_START_ODNOSNIKA.match(nast) or RE_ARTYKUL.match(nast)
                    or RE_PARAGRAF_JAKO_ARTYKUL.match(nast)):
                break
            if RE_SMIECI.match(nast):
                indeksy.append(j)
                j += 1
                continue
            if not nast.strip():
                # Pusty wiersz w środku odnośnika zdarza się przy łamaniu strony;
                # przerywamy dopiero na drugim z rzędu, żeby nie uciąć zdania w połowie.
                if j + 1 < len(wiersze) and not wiersze[j + 1].strip():
                    break
                indeksy.append(j)
                j += 1
                continue
            if not nast.startswith(" "):
                break
            czesci.append(nast.strip())
            indeksy.append(j)
            j += 1
        tekst = " ".join(c for c in czesci if c)
        if RE_ODNOSNIK_ZMIANY.match(tekst):
            rodzaj = "nowelizacyjny"
        elif RE_ODNOSNIK_OBECNIE.match(tekst):
            rodzaj = "objasniajacy"
        elif RE_PUBLIKATOR.search(tekst) and RE_DATA_WEJSCIA.search(tekst):
            # Publikator i słowna data wejścia w życie w jednym zdaniu to podpis
            # odnośnika, a nie wyliczenie w przepisie — wyliczenie cytuje publikator,
            # ale nigdy nie podaje dnia wejścia w życie cytowanego aktu.
            rodzaj = "odnosnik z data wejscia"
        elif RE_PUBLIKATOR.search(tekst) or RE_DATA_WEJSCIA.search(tekst):
            rodzaj = "cytujacy akt"
        else:
            rodzaj = None
        # O tym, który wiersz jest definicją odnośnika nr N, rozstrzyga siła dopasowania,
        # nie kolejność. Wzorzec „N) …" trafia też w numerację wyliczeń wewnątrz przepisu
        # i w cytowane wykazy dat wejścia w życie, a te bywają w akcie wcześniej niż sam
        # odnośnik — pierwszeństwo kolejności podstawiałoby wtedy wyliczenie pod odnośnik.
        if rodzaj and RANGA_ODNOSNIKA[rodzaj] > RANGA_ODNOSNIKA.get(
                (odnosniki.get(numer) or {}).get("rodzaj"), 0):
            odnosniki[numer] = {"tekst": tekst, "rodzaj": rodzaj}
            zajete.update(indeksy)
            i = j
            continue
        i += 1
    return odnosniki, zajete


def rozwiaz_odnosnik(numer, odnosniki, glebokosc=0):
    """Wyprowadza akt zmieniający i datę. Odnośnik „ustawy, o której mowa w odnośniku N"
    nie powtarza publikatora — trzeba go wziąć z odnośnika wskazanego."""
    if numer not in odnosniki or glebokosc > 5:
        return None, None, None
    tekst = odnosniki[numer]["tekst"]
    akt, jakosc = akt_z_tekstu(tekst)
    data = data_z_tekstu(tekst)
    if akt is None or data is None:
        m = RE_ODESLANIE.search(tekst)
        if m:
            akt2, data2, jakosc2 = rozwiaz_odnosnik(int(m.group(1)), odnosniki, glebokosc + 1)
            if akt is None:
                akt, jakosc = akt2, (jakosc2 or "") + " (przez odesłanie)"
            if data is None:
                data = data2
    return akt, data, jakosc


def kotwice(wiersze, zajete, odnosniki):
    """Dla każdego wystąpienia markera w treści zwraca jednostkę redakcyjną."""
    wynik = []
    artykul = None
    ustep = None
    paragraf = None
    for i, w in enumerate(wiersze):
        if i in zajete or RE_SMIECI.match(w):
            continue
        ma = RE_ARTYKUL.match(w)
        if ma:
            artykul, ustep, paragraf = "art. " + ma.group(1), None, None
        else:
            mp = RE_PARAGRAF_JAKO_ARTYKUL.match(w)
            if mp and artykul is None:
                paragraf = "§ " + mp.group(1)
            mu = RE_USTEP.match(w)
            if mu and artykul is not None:
                ustep = "ust. " + mu.group(1)
        mpw = RE_PARAGRAF_W_WIERSZU.search(w)
        if mpw and artykul is not None:
            paragraf = "§ " + mpw.group(1)
        samotny = RE_MARKER_SAMOTNY.match(w)
        znalezione = [(int(samotny.group(1)), w.strip())] if samotny else [
            (int(m.group(1)), w[max(0, m.start() - 60):m.end() + 20].strip())
            for m in RE_MARKER.finditer(w)]
        for numer, wycinek in znalezione:
            if numer not in odnosniki:
                continue
            czesci = [c for c in (artykul, paragraf, ustep) if c]
            jednostka = " ".join(czesci) if czesci else None
            wynik.append((numer, jednostka, wycinek))
    return wynik


_MAPA_LANCUCHOW = {}


def tozsamosc_aktu(eli):
    """Zwraca (eli aktu macierzystego, powód podejrzenia albo None) dla ELI z nazwy pliku.

    Plik eli-U bywa nazwany ELI obwieszczenia z tekstem jednolitym; bez zwinięcia do aktu
    macierzystego ten sam akt występował pod dwiema tożsamościami (538 rekordów). Ta sama
    reguła co w przepisy_daty_z_wersji.py, żeby obie gałęzie orzekały jednakowo.
    ELI, które nie jest obwieszczeniem, a wskazuje ustawę zmieniającą bez tekstu
    jednolitego, jest podejrzane (DU/1992/85 zamiast UPDOP DU/1992/86): nazwa pliku
    nie gwarantuje zgodności z treścią PDF.
    """
    if not _MAPA_LANCUCHOW:
        rejestr = reg.wczytaj_rejestr()
        _MAPA_LANCUCHOW["mapa"] = reg.zbuduj_mape_lancuchow(rejestr)[0]
        _MAPA_LANCUCHOW["rejestr"] = rejestr
    mapa, rejestr = _MAPA_LANCUCHOW["mapa"], _MAPA_LANCUCHOW["rejestr"]
    if not eli:
        return eli, None
    if eli in mapa:
        return mapa[eli], None
    wpis = rejestr.get(eli) or {}
    krawedzie = wpis.get("references") or {}
    if not wpis:
        return eli, "ELI z nazwy pliku nieznane rejestrowi"
    if reg.KRAWEDZ_INF_O_TJ not in krawedzie and re.search(r"\bo zmianie\b", wpis.get("title") or "", re.IGNORECASE):
        return eli, "ELI z nazwy pliku wskazuje akt zmieniajacy bez tekstu jednolitego; tresc PDF niesprawdzona"
    return eli, None


def przetworz_plik(sciezka, eli):
    eli_z_nazwy = eli
    eli, eli_podejrzane = tozsamosc_aktu(eli)
    wiersze = tekst_pdf(sciezka)
    odnosniki, zajete = zbierz_odnosniki(wiersze)
    nowelizacyjne = {n: o for n, o in odnosniki.items() if o["rodzaj"] == "nowelizacyjny"}
    trafienia = kotwice(wiersze, zajete, odnosniki)
    rekordy = []
    bez_kotwicy = set(nowelizacyjne)
    for numer, jednostka, wycinek in trafienia:
        if numer not in nowelizacyjne:
            continue
        bez_kotwicy.discard(numer)
        akt, data, jakosc = rozwiaz_odnosnik(numer, odnosniki)
        jednostka = jednostka_z_odnosnika(nowelizacyjne[numer]["tekst"]) or jednostka
        rekordy.append({
            "eli_aktu": eli,
            "odnosnik_nr": numer,
            "jednostka": jednostka,
            "data_zmiany": data,
            "akt_zmieniajacy": akt,
            "rodzaj_zmiany": rodzaj_zmiany(nowelizacyjne[numer]["tekst"]),
            "zrodlo_daty": "eli-U:odnośnik",
            "eli_z_nazwy_pliku": eli_z_nazwy,
            "eli_podejrzane": eli_podejrzane,
            "jakosc_publikatora": jakosc,
            "tresc_odnosnika": nowelizacyjne[numer]["tekst"][:400],
            "kotwica_wycinek": wycinek,
        })
    for numer in sorted(bez_kotwicy):
        jednostka = jednostka_z_odnosnika(nowelizacyjne[numer]["tekst"])
        if not jednostka:
            continue
        akt, data, jakosc = rozwiaz_odnosnik(numer, odnosniki)
        rekordy.append({
            "eli_aktu": eli,
            "odnosnik_nr": numer,
            "jednostka": jednostka,
            "data_zmiany": data,
            "akt_zmieniajacy": akt,
            "rodzaj_zmiany": rodzaj_zmiany(nowelizacyjne[numer]["tekst"]),
            "zrodlo_daty": "eli-U:odnośnik (jednostka z treści odnośnika, bez kotwicy w tekście)",
            "eli_z_nazwy_pliku": eli_z_nazwy,
            "eli_podejrzane": eli_podejrzane,
            "jakosc_publikatora": jakosc,
            "tresc_odnosnika": nowelizacyjne[numer]["tekst"][:400],
            "kotwica_wycinek": None,
        })

    return rekordy, {
        "odnosnikow_nowelizacyjnych": len(nowelizacyjne),
        "odnosnikow_objasniajacych": sum(1 for o in odnosniki.values() if o["rodzaj"] == "objasniajacy"),
        "odnosnikow_bez_kotwicy": len(bez_kotwicy),
        "rekordow": len(rekordy),
    }


def jednostka_z_odnosnika(tekst):
    """Jednostka nazwana w treści odnośnika — ale wyłącznie z części sprzed słowa „przez".

    Za słowem „przez" stoi jednostka aktu ZMIENIAJĄCEGO („przez art. 4 pkt 1 ustawy…"),
    nie jednostka zmieniana. Czytanie całego zdania podstawiałoby artykuł nowelizacji
    pod artykuł nowelizowany i cicho przepisywało daty na niewłaściwe przepisy.
    """
    przed = tekst.split("przez")[0][:120]
    if not re.search(r"\bart\.", przed, re.IGNORECASE):
        return None
    tekst = przed
    m = RE_JEDNOSTKA_Z_ODNOSNIKA.match(tekst)
    if not m:
        return None
    czesci = ["art. " + m.group(1)]
    mu = RE_USTEP_Z_ODNOSNIKA.match(tekst)
    if mu:
        czesci.append("ust. " + mu.group(1))
    return " ".join(czesci)


def rodzaj_zmiany(tekst):
    t = tekst.lower()
    if t.startswith("uchylon"):
        return "uchylenie przepisu"
    if t.startswith("dodan"):
        return "dodanie przepisu"
    return "nowe brzmienie"
