"""Reguly scalania orzecznictwa sadow powszechnych (SA, SO, SR).

Modul stoi osobno od `weryfikacja/wspolne.py`, bo tamten plik jest w tej chwili
przebudowywany przez rownolegla galaz pracy (zmienil sie ksztalt zwracanej krotki
`odczytaj_date_z_naglowka` w trakcie tej sesji). Scalanie 900 tysiecy pozycji nie
moze zalezec od modulu, ktory zmienia sygnature funkcji w trakcie przebiegu, wiec
reguly potrzebne tutaj sa tu powtorzone i zamrozone.

Czytamy i dzielimy zawsze przez split("\\n"), nigdy przez str.splitlines():
splitlines() lamie takze na U+0085 i U+2028, ktore wystepuja w tresci orzeczen po
konwersji z RTF i rozrywaja wiersz JSON w polowie.
"""

import re
import unicodedata

KATALOG_PROJEKTU = "/danaco/projekty/danaco-lex"
KATALOG_ZRODEL = KATALOG_PROJEKTU + "/zrodla"
KATALOG_WYNIKU = KATALOG_PROJEKTU + "/weryfikacja/powszechne/wynik"
KATALOG_NAPRAWY = KATALOG_ZRODEL + "/wyciag/naprawa"

GALEZIE_STARE = ("SA", "SO", "SR", "powszechny")

# ---------------------------------------------------------------------------
# Sygnatura
# ---------------------------------------------------------------------------

_WIELOSPACJA = re.compile(r"\s+")

# Postac kanoniczna sygnatury: "<rzymska> <kod> <numer>/<rocznik 2 cyfry>".
# Rocznik skracamy do dwoch cyfr, bo baza zastana zapisuje "100/2014", a Portal
# Orzeczen "100/14" dla tej samej sprawy — bez skrocenia czesc wspolna wyszlaby
# sztucznie mala. Zera wiodace numeru znosimy z tego samego powodu ("001064" = "1064").
_ROZBIOR_SYGNATURY = re.compile(
    r"^(?:(?P<rzym>[IVXLC]{1,6})\s+)?"
    r"(?P<kod>[A-Z][A-Z0-9/]{0,14}?)\s*"
    r"(?P<nr>\d{1,7})\s*/\s*(?P<rok>\d{2,4})$"
)


def bez_ogonkow(tekst):
    """Tekst bez polskich znakow diakrytycznych, do kluczy porownawczych."""
    if not tekst:
        return ""
    t = str(tekst).replace("ł", "l").replace("Ł", "L")
    t = unicodedata.normalize("NFKD", t)
    return "".join(c for c in t if not unicodedata.combining(c))


def normalizuj_sygnature(syg):
    """Sygnatura w postaci porownywalnej miedzy baza zastana a Portalem Orzeczen.

    Znosimy: ogonki, roznice wielkosci liter, spacje wokol ukosnika i myslnika,
    zera wiodace numeru sprawy, czterocyfrowy zapis rocznika oraz dopiski
    proceduralne ("upr", "uzas"), ktore nie zmieniaja tozsamosci sprawy.
    """
    if not syg:
        return ""
    s = bez_ogonkow(syg).upper()
    s = s.replace("‑", "-").replace("–", "-").replace("—", "-")
    s = re.sub(r"[^A-Z0-9/\- ]+", " ", s)
    s = re.sub(r"\s*/\s*", "/", s)
    s = re.sub(r"\s*-\s*", "-", s)
    s = _WIELOSPACJA.sub(" ", s).strip()
    s = re.sub(r"\s+(UPR|UZAS|UZ|ZA|ZAOCZ)$", "", s)
    m = _ROZBIOR_SYGNATURY.match(s)
    if not m:
        return s
    rok = m.group("rok")
    if len(rok) == 4:
        rok = rok[2:]
    elif len(rok) == 3:
        rok = rok[1:]
    nr = str(int(m.group("nr")))
    rzym = m.group("rzym")
    trzon = f"{m.group('kod')} {nr}/{rok}"
    return f"{rzym} {trzon}" if rzym else trzon


def rdzen_sygnatury(syg_norm):
    """Sygnatura bez numeru wydzialu (cyfry rzymskiej z przodu).

    Baza zastana i Portal bywaja niezgodne co do numeru wydzialu przy tej samej
    sprawie — zwlaszcza gdy sprawa przeszla miedzy wydzialami — wiec rdzen sluzy
    jako klucz zapasowy dopasowania, nigdy jako klucz pierwszy.
    """
    if not syg_norm:
        return ""
    return re.sub(r"^[IVXLC]{1,6}\s+", "", syg_norm)


def kod_repertorium(syg_norm):
    """Kod repertorium z sygnatury znormalizowanej — to on niesie rodzaj sprawy."""
    if not syg_norm:
        return None
    m = _ROZBIOR_SYGNATURY.match(syg_norm)
    return m.group("kod") if m else None


def rocznik_sygnatury(syg_norm):
    """Rocznik z sygnatury jako pelny rok. Rocznik dwucyfrowy rozwijamy progiem 40:
    "/95" to 1995, "/12" to 2012. Portal Orzeczen nie siega przed rok 1990, wiec
    prog moze byc luzny; wazne, by byl jeden i ten sam po obu stronach porownania.
    """
    if not syg_norm:
        return None
    m = _ROZBIOR_SYGNATURY.match(syg_norm)
    if not m:
        return None
    r = int(m.group("rok"))
    if len(m.group("rok")) == 4:
        return r
    return 2000 + r if r < 40 else 1900 + r


# ---------------------------------------------------------------------------
# Data w naglowku wlasnej tresci orzeczenia
# ---------------------------------------------------------------------------

MIESIACE = {
    "stycznia": 1, "styczen": 1,
    "lutego": 2, "luty": 2,
    "marca": 3, "marzec": 3,
    "kwietnia": 4, "kwiecien": 4,
    "maja": 5, "maj": 5,
    "czerwca": 6, "czerwiec": 6,
    "lipca": 7, "lipiec": 7,
    "sierpnia": 8, "sierpien": 8,
    "wrzesnia": 9, "wrzesien": 9,
    "pazdziernika": 10, "pazdziernik": 10,
    "listopada": 11, "listopad": 11,
    "grudnia": 12, "grudzien": 12,
}
_NAZWY_MIESIECY = "|".join(sorted(MIESIACE, key=len, reverse=True))

# Data slowna. Wzorzec obejmuje zapis sklejony ("12maja2010r."), bo konwersja z RTF
# gubi spacje — bez tego kilka procent orzeczen zostaloby bez daty wlasnej mimo
# tego, ze data w tresci stoi.
RE_DATA_SLOWNA = re.compile(
    r"\bdnia\s*(?P<d>\d{1,2})\s*(?P<m>" + _NAZWY_MIESIECY + r")\s*(?P<r>(?:19|20)\d{2})",
    re.IGNORECASE,
)
RE_DATA_SLOWNA_BEZ_DNIA = re.compile(
    r"(?<![\d/])(?P<d>\d{1,2})\s*(?P<m>" + _NAZWY_MIESIECY + r")\s*(?P<r>(?:19|20)\d{2})",
    re.IGNORECASE,
)
RE_DATA_ISO = re.compile(r"\b((?:19|20)\d{2})-(\d{2})-(\d{2})\b")
RE_DATA_KROPKI = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.((?:19|20)\d{2})\b")

# Kotwica sentencji: nazwa rodzaju orzeczenia zapisana wersalikami stoi w samodzielnym
# wierszu sentencji. Ta sama nazwa w odmianie ("wyrokiem", "od postanowienia") to
# zawsze cytat cudzego orzeczenia, dlatego kotwica jest wylacznie zapis wersalikami.
RE_KOTWICA = re.compile(
    r"(?:^|[\n\s])(WYROK|POSTANOWIENIE|UCHWALA|UCHWA[ŁL]A|ZARZADZENIE|ZARZ[ĄA]DZENIE|"
    r"NAKAZ ZAP[ŁL]ATY|ORZECZENIE)\b"
)

# Slowa, po ktorych data nie jest data wydania tego orzeczenia, tylko data czynnosci
# procesowej, data decyzji organu albo data cudzego orzeczenia. Bez tego filtru
# "po rozpoznaniu na rozprawie w dniu 19 grudnia" trafiloby jako data wyroku
# i wygenerowalo falszywa rozbieznosc w kazdym wyroku wydanym po rozprawie.
RE_NIE_DATA_ORZECZENIA = re.compile(
    r"(rozpozna|rozpraw|posiedzen|wplyn|wnie[sś]|zlozon|z[łl]o[żz]on|zaskarzon|zaskar[żz]on"
    r"|otrzyman|doreczon|dor[ęe]czon|zawart|urodzon|zg[łl]oszen|zgloszen|wydan"
    r"|sporzadzon|sporz[ąa]dzon|obowiazuj|obowi[ąa]zuj|umow|aktualny na|stan prawny"
    r"|og[łl]oszon|ogloszon|decyzj|apelacj|za[łl]acznik|zalacznik"
    # Orzeczenie zaskarzone. W sentencji postanowienia drugiej instancji stoi ono
    # PRZED data wlasna ("na skutek zazalenia na postanowienie Sadu Rejonowego
    # w X z dnia 8 marca 2011 r."), wiec bez tych zwrotow data pierwszej instancji
    # zostaje odczytana jako data tego orzeczenia. Pomiar przed dodaniem tych
    # zwrotow: 38 786 przypadkow, w ktorych glos tresci byl odosobniony wobec
    # zgodnych glosow kolumny i Portalu.
    r"|postanowieni[ae]\s+S|wyroku\s+S|wyrok\s+S|zazalen|za[żz]alen|skutek|skarg"
    r"|orzeczeni[ae]\s+S|nakazu|zarzadzeni|zarz[ąa]dzeni"
    r"|okres od|za okres|nabycia|smierci|[śs]mierci)",
    re.IGNORECASE,
)

# Wiersz naglowkowy zrzutu katalogowego bazy zastanej:
# "postanowienie Sad Apelacyjny w Bialymstoku 2015-01-16 II AKo 12/15".
# Ta data pochodzi z tytulu strony zrodlowej, a nie z tresci orzeczenia. Traktujemy
# ja osobno, bo bywa przepisana z tej samej kolumny, ktora sprawdzamy — nie jest
# glosem niezaleznym i nie wolno jej liczyc jako potwierdzenia.
RE_WIERSZ_ZRZUTU = re.compile(
    r"^\s*\S[^\n]{0,200}?((?:19|20)\d{2})-(\d{2})-(\d{2})\s+[IVXLC]"
)

PROG_KADLUBKA = 500  # znakow — ponizej tego tresc niesie metryke, nie uzasadnienie


def _poprawna(r, m, d):
    if not (1 <= m <= 12 and 1 <= d <= 31):
        return False
    if m in (4, 6, 9, 11) and d > 30:
        return False
    if m == 2 and d > 29:
        return False
    return 1990 <= r <= 2027


def data_z_tresci(tekst, okno=6000):
    """Data wydania odczytana z naglowka wlasnej tresci orzeczenia.

    Zwraca (data ISO albo None, sposob). Kolejnosc jest istotna:
      1) data slowna stojaca w poblizu kotwicy sentencji — to jest data wydania;
      2) data slowna dowolna z poczatku tekstu, jesli nie poprzedza jej slowo
         wskazujace na czynnosc procesowa albo cudze orzeczenie;
      3) data zapisana kropkami.
    Daty ISO z pierwszego wiersza NIE bierzemy tutaj wcale — ona pochodzi z katalogu
    zrodlowego, nie z orzeczenia, i jest odczytywana osobna funkcja.
    """
    if not tekst:
        return None, "brak-tresci"
    # Ogonki zdejmujemy z calego okna PRZED dopasowaniem, a nie z samej nazwy miesiaca
    # po dopasowaniu. Inaczej "18 wrzesnia" trafia, a "18 września" — nie, i material
    # z poprawna polszczyzna zostaje bez daty. Dla polskiego tekstu zdjecie ogonkow
    # zachowuje dlugosc znak w znak, wiec przesuniecia w oknie pozostaja zgodne.
    fragment = bez_ogonkow(tekst[:okno])

    kotwica = RE_KOTWICA.search(fragment)
    if kotwica:
        # Od kotwicy w prawo, bo data sentencji stoi pod naglowkiem rodzaju orzeczenia.
        ogon = fragment[kotwica.end():kotwica.end() + 400]
        # Filtr wyrazen procesowych obowiazuje takze tutaj. W sentencji data wydania
        # stoi PRZED zwrotem "po rozpoznaniu ... w dniu", wiec pominiecie daty
        # rozpoznania niczego nie traci, a bez tego filtru kazdy wyrok wydany po
        # rozprawie dostalby date rozprawy i rozbieznosc bylaby pozorna.
        for wzor in (RE_DATA_SLOWNA, RE_DATA_SLOWNA_BEZ_DNIA):
            for m in wzor.finditer(ogon):
                if RE_NIE_DATA_ORZECZENIA.search(ogon[max(0, m.start() - 110):m.start()]):
                    continue
                r, mm, d = int(m.group("r")), MIESIACE[m.group("m").lower()], int(m.group("d"))
                if _poprawna(r, mm, d):
                    return f"{r:04d}-{mm:02d}-{d:02d}", "kotwica-sentencji"

    for wzor, sposob in ((RE_DATA_SLOWNA, "slowna"), (RE_DATA_SLOWNA_BEZ_DNIA, "slowna-bez-dnia")):
        for m in wzor.finditer(fragment[:2500]):
            poprzedza = fragment[max(0, m.start() - 110):m.start()]
            if RE_NIE_DATA_ORZECZENIA.search(poprzedza):
                continue
            r, mm, d = int(m.group("r")), MIESIACE[m.group("m").lower()], int(m.group("d"))
            if _poprawna(r, mm, d):
                return f"{r:04d}-{mm:02d}-{d:02d}", sposob
        # Wzorzec bez slowa "dnia" jest slabszy, wiec dopuszczamy go dopiero wtedy,
        # gdy mocniejszy nic nie znalazl w calym oknie.

    for m in RE_DATA_KROPKI.finditer(fragment[:1500]):
        poprzedza = fragment[max(0, m.start() - 110):m.start()]
        if RE_NIE_DATA_ORZECZENIA.search(poprzedza):
            continue
        d, mm, r = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if _poprawna(r, mm, d):
            return f"{r:04d}-{mm:02d}-{d:02d}", "kropki"

    return None, "nie-znaleziono"


def data_z_wiersza_zrzutu(tekst):
    """Data ISO z pierwszego wiersza zrzutu katalogowego. Glos zalezny — pochodzi
    z tego samego katalogu, co kolumna `data_wyroku`, wiec sluzy do wykrycia, ze
    kolumna i katalog rozjechaly sie miedzy soba, a nie do rozstrzygniecia."""
    if not tekst:
        return None
    pierwszy = tekst[:300].split("\n", 1)[0]
    m = RE_WIERSZ_ZRZUTU.match(pierwszy)
    if not m:
        return None
    r, mm, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    return f"{r:04d}-{mm:02d}-{d:02d}" if _poprawna(r, mm, d) else None


# ---------------------------------------------------------------------------
# Sad i wydzial
# ---------------------------------------------------------------------------

# Nazwa rodzajowa to nazwa bez wskazania jednostki. Pozycja z taka nazwa nie jest
# przypieta do sadu, choc pole `sad` jest niepuste — dlatego liczymy ja osobno.
NAZWY_RODZAJOWE = {
    "sad powszechny", "sad apelacyjny", "sad okregowy", "sad rejonowy",
    "sad", "sad najwyzszy", "brak", "nieznany", "",
}

# Nazwa sadu w tresci. Granice nazwy wyznacza to, co po niej stoi: oznaczenie
# wydzialu (czesto poprzedzone cyfra rzymska: "Sad Okregowy w Bialymstoku VIII
# Wydzial Pracy"), zwrot "w skladzie", przecinek albo mysnik przed nazwa wlasna
# sadu szczegolnego. Bez cyfry rzymskiej w wyprzedzeniu numer wydzialu wchodzi
# do nazwy miejscowosci i nazwa nie laczy sie z taksonomia.
RE_SAD_W_TRESCI = re.compile(
    r"S\s?[ąa]\s?d\s+(?P<szczebel>Apelacyjn\w+|Okr[ęe]gow\w+|Rejonow\w+|Wojew[óo]dzk\w+)"
    r"\s+(?P<gdzie>(?:w|we|dla)\s+[^,\n]{2,55}?)"
    r"(?=\s+(?:[IVXLC]{1,6}\s+)?(?:Wydzia|W\s?y\s?d\s?z|w\s+sk[łl]ad|w\s+nast|w\s+os|,|[-–]\s*S[ąa]d|$))",
    re.IGNORECASE,
)

# Ogony, ktore mimo wyprzedzenia zostaja na koncu nazwy miejscowosci: samotna cyfra
# rzymska (numer wydzialu), urwany przyimek, urwany myslnik.
_OGON_NAZWY_SADU = re.compile(r"(?:\s+(?:[IVXLC]{1,6}|we?|dla|-|–))+$", re.IGNORECASE)


def oczysc_miejsce_sadu(gdzie):
    """Nazwa miejsca po odcieciu ogona, ktory nie nalezy do nazwy jednostki."""
    s = _WIELOSPACJA.sub(" ", gdzie or "").strip()
    poprzednia = None
    while s and s != poprzednia:
        poprzednia = s
        s = _OGON_NAZWY_SADU.sub("", s).strip()
    return s

# Nazwa wydzialu. Drugi czlon nazwy bierzemy z zamknietej listy, a nie jako dowolne
# slowo z wielkiej litery — inaczej "Wydzial Cywilny Sad Okregowy" wciagnalby nazwe
# sadu do nazwy wydzialu. Czlon "Odwolawczy" musi byc odczytany, bo to on odroznia
# wydzial pierwszej instancji od odwolawczego przy tej samej wlasciwosci rzeczowej.
_CZLON_WYDZIALU = (r"(?:Odwo[łl]awczy|Zamiejscowy|Gospodarczy|Rodzinny|Wykonawczy|"
                   r"Penitencjarny|Egzekucyjny|Upad[łl]o[śs]ciowy|Restrukturyzacyjny|"
                   r"Karny|Cywilny|Handlowy)")
RE_WYDZIAL_W_TRESCI = re.compile(
    r"Wydzia[łl]\s+(?P<numer>[IVXLC]{1,6})?\s*(?P<nazwa>[A-ZŁŚŻŹĆŃÓĘĄ][a-ząćęłńóśżź]{3,30}"
    r"(?:\s+(?:i|oraz|do\s+spraw|ds\.)\s+[A-Za-ząćęłńóśżźĄĆĘŁŃÓŚŻŹ][a-ząćęłńóśżź]{3,30})*"
    r"(?:\s+" + _CZLON_WYDZIALU + r")?)",
)

# Numer wydzialu bywa tez podany cyfra rzymska przed nazwa: "I Wydzial Cywilny".
RE_WYDZIAL_ODWROCONY = re.compile(
    r"(?<![A-Za-z])(?P<numer>[IVXLC]{1,6})\s+Wydzia[łl]\s+(?P<nazwa>[A-ZŁŚŻŹĆŃÓĘĄ][a-ząćęłńóśżź]{3,30})"
)

RZYMSKIE = {
    "I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8,
    "IX": 9, "X": 10, "XI": 11, "XII": 12, "XIII": 13, "XIV": 14, "XV": 15,
    "XVI": 16, "XVII": 17, "XVIII": 18, "XIX": 19, "XX": 20, "XXI": 21,
    "XXII": 22, "XXIII": 23, "XXIV": 24, "XXV": 25, "XXVI": 26, "XXVII": 27,
    "XXVIII": 28, "XXIX": 29, "XXX": 30,
}


def klucz_sadu(nazwa):
    """Klucz porownawczy nazwy sadu: bez ogonkow, male litery, jedna spacja,
    bez skrotow zapisu miejscowosci. Pod tym kluczem laczymy nazwe wyluskana
    z tresci z nazwa urzedowa z taksonomii."""
    if not nazwa:
        return ""
    s = bez_ogonkow(nazwa).lower()
    s = s.replace("–", "-").replace("—", "-")
    s = re.sub(r"[^a-z0-9 \-]+", " ", s)
    s = s.replace(" we ", " w ")
    # Myslnik w nazwie zlozonej ("Warszawy-Srodmiescia") bywa pisany ze spacjami,
    # bez spacji albo polpauza. Sprowadzamy do jednej postaci, inaczej ta sama
    # jednostka daje trzy rozne klucze.
    s = re.sub(r"\s*-\s*", "-", s)
    s = _WIELOSPACJA.sub(" ", s).strip()
    # Skrot urzedowy stolicy. Taksonomia pisze go slowami, Portal skrotem.
    s = re.sub(r"\bm\s*st\b", "miasta stolecznego", s)
    return s


def szczebel_z_kodu_portalu(court_id):
    """Szczebel sadu wprost z osmiocyfrowego kodu Portalu Orzeczen.

    Kod ma budowe 15|AA|OO|RR: staly przedrostek 15, numer apelacji, numer okregu
    w apelacji, numer rejonu w okregu. Zera na pozycji okregu i rejonu oznaczaja
    sam sad apelacyjny, zero na pozycji rejonu — sam sad okregowy. Regula jest
    sprawdzalna na materiale: 15450000 to Sad Apelacyjny w Warszawie, 15450500
    Sad Okregowy w Warszawie, 15450525 sad rejonowy okregu warszawskiego.
    Szczebel z kodu jest pewniejszy niz szczebel wyluskany z tresci, bo nie zalezy
    od jakosci konwersji tekstu.
    """
    if not court_id or len(str(court_id)) != 8 or not str(court_id).isdigit():
        return None, None, None
    k = str(court_id)
    apelacja, okreg, rejon = k[2:4], k[4:6], k[6:8]
    if okreg == "00" and rejon == "00":
        szczebel = "apelacyjny"
    elif rejon == "00":
        szczebel = "okregowy"
    else:
        szczebel = "rejonowy"
    return szczebel, apelacja, okreg


# Kod repertorium -> wlasciwosc rzeczowa wydzialu. Odwzorowanie jest recznie
# ustalone, bo slownik `wlasciwosc-rzeczowa.json` opisuje wydzialy, a nie kody
# repertorium, i nikt tych dwoch list nie zszyl. Kody wzieto z rozkladu
# `kody-repertorium.json` ograniczonego do organow SA, SO, SR.
KOD_NA_WLASCIWOSC = {
    "C": "cywilny", "CA": "odwolawczy_cywilny", "CZ": "odwolawczy_cywilny",
    "ACA": "odwolawczy_cywilny", "ACZ": "odwolawczy_cywilny", "ACT": "odwolawczy_cywilny",
    "NC": "cywilny", "NS": "cywilny", "NSM": "rodzinny", "CO": "cywilny",
    "CPS": "cywilny", "CG": "cywilny", "CUPR": "cywilny", "CUPR.": "cywilny",
    "K": "karny", "KA": "odwolawczy_karny", "KZ": "odwolawczy_karny",
    "AKA": "odwolawczy_karny", "AKZ": "odwolawczy_karny", "AKO": "karny",
    "KO": "karny", "KP": "karny", "KS": "karny", "KOW": "penitencjarny",
    "KOP": "penitencjarny", "W": "karny", "WA": "odwolawczy_karny",
    "WZ": "odwolawczy_karny", "WS": "karny", "WSC": "karny",
    "R": "rodzinny", "RC": "rodzinny", "RNS": "rodzinny", "RNSM": "rodzinny",
    "RCO": "rodzinny", "RO": "rodzinny", "NKD": "rodzinny", "NW": "rodzinny",
    "P": "pracy", "PM": "pracy", "PA": "pracy", "PO": "pracy", "PU": "pracy_ubezpieczen",
    "U": "ubezpieczen", "UA": "ubezpieczen", "AUA": "ubezpieczen", "AUZ": "ubezpieczen",
    "APA": "pracy", "APZ": "pracy", "AP": "pracy", "UZ": "ubezpieczen",
    "G": "gospodarczy", "GC": "gospodarczy", "GA": "gospodarczy", "GZ": "gospodarczy",
    "AGA": "gospodarczy", "AGZ": "gospodarczy", "GNC": "gospodarczy",
    "GCO": "gospodarczy", "GUP": "upadlosciowy", "GU": "upadlosciowy",
    "GR": "upadlosciowy", "GRP": "upadlosciowy", "GRS": "upadlosciowy",
    "NGC": "gospodarczy", "GW": "krs", "NS-REJ": "krs", "NS-REJ.KRS": "krs",
    "AMC": "gospodarczy", "AMA": "gospodarczy", "AME": "gospodarczy",
    "AMT": "gospodarczy", "AMR": "gospodarczy", "AMK": "gospodarczy",
    "AMG": "gospodarczy", "AMZ": "gospodarczy",
    "KW": "ksiag_wieczystych", "DZKW": "ksiag_wieczystych",
    "CZW": "wlasnosci_intelektualnej", "GWZ": "wlasnosci_intelektualnej",
    "CO-ODW": "cywilny", "S": "wizytacyjny", "WSC-": "karny",
}

# Wlasciwosc rzeczowa -> galaz prawa uzywana w `galezie-orzeczen.jsonl`.
WLASCIWOSC_NA_GALAZ = {
    "cywilny": "cywilne", "odwolawczy_cywilny": "cywilne",
    "karny": "karne", "odwolawczy_karny": "karne",
    "penitencjarny": "karne", "wykonawczy": "karne",
    "rodzinny": "rodzinne",
    "pracy": "pracy-ubezpieczen", "ubezpieczen": "pracy-ubezpieczen",
    "pracy_ubezpieczen": "pracy-ubezpieczen",
    "gospodarczy": "gospodarcze", "upadlosciowy": "gospodarcze",
    "krs": "gospodarcze", "rejestr_zastawow": "gospodarcze",
    "ksiag_wieczystych": "cywilne",
    "wlasnosci_intelektualnej": "cywilne",
}
