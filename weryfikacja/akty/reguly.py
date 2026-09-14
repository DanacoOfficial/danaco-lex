"""Wspólne stałe i reguły wykrywania wad dla weryfikacji zbioru aktów prawnych.

Moduł stoi w podkatalogu `akty/`, bo katalog `weryfikacja/` jest współdzielony
z weryfikacją orzeczeń i ma tam własny moduł o nazwie `wspolne`.

Każda reguła ma komentarz wyjaśniający, dlaczego próg jest taki, a nie inny.
Progi dobrano do materiału Dziennika Ustaw i Monitora Polskiego, nie do
dowolnego korpusu tekstowego.
"""

import os
import re

KATALOG_PROJEKTU = "/danaco/projekty/danaco-lex"
KATALOG_ZRODEL = os.path.join(KATALOG_PROJEKTU, "zrodla", "akty-prawne")
KATALOG_WYCIAGU = os.path.join(KATALOG_PROJEKTU, "zrodla", "wyciag")
KATALOG_WERYFIKACJI = os.path.join(KATALOG_PROJEKTU, "weryfikacja", "akty")
KATALOG_WYNIKU = os.path.join(KATALOG_WERYFIKACJI, "wynik")

PLIK_REJESTRU = os.path.join(
    KATALOG_ZRODEL, "eli-rejestr-2026", "rejestr-164434-aktow.json"
)

# Korpusy treści. Klucz to nazwa użyta w polu "zrodla" wykazu.
# "w_trakcie_pobierania" oznacza katalog, do którego w chwili skanu dopisywał
# inny proces: pliki mogą być ucięte, więc ich wady opisujemy warunkowo.
KORPUSY = {
    "eli-U": {
        "katalog": os.path.join(KATALOG_ZRODEL, "eli-U"),
        "postac": "ujednolicony",
        "w_trakcie_pobierania": False,
    },
    "eli-T": {
        "katalog": os.path.join(KATALOG_ZRODEL, "eli-T"),
        "postac": "jednolity-ogloszony",
        "w_trakcie_pobierania": True,
    },
    "eli-W": {
        "katalog": os.path.join(KATALOG_ZRODEL, "eli-W"),
        "postac": "edytowalny",
        "w_trakcie_pobierania": False,
    },
    "eli-sejm-html": {
        "katalog": os.path.join(KATALOG_ZRODEL, "eli-sejm-html"),
        "postac": "ogloszony",
        "w_trakcie_pobierania": False,
    },
    "eli-sejm-pdf": {
        "katalog": os.path.join(KATALOG_ZRODEL, "eli-sejm-pdf"),
        "postac": "ogloszony",
        "w_trakcie_pobierania": False,
    },
    "nalegalu": {
        "katalog": os.path.join(KATALOG_ZRODEL, "nalegalu-cc0", "rozpakowane"),
        "postac": "markdown-cc0",
        "w_trakcie_pobierania": False,
    },
}

# ---------------------------------------------------------------------------
# Progi wykrywania wad
# ---------------------------------------------------------------------------

# Zaślepka HTML. Najkrótsza rzetelna strona ISAP z treścią aktu ma kilkanaście
# tysięcy bajtów; strony błędu i puste szkielety mieszczą się poniżej 3 kB.
# Próg przyjęto za wcześniejszym pomiarem na tym samym korpusie, żeby liczba
# zaślepek była porównywalna między przebiegami.
PROG_ZASLEPKI_HTML = 3000

# PDF bez warstwy tekstowej. Nie używamy zera znaków, bo skan potrafi zwrócić
# kilkanaście znaków śmieci ze stopki albo numeru strony. 200 znaków to mniej
# niż tytuł najkrótszego rozporządzenia, więc poniżej tego progu tekstu
# użytecznego na pewno nie ma.
PROG_PDF_BEZ_TEKSTU = 200

# Bełkot OCR. Liczymy udział wyrazów zawierających znak spoza alfabetu
# polskiego, cyfr i typowej interpunkcji. W poprawnym tekście prawnym udział
# takich wyrazów to ułamek procenta (obce nazwy własne, symbole walut).
# Przy 12 % tekst jest już nieczytelny dla człowieka i bezużyteczny dla
# wyszukiwania pełnotekstowego, dlatego to jest granica wady.
PROG_BELKOTU_OCR = 0.12

# Zła diakrytyka z czcionki Univers-PL. Żądamy co najmniej 5 wystąpień
# i udziału ponad 0,02 %, żeby pojedynczy symbol w tabeli nie fałszował wyniku.
MIN_ZNAKOW_UNIVERS_PL = 5
PROG_UDZIALU_UNIVERS_PL = 0.0002

# Znaki charakterystyczne dla błędnego odczytu czcionki Univers-PL:
# ∏ zamiast ł, à zamiast ą, ´ zamiast ę, ˝ zamiast ż, Ê zamiast Ę, Í zamiast ń.
ZNAKI_UNIVERS_PL = "∏àÊÍ˝´¸"

# Same te znaki nie wystarczą do rozpoznania wady, bo „à" jest zwykłą literą
# francuską, a Dziennik Ustaw drukuje umowy międzynarodowe dwujęzycznie —
# ręcznie przepisane traktaty z lat dwudziestych dostawały przez to fałszywą
# wadę. Wymagamy obecności znaku, który w żadnym języku obcym Dziennika nie
# występuje: ∏ albo Ê.
ZNAKI_ROZSTRZYGAJACE_UNIVERS_PL = "∏Ê"

# Strony zapory aplikacyjnej zwracane z kodem HTTP 200. Serwer ISAP oddawał
# stronę JavaScript z identyfikatorem zgłoszenia zamiast treści aktu.
WZORCE_ZAPORY = (
    b"support ID",
    b"Support ID",
    b"Please enable JavaScript",
    b"Request unsuccessful",
    b"The requested URL was rejected",
)

# Dozwolone znaki w tekście prawnym. Wszystko poza tym zbiorem uznajemy przy
# ocenie bełkotu za znak obcy.
_ALFABET_POLSKI = set(
    "aąbcćdeęfghijklłmnńoóprsśtuwyzźżAĄBCĆDEĘFGHIJKLŁMNŃOÓPRSŚTUWYZŹŻ"
)
_ALFABET_LACINSKI = set("qvxQVX")  # nazwy własne i skróty łacińskie
_CYFRY = set("0123456789")
_INTERPUNKCJA = set(" \t\r\n.,;:!?-–—()[]{}\"'„”«»/\\§%°&+=*_<>|@#$~^`…·•")
ZNAKI_DOZWOLONE = _ALFABET_POLSKI | _ALFABET_LACINSKI | _CYFRY | _INTERPUNKCJA

_WYRAZ = re.compile(r"\S+")
_ZNACZNIK_HTML = re.compile(rb"<[^>]{0,4000}>")
_SKRYPT_STYL = re.compile(rb"<(script|style)\b.*?</\1>", re.IGNORECASE | re.DOTALL)


def tekst_z_html(surowy: bytes) -> str:
    """Zgrubne odarcie HTML ze znaczników.

    Nie używamy parsera drzewa, bo interesuje nas wyłącznie statystyka znaków,
    a parser na 39 tysiącach plików po 180 kB kosztowałby godziny.
    """
    bez_skryptow = _SKRYPT_STYL.sub(b" ", surowy)
    bez_znacznikow = _ZNACZNIK_HTML.sub(b" ", bez_skryptow)
    tekst = bez_znacznikow.decode("utf-8", "replace")
    return (
        tekst.replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
    )


def udzial_belkotu(tekst: str) -> float:
    """Udział wyrazów zawierających znak spoza alfabetu polskiego."""
    wyrazy = _WYRAZ.findall(tekst)
    if len(wyrazy) < 30:
        # Na krótkim urywku statystyka jest niemiarodajna; zwracamy 0, a brak
        # tekstu wychwytuje osobna reguła PROG_PDF_BEZ_TEKSTU.
        return 0.0
    obce = 0
    for wyraz in wyrazy:
        for znak in wyraz:
            if znak not in ZNAKI_DOZWOLONE:
                obce += 1
                break
    return obce / len(wyrazy)


def licznik_univers_pl(tekst: str) -> int:
    """Liczba znaków charakterystycznych dla zepsutej czcionki Univers-PL."""
    zbior = set(ZNAKI_UNIVERS_PL)
    return sum(1 for znak in tekst if znak in zbior)


def ocen_tekst(tekst: str) -> dict:
    """Miary jakości tekstu wraz z listą wad wykrytych na jego podstawie."""
    znakow = len(tekst)
    wady = []
    belkot = udzial_belkotu(tekst)
    univers = licznik_univers_pl(tekst)
    udzial_univers = univers / znakow if znakow else 0.0
    rozstrzygajacy = any(z in tekst for z in ZNAKI_ROZSTRZYGAJACE_UNIVERS_PL)
    if belkot >= PROG_BELKOTU_OCR:
        wady.append("belkot-ocr")
    if (
        rozstrzygajacy
        and univers >= MIN_ZNAKOW_UNIVERS_PL
        and udzial_univers >= PROG_UDZIALU_UNIVERS_PL
    ):
        wady.append("zla-diakrytyka-univers-pl")
    return {
        "znakow": znakow,
        "udzial_belkotu": round(belkot, 5),
        "znakow_univers_pl": univers,
        "wady": wady,
    }


def czy_zapora(surowy: bytes) -> bool:
    """Czy odpowiedź to strona zapory aplikacyjnej udająca treść."""
    probka = surowy[:20000]
    return any(wzorzec in probka for wzorzec in WZORCE_ZAPORY)
