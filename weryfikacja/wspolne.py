"""Wspólne reguły odczytu orzeczeń — normalizacja sygnatury, odczyt daty i sygnatury
z nagłówka własnej treści orzeczenia, rozpoznanie kodu repertorium.

Reguły są tu, a nie w każdym etapie osobno, bo etap skanujący treść i etap składający
wykaz muszą liczyć te same rzeczy tak samo — inaczej porównanie daty z metryki z datą
z nagłówka mierzyłoby różnicę reguł, a nie różnicę danych.
"""

import re
import unicodedata

# Czytamy bajty i dzielimy po b"\n", nigdy przez str.splitlines(). splitlines() łamie
# także na U+0085 i U+2028, które występują w treści orzeczeń (skany, konwersje z RTF)
# i rozrywają wiersz JSON w połowie, dając ciche uszkodzenie rekordu.
ROZDZIELACZ_WIERSZY = b"\n"

MIESIACE = {
    "stycznia": 1, "styczeń": 1, "styczen": 1,
    "lutego": 2, "luty": 2,
    "marca": 3, "marzec": 3,
    "kwietnia": 4, "kwiecień": 4, "kwiecien": 4,
    "maja": 5, "maj": 5,
    "czerwca": 6, "czerwiec": 6,
    "lipca": 7, "lipiec": 7,
    "sierpnia": 8, "sierpień": 8, "sierpien": 8,
    "września": 9, "wrzesnia": 9, "wrzesień": 9, "wrzesien": 9,
    "października": 10, "pazdziernika": 10, "październik": 10, "pazdziernik": 10,
    "listopada": 11, "listopad": 11,
    "grudnia": 12, "grudzień": 12, "grudzien": 12,
}
_NAZWY_MIESIECY = "|".join(sorted(MIESIACE, key=len, reverse=True))

# Data słowna w nagłówku sentencji: „Dnia 14 lutego 2013 r.", „z dnia 3 stycznia 2014 r."
# Kontekstu poprzedzającego NIE wolno wciągać do samego wzorca jako grupy niechciwej —
# silnik dopasuje wtedy grupę pustą, zaczynając od słowa „dnia", i filtr cytowań nigdy
# nic nie zobaczy. Kontekst oglądamy osobno, na wycinku tekstu przed dopasowaniem.
RE_DATA_SLOWNA = re.compile(
    r"\bdnia\s+(?P<d>\d{1,2})\s+(?P<m>" + _NAZWY_MIESIECY + r")\s+(?P<r>(?:19|20)\d{2})",
    re.IGNORECASE,
)

# Nagłówek sentencji. Rodzaj orzeczenia zapisany wersalikami stoi w samodzielnym wierszu
# sentencji; ta sama nazwa w odmianie („wyrokiem", „od postanowienia") to zawsze cytat
# cudzego orzeczenia w uzasadnieniu, dlatego kotwicą jest wyłącznie zapis wersalikami.
RE_KOTWICA_ORZECZENIA = re.compile(
    r"(?:^|\n|\s)(WYROK|POSTANOWIENIE|UCHWA[ŁL]A|ZARZ[ĄA]DZENIE|NAKAZ ZAP[ŁL]ATY|ORZECZENIE|"
    r"WYROK ZAOCZNY|POSTANOWIENIE TRYBUNA[ŁL]U|WYROK TRYBUNA[ŁL]U)\b"
)

# Pierwszy wiersz zrzutu z serwisu orzeczeń: „... 2014-01-07 II FSK 3621/13".
# Ten wiersz pochodzi z tytułu strony źródłowej, nie z kolumn bazy zastanej — widać to
# po tym, że bywa z nimi sprzeczny — więc jest dowodem niezależnym.
RE_WIERSZ_ZRZUTU = re.compile(
    r"((?:19|20)\d{2})-(\d{2})-(\d{2})\s+"
    r"([IVXLC]{0,5}\s*[A-ZŁŚŻŹĆŃÓĘĄ][A-Za-zŁłŚśŻżŹźĆćŃńÓóĘęĄą./\-]{0,18}\s*\d{1,6}\s*/\s*\d{2,4})\s*$"
)

# „po rozpoznaniu ... w dniu X" — data rozpoznania sprawy. Dla postanowień wydawanych na
# posiedzeniu niejawnym pokrywa się z datą orzeczenia, dla wyroków po rozprawie bywa
# wcześniejsza. Odczytujemy ją, ale liczymy osobno i nie mieszamy do rozstrzygnięcia.
RE_DATA_ROZPOZNANIA = re.compile(
    r"po\s+rozpoznaniu[^.]{0,120}?\bw\s+dniu\s+(?P<d>\d{1,2})\s+(?P<m>" + _NAZWY_MIESIECY + r")\s+(?P<r>(?:19|20)\d{2})",
    re.IGNORECASE,
)

# Data ISO w nagłówku zrzutu (organy administracyjne, zrzut z serwisu orzeczeń).
RE_DATA_ISO = re.compile(r"\b((?:19|20)\d{2})-(\d{2})-(\d{2})\b")

# Wyrażenia, po których data jest datą rozprawy albo posiedzenia, a nie datą orzeczenia.
# Bez tego filtra „po rozpoznaniu na rozprawie w dniu 19 grudnia 2023 r." zostałoby
# odczytane jako data wyroku i wygenerowało fałszywą rozbieżność w każdym wyroku.
RE_NIE_DATA_ORZECZENIA = re.compile(
    r"(rozpozna|rozpraw|posiedzen|posiedzeni|wpłyn|wplyn|wniesion|złożon|zlozon|zaskarżon|zaskarzon"
    r"|otrzyman|doręczon|doreczon|zawart|urodzon|zgłoszen|zgloszen|wydan[ae]j|sporządzon|sporzadzon"
    r"|obowiązując|obowiazujac|umow|aktualny na|stan prawny|ogłoszon|ogloszon)",
    re.IGNORECASE,
)

# Data zrzutu katalogu („Stan prawny aktualny na: 2026-07-05") nie jest datą orzeczenia.
RE_STAN_PRAWNY = re.compile(r"[Ss]tan\s+prawny\s+aktualny\s+na\s*:?\s*((?:19|20)\d{2})-(\d{2})-(\d{2})")

# Sygnatura w nagłówku: „Sygn. akt II K 593/12", „Sygn. akt: KIO 2857/13", „sygn. I C 14/23".
RE_SYG_NAGLOWEK = re.compile(
    r"[Ss]ygn?(?:atura)?\s*\.?\s*(?:akt|akt\.)?\s*[:\s]\s*"
    r"([IVXLC]{0,5}\s*[A-ZŁŚŻŹĆŃÓĘĄ][A-Za-zŁłŚśŻżŹźĆćŃńÓóĘęĄą./\-]{0,18}\s*\d{1,6}\s*/\s*\d{2,4})"
)
# Sygnatura w wierszu tytułowym zrzutu: „II FSK 3621/13 - Postanowienie NSA".
RE_SYG_TYTUL = re.compile(
    r"^\s*([IVXLC]{0,5}\s*[A-ZŁŚŻŹĆŃÓĘĄ][A-Za-zŁłŚśŻżŹźĆćŃńÓóĘęĄą./\-]{0,18}\s*\d{1,6}\s*/\s*\d{2,4})\s*-\s*"
)

# Ogólny kształt sygnatury sądowej, do wyłuskania z dowolnego fragmentu nagłówka.
RE_SYG_OGOLNA = re.compile(
    r"\b([IVXLC]{1,5}\s+)?([A-ZŁŚŻŹĆŃÓĘĄ][A-Za-zŁłŚśŻżŹźĆćŃńÓóĘęĄą]{0,6}(?:\s*/\s*[A-Za-zŁłŚśŻżŹźĆćŃńÓóĘęĄą]{1,3})?)\s+(\d{1,6})\s*/\s*(\d{2,4})\b"
)

# Sygnatura sprawy TSUE: „C-430/13", „T-125/03 P".
RE_SYG_TSUE = re.compile(r"\b([CTF])\s*[-‑–]\s*(\d{1,4})\s*/\s*(\d{2,4})\b")

# Znaki, które powstają przy złym odczycie CP1250 jako czegoś innego. Ich obecność
# oznacza, że treść jest uszkodzona kodowaniem, a nie że orzeczenia brakuje.
RE_MOJIBAKE = re.compile(r"[āĒēĪīūŪŗŖĢģĶķĻļŅņ]|Ã[-¿]|Â[-¿]|â€")

PROG_KADLUBKA = 500  # znaków — poniżej tego treść nie niesie uzasadnienia, tylko metrykę

_RE_WIELOSPACJA = re.compile(r"\s+")


def normalizuj_sygnature(syg):
    """Sygnatura do porównań: wielkie litery bez ogonków, jedna spacja, bez dopisków
    w rodzaju „upr" czy „(...)". Porównanie sygnatur między bazą zastaną a Portalem
    Orzeczeń musi być odporne na zapis „I SA/Wa" kontra „I SA/WA" i na spacje wokół
    ukośnika — inaczej część wspólna wyszłaby sztucznie mała."""
    if not syg:
        return ""
    s = unicodedata.normalize("NFKD", str(syg))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("ł", "l").replace("Ł", "L")
    s = s.upper()
    s = s.replace("‑", "-").replace("–", "-").replace("—", "-")
    s = re.sub(r"[^A-Z0-9/\- ]+", " ", s)
    s = re.sub(r"\s*/\s*", "/", s)
    s = re.sub(r"\s*-\s*", "-", s)
    s = _RE_WIELOSPACJA.sub(" ", s).strip()
    # Dopiski proceduralne po numerze sprawy nie zmieniają tożsamości sprawy.
    s = re.sub(r"\s+(UPR|ZA|UZ|N|S|P)$", "", s)
    return s


def rdzen_sygnatury(syg_norm):
    """Rdzeń sygnatury: kod repertorium + numer + rocznik, bez oznaczenia wydziału
    (cyfry rzymskiej z przodu). Portal Orzeczeń i baza zastana bywają niezgodne co do
    wydziału przy tej samej sprawie, więc rdzeń służy jako klucz zapasowy dopasowania."""
    if not syg_norm:
        return ""
    s = re.sub(r"^[IVXLC]{1,5}\s+", "", syg_norm)
    return s


def odczytaj_kod_repertorium(syg_norm):
    """Kod repertorium z sygnatury znormalizowanej. Kod stoi między numerem wydziału
    a numerem sprawy i to on niesie gałąź prawa."""
    if not syg_norm:
        return None
    m = re.match(r"^(?:[IVXLC]{1,5}\s+)?([A-Z][A-Z/]{0,12})\s+\d+/\d+", syg_norm)
    if m:
        return m.group(1)
    m = RE_SYG_TSUE.match(syg_norm)
    if m:
        return m.group(1)
    return None


ZASIEG_WSTECZ = 70   # znaków kontekstu przed datą, w których szukamy słowa cytującego
ZASIEG_PO_KOTWICY = 300  # znaków po nazwie rodzaju orzeczenia, w których stoi jego data


def _data_z_dopasowania(m):
    d, mies, r = int(m.group("d")), MIESIACE[m.group("m").lower()], int(m.group("r"))
    if not (1 <= d <= 31):
        return None
    return f"{r:04d}-{mies:02d}-{d:02d}"


def _jest_cytatem(tekst, poczatek):
    """Czy data stojąca w tym miejscu jest datą cudzego orzeczenia albo czynności innej
    niż wydanie tego orzeczenia. Rozstrzyga rzeczywisty kontekst przed datą — „wyrokiem
    Naczelnego Sądu Administracyjnego z dnia 1 lipca 2010 r." to cytat, nie data sprawy."""
    return bool(RE_NIE_DATA_ORZECZENIA.search(tekst[max(0, poczatek - ZASIEG_WSTECZ):poczatek]))


# Początek narracji sentencji. Wszystko, co stoi za tym zwrotem, opisuje przebieg sprawy
# i cytuje orzeczenia niższych instancji — sygnatury i daty stamtąd są cudze. Własna
# sygnatura sprawy stoi zawsze PRZED tym miejscem, w nagłówku pisma.
RE_POCZATEK_SENTENCJI = re.compile(
    r"(Sentencja\b|w\s+sk[łl]adzie\b|po\s+rozpoznaniu\b|w\s+sprawie\s+ze\s+skargi\b|"
    r"UZASADNIENIE\b|Uzasadnienie\b)"
)


def odczytaj_odczyty_daty(tekst, okno=6000):
    """Zwraca słownik niezależnych odczytów daty wydania orzeczenia z jego własnej treści.

    Zamiast jednej „daty z nagłówka" zbieramy wszystkie, jakie da się wyłuskać, bo
    dopiero ich zgodność albo rozbieżność rozstrzyga, czy metryka jest wiarygodna.
    Jeden odczyt zgodny z metryką niczego nie dowodzi, gdy pochodzi z tego samego
    zrzutu, z którego metrykę wzięto; dwa odczyty zgodne ze sobą, a niezgodne z metryką,
    dowodzą już wprost, że metryka jest błędna.

    Odczyty:
    - `kotwica` — nazwa rodzaju orzeczenia wersalikami, a zaraz po niej „Dnia X".
      To nagłówek sentencji i jedyne miejsce, gdzie sąd zapisuje datę wydania.
    - `zrzut` — pierwszy wiersz zrzutu z serwisu orzeczeń. Pochodzi z tytułu strony
      źródłowej, nie z kolumn bazy zastanej — widać to po tym, że bywa z nimi sprzeczny.
    - `rozpoznanie` — „po rozpoznaniu w dniu X". Dla postanowień wydawanych na
      posiedzeniu niejawnym pokrywa się z datą wydania, dla wyroków po rozprawie bywa
      wcześniejsza, więc sam w sobie nie przesądza o błędzie metryki.
    """
    odczyty = {}
    if not tekst:
        return odczyty
    fragment = tekst[:okno]

    for mk in RE_KOTWICA_ORZECZENIA.finditer(fragment):
        po_kotwicy = fragment[mk.end():mk.end() + ZASIEG_PO_KOTWICY]
        znaleziona = None
        for m in RE_DATA_SLOWNA.finditer(po_kotwicy):
            if _jest_cytatem(po_kotwicy, m.start()):
                continue
            znaleziona = _data_z_dopasowania(m)
            if znaleziona:
                break
        if znaleziona:
            odczyty["kotwica"] = znaleziona
            break

    pierwszy_wiersz = fragment.split("\n", 1)[0]
    m = RE_WIERSZ_ZRZUTU.search(pierwszy_wiersz)
    if m:
        mies, dzien = int(m.group(2)), int(m.group(3))
        if 1 <= mies <= 12 and 1 <= dzien <= 31:
            odczyty["zrzut"] = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"

    m = RE_DATA_ROZPOZNANIA.search(fragment)
    if m:
        data = _data_z_dopasowania(m)
        if data:
            odczyty["rozpoznanie"] = data

    return odczyty


# Kolejność wiarygodności odczytów daty: nagłówek sentencji jest zapisem sądu, wiersz
# zrzutu tytułem strony źródłowej, data rozpoznania tylko poszlaką.
KOLEJNOSC_ODCZYTOW_DATY = ("kotwica", "zrzut", "rozpoznanie")


def odczytaj_date_z_naglowka(tekst, okno=6000):
    """Jeden najlepszy odczyt daty: (data albo None, sposób, czy dowód niezależny)."""
    odczyty = odczytaj_odczyty_daty(tekst, okno)
    for sposob in KOLEJNOSC_ODCZYTOW_DATY:
        if sposob in odczyty:
            return odczyty[sposob], sposob, True
    return None, ("brak-tresci" if not tekst else "nie-znaleziono"), False


def odczytaj_sygnature_z_naglowka(tekst, okno=6000):
    """Zwraca (sygnatura surowa albo None, sposób odczytu, czy dowód niezależny).

    Ta sama pułapka co przy dacie, tylko ostrzejsza: przy zażaleniach i skargach
    kasacyjnych sentencja zaczyna się od przytoczenia sygnatury orzeczenia zaskarżonego
    („zażalenia na postanowienie Wojewódzkiego Sądu Administracyjnego z dnia ...,
    sygn. akt IV SA/Wa 1749/13"), która stoi bliżej początku niż sygnatura własna.
    Dlatego „Sygn. akt" czytamy wyłącznie z części pisma PRZED początkiem narracji
    sentencji — nie z okna o zgadywanej długości, bo długość nagłówka jest różna.
    """
    if not tekst:
        return None, "brak-tresci", False
    fragment = tekst[:okno]

    pierwszy_wiersz = fragment.split("\n", 1)[0]
    m = RE_WIERSZ_ZRZUTU.search(pierwszy_wiersz)
    if m:
        return _RE_WIELOSPACJA.sub(" ", m.group(4)).strip(), "wiersz-zrzutu", True

    m = RE_SYG_TYTUL.search(pierwszy_wiersz)
    if m:
        return _RE_WIELOSPACJA.sub(" ", m.group(1)).strip(), "wiersz-tytulowy", True

    ciecie = RE_POCZATEK_SENTENCJI.search(fragment)
    naglowek = fragment[:ciecie.start()] if ciecie else fragment[:1500]

    for m in RE_SYG_NAGLOWEK.finditer(naglowek):
        if _jest_cytatem(naglowek, m.start()):
            continue
        return _RE_WIELOSPACJA.sub(" ", m.group(1)).strip(), "sygn-akt", True

    m = RE_SYG_TSUE.search(fragment[:800])
    if m:
        return f"{m.group(1)}-{m.group(2)}/{m.group(3)}", "tsue", True

    for wiersz in naglowek.split("\n")[:6]:
        m = RE_SYG_TYTUL.search(wiersz)
        if m:
            return _RE_WIELOSPACJA.sub(" ", m.group(1)).strip(), "wiersz-tytulowy", True

    return None, "nie-znaleziono", False


def normalizuj_tresc_do_sumy(tekst):
    """Treść sprowadzona do postaci porównywalnej: bez powtórzonych białych znaków,
    bez różnic w łamaniu wiersza. Dwa zrzuty tego samego orzeczenia z różnych źródeł
    różnią się układem spacji, a nie treścią — suma kontrolna liczona po surowym
    tekście przegapiłaby taki duplikat."""
    if not tekst:
        return ""
    return _RE_WIELOSPACJA.sub(" ", tekst).strip()
