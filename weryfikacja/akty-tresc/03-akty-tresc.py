"""Krok 3. Rozstrzygnięcie o treści każdego aktu.

Łączy rejestr ELI, indeks plików źródłowych (krok 1) i ocenę treści w naszym
wyciągu (krok 2). Dla każdego aktu wskazuje najlepszy dostępny tekst, rozstrzyga,
czy odpowiada stanowi bieżącemu, i oznacza akty, które warto wczytać ponownie.

Wynik: zrodla/wyciag/naprawa/akty-tresc.jsonl oraz METRYKA-akty-tresc.json.
"""

import collections
import datetime
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wspolne_tresc import (  # noqa: E402
    KATALOG_PRODUKTU,
    KATALOG_WYCIAGU,
    KATALOG_WYNIKU,
    PLIK_REJESTRU,
    normalizuj_eli,
)

PLIK_INDEKSU = os.path.join(KATALOG_WYNIKU, "indeks-plikow.jsonl")
PLIK_JAKOSCI = os.path.join(KATALOG_WYNIKU, "jakosc-wyciagu.jsonl")
PLIK_PRODUKTU = os.path.join(KATALOG_PRODUKTU, "akty-tresc.jsonl")
PLIK_METRYKI = os.path.join(KATALOG_PRODUKTU, "METRYKA-akty-tresc.json")

DZISIAJ = datetime.date.today().isoformat()

# Statusy rejestru, przy których akt jest w mocy. Rejestr niesie też pole inForce,
# ale dla części pozycji stoi w nim IN_FORCE przy akcie jednorazowym, który dawno
# się skonsumował — status jest tu miarą wierniejszą.
STATUSY_W_MOCY = {
    "obowiązujący",
    "akt objęty tekstem jednolitym",
    "akt posiada tekst jednolity",
}

# Typy aktów niosące normę generalną. Obwieszczenie o tekście jednolitym, komunikat
# czy postanowienie o nadaniu orderu nie jest przepisem, więc nie wchodzi do
# populacji, na której mierzymy kompletność treści prawa.
TYPY_NORMATYWNE = {
    "Ustawa",
    "Rozporządzenie",
    "Dekret",
    "Umowa międzynarodowa",
    "Konwencja",
    "Traktat",
    "Protokół",
    "Porozumienie",
    "Układ",
    "Statut",
    "Konstytucja",
}

# Pierwszeństwo postaci tekstu. Pierwsze dwie pozycje niosą stan po nowelizacjach,
# reszta niesie brzmienie ogłoszone. Podział na dwie klasy jest istotny: tekst
# ujednolicony z przekłamaną diakrytyką jest wciąż lepszym materiałem prawnym niż
# czysty tekst ogłoszony sprzed czterdziestu nowelizacji, więc czystość rozstrzyga
# dopiero wewnątrz klasy, nigdy ponad nią.
KLASA_BIEZACA = [
    ("U", "ujednolicony", "eli-U"),
    ("T-obcy", "tekst-jednolity-z-obwieszczenia", "eli-T"),
    ("T", "tekst-jednolity-ogloszony", "eli-T"),
    ("wersja-T", "tekst-jednolity-archiwum", "wersje-tekstow"),
]
KLASA_OGLOSZONA = [
    ("przepisany", "przepisany-recznie", "przepisane"),
    ("H", "ogloszony-html", "eli-sejm-html"),
    ("markdown", "ogloszony-markdown", "nalegalu"),
    ("O-tekst", "ogloszony-pdf", "eli-sejm-pdf"),
    ("wersja-U", "wersja-archiwum", "wersje-tekstow"),
    ("W", "postac-edytowalna", "eli-W"),
]

# Wady, przy których pliku nie wolno wskazać jako najlepszego tekstu — nie niesie
# treści albo niesie treść nieczytelną maszynowo.
WADY_DYSKWALIFIKUJACE = {
    "plik-zerowej-dlugosci",
    "pusta-tresc",
    "tresc-szczatkowa",
    "zaslepka-html",
    "zaslepka-patrz-oryginal",
    "strona-zapory",
    "pdf-bez-warstwy-tekstowej",
    "belkot-ocr",
    "ekstrakcja-nieudana",
}

_RE_PLIK_JEDNOSTEK = re.compile(r"^(DU|MP)_(\d{4})_(\d+)$")


def wczytaj_rejestr():
    with open(PLIK_REJESTRU, encoding="utf-8") as plik:
        return json.load(plik)


def wczytaj_indeks():
    """Pliki źródłowe pogrupowane po akcie oraz zbiór aktów obecnych w nalegalu."""
    wedlug_aktu = collections.defaultdict(list)
    bez_aktu = []
    w_nalegalu = set()
    with open(PLIK_INDEKSU, "rb") as plik:
        for wiersz in plik.read().split(b"\n"):
            if not wiersz.strip():
                continue
            dane = json.loads(wiersz.decode("utf-8"))
            eli = dane.get("eli")
            if dane.get("korpus") == "nalegalu" and eli:
                w_nalegalu.add(eli)
            if eli:
                wedlug_aktu[eli].append(dane)
            else:
                bez_aktu.append(dane)
    return wedlug_aktu, bez_aktu, w_nalegalu


def wczytaj_jakosc_wyciagu():
    """Ocena treści wyciągu pod kluczem ELI oraz pod surowym skrótem.

    Pliki jednostek noszą nazwę skrótu aktu w trzech postaciach: „DU_1918_17",
    „DU2026.100" i skrót nazwany („KC"). Dwie pierwsze dają się przeliczyć na ELI,
    trzecia wymaga przejścia przez tabelę akty_zrodlo.
    """
    po_skrocie = {}
    with open(PLIK_JAKOSCI, "rb") as plik:
        for wiersz in plik.read().split(b"\n"):
            if not wiersz.strip():
                continue
            dane = json.loads(wiersz.decode("utf-8"))
            po_skrocie[dane["skrot_wyciagu"]] = dane
    return po_skrocie


def wczytaj_zrodlo_wyciagu():
    """Tabela akty_zrodlo z wyciągu: skrót, ELI i powód wyboru materiału."""
    sciezka = os.path.join(KATALOG_WYCIAGU, "akty", "akty_zrodlo.0001.jsonl.zst")
    wynik = subprocess.run(["zstd", "-dc", sciezka], capture_output=True, check=True)
    po_skrocie = {}
    for wiersz in wynik.stdout.split(b"\n"):
        if not wiersz.strip():
            continue
        dane = json.loads(wiersz.decode("utf-8"))
        po_skrocie[dane["skrot"]] = dane
    return po_skrocie


def wczytaj_akty_wyciagu():
    sciezka = os.path.join(KATALOG_WYCIAGU, "akty", "akty.0001.jsonl.zst")
    wynik = subprocess.run(["zstd", "-dc", sciezka], capture_output=True, check=True)
    po_skrocie = {}
    for wiersz in wynik.stdout.split(b"\n"):
        if not wiersz.strip():
            continue
        dane = json.loads(wiersz.decode("utf-8"))
        po_skrocie[dane["skrot"]] = dane
    return po_skrocie


def _najlepszy_z_klasy(pliki_wg_postaci, klasa):
    """Najlepszy plik z jednej klasy pierwszeństwa albo None.

    W obrębie klasy decyduje kolejno: pozycja postaci na liście, brak przekłamanej
    diakrytyki, większa objętość tekstu. Pliki z wadą dyskwalifikującą odpadają —
    ale odpadają tylko one, więc klasa bez ani jednego czytelnego pliku ustępuje
    klasie niższej zamiast zwracać pustkę.
    """
    najlepszy = None
    najlepszy_klucz = None
    for kolejnosc, (postac, nazwa_typu, zrodlo) in enumerate(klasa):
        for plik in pliki_wg_postaci.get(postac, ()):
            wady = set(plik.get("wady") or ())
            if wady & WADY_DYSKWALIFIKUJACE:
                continue
            klucz = (kolejnosc, 1 if "zla-diakrytyka" in wady else 0, -plik.get("znakow", 0))
            if najlepszy_klucz is None or klucz < najlepszy_klucz:
                najlepszy_klucz = klucz
                najlepszy = (plik, nazwa_typu, zrodlo)
    return najlepszy


def _ostatnia_nowelizacja(pozycja):
    """Data wejścia w życie ostatniej nowelizacji, która już zadziałała.

    Nowelizacje z datą przyszłą pomijamy, bo tekst zgodny ze stanem na dziś nie jest
    nieaktualny dlatego, że za dwa lata coś się zmieni. Wpis bez daty traktujemy jako
    działający, bo brak daty nie jest dowodem, że zmiana nie weszła."""
    zmiany = (pozycja.get("references") or {}).get("Akty zmieniające") or []
    if not zmiany:
        return None, 0
    dzialajace = []
    for zmiana in zmiany:
        data = zmiana.get("date")
        if not data:
            dzialajace.append("")
        elif data <= DZISIAJ:
            dzialajace.append(data)
    if not dzialajace:
        return None, 0
    return max(dzialajace), len(dzialajace)


def _tekst_jednolity_z_obwieszczenia(pozycja, rejestr, wedlug_aktu):
    """Najnowszy czytelny plik tekstu jednolitego tego aktu, ogłoszony pod inną
    pozycją. Zwraca (plik albo None, ELI obwieszczenia, data ogłoszenia)."""
    if not pozycja:
        return None, None, None
    wpisy = (pozycja.get("references") or {}).get("Inf. o tekście jednolitym") or []
    najlepszy = None
    for wpis in wpisy:
        eli_obwieszczenia = wpis.get("id")
        inny = rejestr.get(eli_obwieszczenia)
        if not inny:
            continue
        data = inny.get("announcementDate") or ""
        for plik in wedlug_aktu.get(eli_obwieszczenia, ()):
            if plik.get("postac") != "T":
                continue
            if set(plik.get("wady") or ()) & WADY_DYSKWALIFIKUJACE:
                continue
            if najlepszy is None or data > najlepszy[2]:
                najlepszy = (plik, eli_obwieszczenia, data)
    if najlepszy is None:
        return None, None, None
    return najlepszy


def _data_tekstu_jednolitego(pozycja, rejestr):
    """Data ogłoszenia najnowszego tekstu jednolitego tego aktu."""
    wpisy = (pozycja.get("references") or {}).get("Inf. o tekście jednolitym") or []
    daty = []
    for wpis in wpisy:
        inny = rejestr.get(wpis.get("id"))
        if inny and inny.get("announcementDate"):
            daty.append(inny["announcementDate"])
    return max(daty) if daty else None


def rozstrzygnij(
    eli, pozycja, pliki, jakosc_wyciagu, zrodlo_wyciagu, w_nalegalu, rejestr,
    zuzyte_klucze, wedlug_aktu,
):
    # Plik metryki pozycji z bufora ELI nie niesie treści; gdyby wchodził do zbioru
    # kandydatów, akt z samą metryką dostałby powód „pliki są, ale każdy wadliwy"
    # zamiast prawdziwego „nie ma pliku treści".
    pliki_tresci = [p for p in pliki if p.get("postac") != "metryka"]
    pliki_wg_postaci = collections.defaultdict(list)
    for plik in pliki_tresci:
        pliki_wg_postaci[plik.get("postac")].append(plik)

    # Tekst jednolity ustawy nie leży pod pozycją samej ustawy, tylko pod pozycją
    # obwieszczenia Marszałka Sejmu, które go ogłasza. Bez sięgnięcia po tamtą
    # pozycję kodeks bez pliku ujednoliconego dostałby jako najlepszy tekst
    # brzmienie ogłoszone sprzed stu nowelizacji, choć jego tekst jednolity leży
    # na dysku o jeden odsyłacz dalej.
    plik_tj, eli_tj, data_tj = _tekst_jednolity_z_obwieszczenia(
        pozycja, rejestr, wedlug_aktu
    )
    if plik_tj is not None:
        pliki_wg_postaci["T-obcy"].append(plik_tj)

    wady = set()
    for plik in pliki:
        for wada in plik.get("wady") or ():
            wady.add(f"{plik['korpus']}:{wada}")
    # Postacie cyfrowe zapowiedziane przez rejestr, których nie ma na dysku.
    # Rozróżnienie jest istotne: brak pliku przy pozycji, która w ELI ma tekst
    # ujednolicony, to luka w pobraniu, a nie luka w prawie.
    if pozycja:
        postacie_na_dysku = {p.get("postac") for p in pliki_tresci}
        for typ_tekstu in ("U", "T", "H"):
            zapowiedziany = any(
                t.get("type") == typ_tekstu for t in pozycja.get("texts") or ()
            )
            if zapowiedziany and typ_tekstu not in postacie_na_dysku:
                wady.add(f"akt:postac-{typ_tekstu}-zapowiedziana-bez-pliku")
        ma_inf_o_tj = bool(
            (pozycja.get("references") or {}).get("Inf. o tekście jednolitym")
        )
        if ma_inf_o_tj and "U" not in postacie_na_dysku and plik_tj is None:
            wady.add("akt:tekst-jednolity-nieobecny-na-dysku")
    if pozycja and not pozycja.get("textHTML"):
        # Rejestr nie zna dla tej pozycji postaci cyfrowej — jedyne, co ISAP ma,
        # to obraz ogłoszenia. Oznaczenie jest tu, bo z samego pliku PDF po OCR
        # nie widać, czy tekst pochodzi z druku, czy z rozpoznania obrazu.
        wady.add("akt:brak-postaci-cyfrowej-w-isap")

    wybor = _najlepszy_z_klasy(pliki_wg_postaci, KLASA_BIEZACA)
    klasa = "biezaca"
    if wybor is None:
        wybor = _najlepszy_z_klasy(pliki_wg_postaci, KLASA_OGLOSZONA)
        klasa = "ogloszona"

    status = pozycja.get("status") if pozycja else None
    w_mocy = status in STATUSY_W_MOCY
    ostatnia_zmiana, ile_zmian = _ostatnia_nowelizacja(pozycja or {})

    if wybor is None:
        # Brak czytelnego tekstu. Rozdzielamy skan od zupełnej pustki, bo skan
        # da się jeszcze poddać rozpoznaniu, a pustka wymaga pobrania materiału.
        ma_skan = any(
            "pdf-bez-warstwy-tekstowej" in (p.get("wady") or ())
            for p in pliki_tresci
        )
        if ma_skan:
            najlepszy = {"typ": "skan-bez-warstwy-tekstowej", "sciezka": None, "zrodlo": "eli-sejm-pdf"}
            for plik in pliki_tresci:
                if "pdf-bez-warstwy-tekstowej" in (plik.get("wady") or ()):
                    najlepszy["sciezka"] = plik["sciezka"]
                    najlepszy["zrodlo"] = plik["korpus"]
                    break
            powod_tekstu = "jedyna postać to skan ogłoszenia bez warstwy tekstowej"
            wady.add("akt:tylko-skan")
        elif pliki_tresci:
            najlepszy = {"typ": "brak-czytelnego", "sciezka": None, "zrodlo": None}
            powod_tekstu = "pliki są, ale każdy ma wadę dyskwalifikującą"
            wady.add("akt:brak-czytelnego-tekstu")
        else:
            najlepszy = {"typ": "brak-pliku", "sciezka": None, "zrodlo": None}
            powod_tekstu = "nie ma na dysku żadnego pliku treści tej pozycji"
            wady.add("akt:brak-pliku-tresci")
        znakow_zrodla = 0
    else:
        plik, nazwa_typu, zrodlo = wybor
        najlepszy = {"typ": nazwa_typu, "sciezka": plik["sciezka"], "zrodlo": zrodlo}
        if nazwa_typu == "tekst-jednolity-z-obwieszczenia":
            najlepszy["zrodlo"] = f"eli-T (obwieszczenie {eli_tj})"
            najlepszy["eli_obwieszczenia"] = eli_tj
        znakow_zrodla = plik.get("znakow", 0)
        powod_tekstu = f"najwyższa dostępna postać treści w klasie {klasa}"

    # Stan bieżący.
    if not pozycja:
        tekst_biezacy = "nieustalone"
        powod_biezacy = "pozycja spoza katalogu rejestru ELI"
    elif not w_mocy:
        tekst_biezacy = "nieustalone"
        powod_biezacy = f"akt nie jest w mocy (status: {status}) — stan bieżący nie ma zastosowania"
    elif najlepszy["typ"] == "ujednolicony":
        tekst_biezacy = "tak"
        powod_biezacy = "tekst ujednolicony utrzymywany przez Kancelarię Sejmu"
    elif najlepszy["typ"].startswith("brak") or najlepszy["typ"].startswith("skan"):
        tekst_biezacy = "nie"
        powod_biezacy = "brak czytelnego tekstu, więc żaden nie odpowiada stanowi bieżącemu"
    elif ile_zmian == 0:
        tekst_biezacy = "tak"
        powod_biezacy = "akt obowiązujący i nigdy nienowelizowany — brzmienie ogłoszone jest aktualne"
    elif najlepszy["typ"] in (
        "tekst-jednolity-ogloszony",
        "tekst-jednolity-archiwum",
        "tekst-jednolity-z-obwieszczenia",
    ):
        data_tj = data_tj or _data_tekstu_jednolitego(pozycja, rejestr)
        if data_tj is None:
            tekst_biezacy = "nieustalone"
            powod_biezacy = "tekst jednolity na dysku, ale rejestr nie podaje daty jego ogłoszenia"
        elif ostatnia_zmiana and ostatnia_zmiana > data_tj:
            tekst_biezacy = "nie"
            powod_biezacy = (
                f"tekst jednolity z {data_tj}, nowelizacja weszła {ostatnia_zmiana}"
            )
        else:
            tekst_biezacy = "tak"
            powod_biezacy = f"tekst jednolity z {data_tj} po ostatniej nowelizacji"
    else:
        tekst_biezacy = "nie"
        powod_biezacy = (
            f"tekst ogłoszony, a akt nowelizowano {ile_zmian} raz(y), ostatnio {ostatnia_zmiana}"
        )

    # Nasz wyciąg.
    # Jedna pozycja ELI bywa w wyciągu pod kilkoma skrótami naraz: skrót nazwany
    # („KC") jako reprezentant i surowy „DU/1964/93" jako kopia. Bierzemy je
    # wszystkie, bo dopasowanie tylko pierwszego zostawiłoby resztę jako akty
    # rzekomo spoza rejestru ELI.
    skroty_aktu = list(zrodlo_wyciagu.get(eli) or ())
    skrot_wyciagu = skroty_aktu[0]["skrot"] if skroty_aktu else None
    zrodlo_w_wyciagu = skroty_aktu[0] if skroty_aktu else None
    kandydaci = []
    for wpis in skroty_aktu:
        kandydaci.append(wpis["skrot"].replace("/", "_"))
        kandydaci.append(wpis["skrot"])
    kandydaci.append(eli.replace("/", "_"))
    trafione = []
    for kandydat in kandydaci:
        if kandydat in jakosc_wyciagu and kandydat not in zuzyte_klucze:
            zuzyte_klucze.add(kandydat)
            trafione.append((kandydat, jakosc_wyciagu[kandydat]))
    ocena_wyciagu = None
    if trafione:
        # Przy kilku kopiach tego samego aktu rozstrzyga obfitsza treść — kopia
        # szczątkowa nie może przesądzać o ocenie całej pozycji.
        klucz_wybrany, ocena_wyciagu = max(
            trafione, key=lambda p: p[1].get("znakow_wyciagu", 0)
        )
        skrot_wyciagu = klucz_wybrany
        for wpis in skroty_aktu:
            if wpis["skrot"] in (klucz_wybrany, klucz_wybrany.replace("_", "/")):
                zrodlo_w_wyciagu = wpis
                break

    if ocena_wyciagu:
        for wada in ocena_wyciagu.get("wady_wyciagu") or ():
            wady.add(f"wyciag:{wada}")

    # Wskazanie do ponownego wczytania.
    wskazanie = "nie"
    powod_wskazania = "treść w wyciągu nie jest gorsza od materiału źródłowego"
    wady_pliku_najlepszego = set()
    if wybor is not None:
        wady_pliku_najlepszego = set(wybor[0].get("wady") or ())

    if ocena_wyciagu is None:
        if najlepszy["typ"] not in ("brak-pliku", "brak-czytelnego") and not najlepszy["typ"].startswith("skan"):
            if w_mocy:
                wskazanie = "tak"
                powod_wskazania = "akt w mocy z czytelnym tekstem na dysku, a w wyciągu go nie ma"
            else:
                powod_wskazania = "akt poza wyciągiem, ale nie jest w mocy — wczytanie nie jest pilne"
        else:
            powod_wskazania = "akt poza wyciągiem i bez czytelnego tekstu na dysku"
    else:
        wady_wyciagu = set(ocena_wyciagu.get("wady_wyciagu") or ())
        if "zla-diakrytyka" in wady_wyciagu and "zla-diakrytyka" not in wady_pliku_najlepszego and wybor is not None:
            wskazanie = "tak"
            powod_wskazania = "wyciąg ma przekłamaną diakrytykę, wskazany plik źródłowy jej nie ma"
        elif "belkot-ocr" in wady_wyciagu and wybor is not None:
            wskazanie = "tak"
            powod_wskazania = "treść w wyciągu to bełkot po rozpoznaniu, a na dysku jest czytelny tekst"
        elif ocena_wyciagu.get("jednostek", 0) == 0 and wybor is not None:
            wskazanie = "tak"
            powod_wskazania = "wyciąg nie ma ani jednej jednostki redakcyjnej, a źródło ma tekst"
        elif (
            klasa == "biezaca"
            and tekst_biezacy == "tak"
            and zrodlo_w_wyciagu
            and zrodlo_w_wyciagu.get("powod") in ("HTML ELI na dysku", "PDF w buforze")
            and ile_zmian > 0
        ):
            wskazanie = "tak"
            powod_wskazania = (
                "wyciąg zbudowano z tekstu ogłoszonego, a na dysku leży tekst "
                "odpowiadający stanowi bieżącemu"
            )
        elif (
            znakow_zrodla
            and ocena_wyciagu.get("znakow_wyciagu", 0) < 0.5 * znakow_zrodla
            and najlepszy["typ"] in ("ogloszony-html", "ogloszony-markdown", "przepisany-recznie")
        ):
            wskazanie = "tak"
            powod_wskazania = (
                f"wyciąg ma {ocena_wyciagu.get('znakow_wyciagu', 0)} znaków, "
                f"a źródło {znakow_zrodla}"
            )

    powod = f"{powod_tekstu}; {powod_biezacy}; {powod_wskazania}"

    return {
        "eli": eli,
        "skrot": skrot_wyciagu or (pozycja or {}).get("address") or eli,
        "tytul": (pozycja or {}).get("title"),
        "status": status or "poza rejestrem",
        "publikator": (pozycja or {}).get("publisher"),
        "typ_aktu": (pozycja or {}).get("type"),
        "normatywny": bool(pozycja and pozycja.get("type") in TYPY_NORMATYWNE),
        "w_mocy": bool(w_mocy),
        "najlepszy_tekst": najlepszy,
        "znakow_zrodla": znakow_zrodla,
        "tekst_biezacy": tekst_biezacy,
        "w_nalegalu": "tak" if eli in w_nalegalu else "nie",
        "w_wyciagu": "tak" if ocena_wyciagu else "nie",
        "kopii_w_wyciagu": len(trafione),
        "znakow_wyciagu": (ocena_wyciagu or {}).get("znakow_wyciagu", 0),
        "jednostek_wyciagu": (ocena_wyciagu or {}).get("jednostek", 0),
        "nowelizacji_dzialajacych": ile_zmian,
        "wady": sorted(wady),
        "wskazanie_do_ponownego_wczytania": wskazanie,
        "powod": powod,
    }


def main():
    os.makedirs(KATALOG_PRODUKTU, exist_ok=True)
    rejestr = wczytaj_rejestr()
    wedlug_aktu, bez_aktu, w_nalegalu = wczytaj_indeks()
    jakosc = wczytaj_jakosc_wyciagu()
    zrodlo_po_skrocie = wczytaj_zrodlo_wyciagu()
    akty_wyciagu = wczytaj_akty_wyciagu()

    # Tabela akty_zrodlo jest kluczowana skrótem; do złączenia z rejestrem
    # potrzebny jest klucz ELI.
    zrodlo_po_eli = collections.defaultdict(list)
    for skrot, dane in zrodlo_po_skrocie.items():
        eli = normalizuj_eli(dane.get("eli") or skrot)
        if eli:
            zrodlo_po_eli[eli].append(dane)

    metryka = {
        "wykonano": datetime.datetime.now().isoformat(timespec="seconds"),
        "pozycji_rejestru": len(rejestr),
        "plikow_zindeksowanych": sum(len(v) for v in wedlug_aktu.values()) + len(bez_aktu),
        "plikow_bez_dopasowania_do_aktu": len(bez_aktu),
        "aktow_w_nalegalu": len(w_nalegalu),
        "aktow_w_wyciagu": len(jakosc),
    }
    znane_eli = set(rejestr)
    metryka["czesc_wspolna_nalegalu_eli"] = {
        "w_obu_zbiorach": len(w_nalegalu & znane_eli),
        "tylko_w_nalegalu": len(w_nalegalu - znane_eli),
        "tylko_w_rejestrze_eli": len(znane_eli - w_nalegalu),
    }
    liczniki = collections.defaultdict(collections.Counter)
    wady_licznik = collections.Counter()
    zuzyte_klucze = set()
    wierszy = 0

    with open(PLIK_PRODUKTU, "w", encoding="utf-8") as wyjscie:
        for eli, pozycja in rejestr.items():
            wiersz = rozstrzygnij(
                eli, pozycja, wedlug_aktu.get(eli, []), jakosc,
                zrodlo_po_eli, w_nalegalu, rejestr, zuzyte_klucze, wedlug_aktu,
            )
            wyjscie.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
            wierszy += 1
            liczniki["najlepszy_tekst_typ"][wiersz["najlepszy_tekst"]["typ"]] += 1
            liczniki["tekst_biezacy"][wiersz["tekst_biezacy"]] += 1
            liczniki["w_nalegalu"][wiersz["w_nalegalu"]] += 1
            liczniki["w_wyciagu"][wiersz["w_wyciagu"]] += 1
            liczniki["wskazanie"][wiersz["wskazanie_do_ponownego_wczytania"]] += 1
            if wiersz["w_mocy"] and wiersz["normatywny"]:
                liczniki["w_mocy_normatywne_typ"][wiersz["najlepszy_tekst"]["typ"]] += 1
                liczniki["w_mocy_normatywne_biezacy"][wiersz["tekst_biezacy"]] += 1
            # Populacja odniesienia: obowiązujące akty normatywne Dziennika Ustaw.
            # To na niej mierzy się kompletność treści prawa, bo Monitor Polski
            # i pozycje nienormatywne nie niosą przepisów powszechnie wiążących.
            # Ta sama populacja bez filtra typu — do porównania z pomiarem
            # zastanym, który liczył wszystkie obowiązujące pozycje Dziennika Ustaw.
            if wiersz["w_mocy"] and wiersz["publikator"] == "DU":
                liczniki["du_w_mocy_wszystkie_typy"][wiersz["najlepszy_tekst"]["typ"]] += 1
                liczniki["du_w_mocy_wszystkie_biezacy"][wiersz["tekst_biezacy"]] += 1
            if wiersz["w_mocy"] and wiersz["normatywny"] and wiersz["publikator"] == "DU":
                liczniki["du_w_mocy_typ"][wiersz["najlepszy_tekst"]["typ"]] += 1
                liczniki["du_w_mocy_biezacy"][wiersz["tekst_biezacy"]] += 1
                liczniki["du_w_mocy_nalegalu"][wiersz["w_nalegalu"]] += 1
                liczniki["du_w_mocy_wyciag"][wiersz["w_wyciagu"]] += 1
                liczniki["du_w_mocy_wskazanie"][
                    wiersz["wskazanie_do_ponownego_wczytania"]
                ] += 1
            for wada in wiersz["wady"]:
                wady_licznik[wada] += 1

        # Akty obecne w naszym wyciągu, których rejestr ELI nie zna. Nie wolno ich
        # pominąć, bo to najczęściej kodeksy deontologiczne i akty spoza Dziennika
        # Ustaw — mają treść, a nie mają pozycji publikacyjnej.
        poza_rejestrem = 0
        for skrot, ocena in jakosc.items():
            if skrot in zuzyte_klucze:
                continue
            eli = normalizuj_eli(skrot)
            if eli and eli in znane_eli:
                continue
            dane_aktu = akty_wyciagu.get(skrot) or akty_wyciagu.get(
                skrot.replace("_", "/")
            ) or {}
            wady = [f"wyciag:{w}" for w in ocena.get("wady_wyciagu") or ()]
            if not eli:
                wady.append("akt:brak-pozycji-w-rejestrze-eli")
            wiersz = {
                "eli": eli,
                "skrot": skrot,
                "tytul": dane_aktu.get("nazwa"),
                "status": dane_aktu.get("status") or "poza rejestrem ELI",
                "typ_aktu": None,
                "normatywny": False,
                "w_mocy": dane_aktu.get("status") == "obowiązujący",
                "najlepszy_tekst": {
                    "typ": "wyciag-wlasny",
                    "sciezka": os.path.join(
                        KATALOG_WYCIAGU, "akty-segregacja", "jednostki", skrot + ".jsonl"
                    ),
                    "zrodlo": "wyciag",
                },
                "znakow_zrodla": ocena.get("znakow_wyciagu", 0),
                "tekst_biezacy": "nieustalone",
                "w_nalegalu": "nie",
                "w_wyciagu": "tak",
                "znakow_wyciagu": ocena.get("znakow_wyciagu", 0),
                "jednostek_wyciagu": ocena.get("jednostek", 0),
                "nowelizacji_dzialajacych": 0,
                "wady": sorted(set(wady)),
                "wskazanie_do_ponownego_wczytania": "nie",
                "powod": (
                    "akt spoza katalogu rejestru ELI — jedynym materiałem jest własna "
                    "treść w wyciągu, więc nie ma z czym jej porównać"
                ),
            }
            wyjscie.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
            wierszy += 1
            poza_rejestrem += 1
            liczniki["najlepszy_tekst_typ"]["wyciag-wlasny"] += 1
            liczniki["tekst_biezacy"]["nieustalone"] += 1
            liczniki["w_nalegalu"]["nie"] += 1
            liczniki["w_wyciagu"]["tak"] += 1
            liczniki["wskazanie"]["nie"] += 1

    metryka["wierszy_produktu"] = wierszy
    metryka["aktow_wyciagu_poza_rejestrem_eli"] = poza_rejestrem
    metryka["rozklady"] = {k: dict(v.most_common()) for k, v in liczniki.items()}
    metryka["wady"] = dict(wady_licznik.most_common())
    with open(PLIK_METRYKI, "w", encoding="utf-8") as plik:
        json.dump(metryka, plik, ensure_ascii=False, indent=2)
    print(json.dumps(metryka, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
