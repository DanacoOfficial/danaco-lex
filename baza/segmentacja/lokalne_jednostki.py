"""Rozbiór treści aktu prawa miejscowego na jednostki redakcyjne.

Wejściem jest pełny tekst aktu z `prawo_miejscowe_budowa.tekst_aktu` (pdftotext
-layout). Wyjściem jest drzewo jednostek: paragraf → ustęp → punkt → litera,
obok nich załączniki. Wynik jedzie do `prawo_miejscowe_budowa.jednostka_redakcyjna`.

Zasada nadrzędna: lepiej nie pociąć niż pociąć źle. Akt, którego budowy reguły
nie rozstrzygają jednoznacznie, zostaje z samym pełnym tekstem i trafia do
`prawo_miejscowe_budowa.kolejka_reczna` z powodem. Granic przepisu nie zgadujemy.

ROZSTRZYGNIĘCIE O ZAŁĄCZNIKACH
──────────────────────────────
Załącznik uchwały miejscowej to najczęściej tabela budżetowa, plan albo wykaz —
materiał, który nie ma budowy przepisu i którego dzielić na paragrafy nie wolno.
Rozstrzygnięcie: każdy załącznik jest jedną jednostką poziomu `zalacznik`,
z pełną treścią i bez dzieci. Nie jest ani paragrafem, ani dzieckiem paragrafu —
stoi obok części normatywnej, na tym samym poziomie co paragraf, bez rodzica.

Powód jest twardy, nie estetyczny. W tabelach budżetowych znak `§` oznacza
paragraf KLASYFIKACJI BUDŻETOWEJ (`§ 4210 Zakup materiałów`), a `Rozdział` —
rozdział klasyfikacji (`Rozdział 80153`). Gdyby skaner treści wszedł w załącznik,
wziąłby kilkadziesiąt pozycji tabeli za przepisy. Dlatego korpus normatywny jest
odcinany na pierwszym nagłówku załącznika i dopiero on jest skanowany.

CO ROZPOZNAJEMY
───────────────
* paragraf  — `§ 1.`, `§ 1a.` na początku wiersza albo za kropką w środku wiersza;
              kropka po numerze jest wymagana (patrz komentarz przy `WZ_PARAGRAF`);
* ustęp     — `1.` na początku wiersza albo tuż za znacznikiem paragrafu
              (`§ 1. 1. Gmina powierza…` — tak składa większość dzienników);
* punkt     — `1)` na początku wiersza;
* litera    — `a)` na początku wiersza;
* załącznik — wiersz `Załącznik`, `Załącznik Nr 3 do uchwały…`, `Tabela Nr 1 do uchwały…`.

Tiretu (`– …`) NIE rozpoznajemy. Myślnik na początku wiersza nie daje się odróżnić
od przeniesienia wyrazu i od kreski w tabeli; zgadywanie łamałoby zasadę nadrzędną.

NUMERACJA JAKO SPRAWDZIAN, NIE JAKO OZDOBA
──────────────────────────────────────────
Znacznik jest znacznikiem dopiero wtedy, gdy jego numer jest tym, którego się w tym
miejscu spodziewamy: pierwszy w ciągu to 1 (albo `a` przy literach), każdy następny
o jeden większy. `§ 4210` z tabeli budżetowej nie przejdzie tego sprawdzianu i
zostaje zwykłym tekstem. Dzięki temu nie trzeba odgadywać, czy wiersz jest tabelą.

Ciąg dopuszcza przyrostek literowy jednostki wtrąconej nowelizacją: 1, 1a, 1b, 2.

KIEDY AKT IDZIE DO KOLEJKI ZAMIAST DO BAZY
──────────────────────────────────────────
* brak choćby jednego paragrafu w korpusie (sprawozdanie, ogłoszenie, wyrok);
* korpus krótszy niż 200 znaków;
* paragrafów ponad 300 albo pojedyncza jednostka normatywna dłuższa niż 8 000
  znaków — tyle ma tabela budżetowa wstawiona wprost pod paragrafem, bez nagłówka
  załącznika; najdłuższy prawdziwy przepis w oglądanej próbce miał 4 872 znaki;
* jednostka dłuższa niż 2 000 znaków, w której cyfry stanowią ponad 15 % treści —
  tak wygląda tabela wsunięta pod paragraf, nie przepis;
* pokrycie korpusu treścią jednostek poniżej 90 % (rozbiór zgubił kawałek tekstu);
  próg nie jest setką, bo same znaczniki (`§ 1.`, `1)`) do treści jednostki nie wchodzą;
* jednostka bez dzieci i bez treści (znacznik, pod którym nic nie stoi).

Jednostka Z dziećmi wolno, żeby miała pustą treść własną: `§ 1. 1. …` znaczy, że
cały przepis paragrafu stoi w jego ustępach, a sam paragraf własnego zdania nie ma.

Akt odłożony do kolejki nie zostawia w `jednostka_redakcyjna` ani jednego wiersza.

Wiersze niosą oznaczenie biegu; cofnięcie całości to jeden
DELETE FROM prawo_miejscowe_budowa.jednostka_redakcyjna WHERE bieg = '…'.
"""

from __future__ import annotations

import dataclasses
import itertools
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "naprawy"))
from dopasowanie_przyblizone import _bitap, znormalizuj

# ── progi rozstrzygające, wszystkie w jednym miejscu ────────────────────────────

MIN_ZNAKOW_KORPUSU = 200
MAKS_PARAGRAFOW = 300
MAKS_ZNAKOW_JEDNOSTKI = 8_000
MIN_POKRYCIE = 0.90
# Tabela wstawiona pod paragraf bez nagłówka: długa i gęsta od cyfr. Przepis pisany
# zdaniami takiej gęstości nie osiąga nawet w uchwale budżetowej.
DLUGOSC_PODEJRZANA = 2_000
MAKS_UDZIAL_CYFR = 0.15
MAKS_NUMER_JEDNOSTKI = 999  # wyżej zaczyna się klasyfikacja budżetowa
# O ile numerów wolno przeskoczyć w numeracji paragrafów, gdy pominiętego znacznika
# nie ma nigdzie w korpusie. Uchwała potrafi przejść z § 3 na § 5 — numeracja źródła
# bywa dziurawa. Przeskok większy niż ten próg to już nie pomyłka redakcyjna.
MAKS_PRZESKOK_NUMERU = 2
# Blok tabelaryczny wsunięty pod paragraf bez nagłówka załącznika: ciąg wierszy bez
# osobowej formy czasownika, rozstawionych kolumnowo. Krótszy ciąg bywa złamanym
# zdaniem przepisu, dlatego próg nie schodzi poniżej trzech wierszy.
MIN_WIERSZY_BLOKU_TABELI = 3
MIN_ODSTEPOW_KOLUMNOWYCH = 2
MIN_ZNAKOW_WIERSZA_TABELI = 12

# ── wzorce ─────────────────────────────────────────────────────────────────────

# Znacznik paragrafu. Kropka po numerze jest wymagana i to ona odróżnia znacznik
# od powołania: `§ 2. Wykonanie uchwały…` tnie, a `§ 2 ust. 1 otrzymuje brzmienie:`
# to zdanie paragrafu zmieniającego i ciąć nie wolno. Kropki nie ma też w tabeli
# budżetowej (`§ 4210 Zakup materiałów`), więc jeden warunek zamyka oba przypadki.
WZ_PARAGRAF = re.compile(r"^§\s*(\d{1,4})\s*([a-z])?\.(?=\s|$)")
WZ_USTEP = re.compile(r"^(\d{1,4})\s*([a-z])?\.(?=\s|$)")
WZ_PUNKT = re.compile(r"^(\d{1,4})\s*([a-z])?\)(?=\s|$)")
WZ_LITERA = re.compile(r"^([a-ząćęłńóśźż]{1,2})\)(?=\s|$)")

# Znacznik paragrafu gdziekolwiek w korpusie — do sprawdzenia, czy numer pominięty
# przez numerację w ogóle w akcie występuje.
WZ_PARAGRAF_W_KORPUSIE = re.compile(
    r"(?:^|(?<=[.;:!?\)]))\s*§\s*(\d{1,4})\s*[a-z]?\.(?=\s|$)", re.MULTILINE)

# Znacznik paragrafu, któremu skład albo OCR zjadł znak `§`: zostaje goły numer
# z kropką (`30. Dla terenów oznaczonych…`) albo znak podmieniony na cyfrę czy literę.
# Taki wiersz wygląda jak ustęp, więc przeskok numeru mógłby go cicho przykryć.
POWOD_BEZ_ZNAKU = ("pominięty numer stoi w korpusie jako wiersz treści — "
                   "paragraf bez znaku §")
WZ_PARAGRAF_BEZ_ZNAKU = re.compile(
    r"(?m)^[ \t]*(?:[$8S5]\s*)?(\d{1,3})\s*\.\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ])")

# Znacznik paragrafu wpleciony w środek wiersza. Skład PDF-a bywa ciasny i stawia
# `§ 5.` tuż za kropką kończącą poprzedni przepis, bez przejścia do nowego wiersza.
WZ_PARAGRAF_W_WIERSZU = re.compile(r"(?<=[.;:!?\)])\s+§\s*(\d{1,3})\s*([a-z])?\.(?=\s|$)")

# Nagłówek materiału dołączonego. Numer bywa arabski albo rzymski, bywa go brak.
WZ_ZALACZNIK = re.compile(
    r"^Za[łl][aą]cznik(?:\s+(?:nr|Nr|NR)\.?\s*(\d{1,3}[a-zA-Z]?|[IVXLC]{1,6}))?(?=\s|$|\.|,)",
    re.IGNORECASE,
)

# Tabela budżetowa bywa dołączana pod własnym nagłówkiem, nie pod słowem „Załącznik”.
# Wielka litera i „Nr” są wymagane, żeby nie brać za nagłówek zwrotu „zgodnie z tabelą
# Nr 1” stojącego w zdaniu paragrafu.
WZ_TABELA = re.compile(r"^Tabela\s+(?:Nr|NR|nr)\.?\s*(\d{1,3}[a-zA-Z]?)(?=\s|$|\.|,)")

# Nagłówek rozdziału części normatywnej: sam numer rzymski, bez tytułu w wierszu.
# `Rozdział 80153 Zasiłki` to klasyfikacja budżetowa — ten wzorzec jej nie łapie.
WZ_ROZDZIAL = re.compile(r"^(?:Rozdzia[łl]|DZIA[ŁL]|Dzia[łl])\s+([IVXLC]{1,6})\s*\.?$")

# Wiersz podpisu na końcu korpusu.
WZ_PODPIS = re.compile(
    r"^(?:z\s+up\.|Przewodnicz[ąa]c|Wicep|Wójt|Wojt|Burmistrz|Prezydent|Starosta"
    r"|Marsza[łl]ek|Wojewoda|Zast[ęe]pca|Kierownik|Dyrektor|Komendant|Sekretarz"
    r"|Skarbnik|Cz[łl]onek|Radn)",
    re.IGNORECASE,
)

# Znacznik paragrafu, którego skaner nie przyjął, a który został w treści jednostki.
# Bierze się z luki w numeracji źródła (po § 8 idzie § 10) albo z wiersza zlepionego
# przez skład. Cudzysłów przed znakiem wyklucza przytoczenie brzmienia nadawanego
# przepisowi przez uchwałę zmieniającą — tam `„§ 1. Dochody budżetu…` jest cytatem.
WZ_ZNACZNIK_ZOSTAL = re.compile(r"(?:^|(?<=[.;:!?\)]))\s*(?<![„\"])§\s*\d{1,3}\s*[a-z]?\.(?=\s)")

# Uchwała zmieniająca powołuje przepis aktu zmienianego i zaraz przytacza jego nowe
# brzmienie: `1) § 4. otrzymuje brzmienie: „§ 4. 1. Stypendium…”`. Ani powołanie, ani
# przytoczenie nie jest jednostką aktu zmieniającego — oba zostają w treści paragrafu,
# który zmianę wprowadza. Bez tego bramka `WZ_ZNACZNIK_ZOSTAL` widziała tam lukę w
# numeracji i odsyłała cały akt do kolejki.
WZ_ZWROT_ZMIANY = re.compile(
    r"^[^.]{0,160}?(?:otrzymuj[eą]\s+(?:nowe\s+)?brzmienie"
    r"|nadaje\s+si[ęe]\s+(?:nowe\s+)?brzmienie"
    r"|w\s+brzmieniu)",
    re.IGNORECASE,
)
# Zwrot zmieniający stojący PRZED znacznikiem: `…który otrzymuje brzmienie: § 6. Odpłatność…`
# — przytoczenie bywa składane bez cudzysłowu i wtedy tylko ten zwrot je rozpoznaje.
WZ_ZWROT_ZMIANY_PRZED = re.compile(
    r"(?:otrzymuj[eą]\s+(?:nowe\s+)?brzmienie"
    r"|nadaje\s+si[ęe]\s+(?:nowe\s+)?brzmienie"
    r"|w\s+brzmieniu)[^.]{0,40}$",
    re.IGNORECASE,
)
# Cudzysłowy polskie i proste; para otwierająca–zamykająca wyznacza przytoczenie.
PARY_CUDZYSLOWU = (("„", "”"), ("„", '"'), ('"', '"'), ("»", "«"))


def _bez_cytatow(tekst: str) -> str:
    """Zastępuje treść w cudzysłowie spacjami, zachowując długość i pozycje."""
    znaki = list(tekst)
    otwarcia = {p[0] for p in PARY_CUDZYSLOWU}
    zamkniecia = {p[0]: {q[1] for q in PARY_CUDZYSLOWU if q[0] == p[0]} for p in PARY_CUDZYSLOWU}
    i = 0
    while i < len(znaki):
        z = znaki[i]
        if z in otwarcia:
            koniec = None
            for j in range(i + 1, len(znaki)):
                if znaki[j] in zamkniecia[z]:
                    koniec = j
                    break
            if koniec is None:
                koniec = len(znaki) - 1      # cudzysłów niezamknięty — do końca tekstu
            for j in range(i, koniec + 1):
                znaki[j] = " "
            i = koniec + 1
            continue
        i += 1
    return "".join(znaki)


# Jednostka aktu zmieniajacego powoluje przepisy aktu zmienianego wprost, bez cudzyslowu
# i bez zwrotu tuz przy numerze: `W uchwale nr XIII/80/19 (...) wprowadza sie nastepujace
# zmiany: § 11. ust. 2 otrzymuje brzmienie (...)`. Znacznik jest tam cytatem cudzej
# numeracji, wiec luki w numeracji wlasnej aktu nie tworzy.
WZ_JEDNOSTKA_ZMIENIAJACA = re.compile(
    r"(?i)(?:w\s+uchwale\s+nr|w\s+zarz[ąa]dzeniu\s+nr|wprowadza\s+si[ęe]\s+"
    r"nast[ęe]puj[ąa]ce\s+zmiany|wprowadza\s+si[ęe]\s+zmian|zmienia\s+si[ęe]\s+uchwa)")


def _znacznik_zostal(tekst: str) -> bool:
    """Czy w treści jednostki został znacznik paragrafu świadczący o luce w numeracji.

    Znacznik w przytoczeniu i znacznik powołany przed zwrotem zmieniającym
    (`§ 4. otrzymuje brzmienie`) luką nie są — to zdanie paragrafu zmieniającego.
    """
    poza_cytatem = _bez_cytatow(tekst)
    if WZ_JEDNOSTKA_ZMIENIAJACA.search(poza_cytatem):
        return False
    for trafienie in WZ_ZNACZNIK_ZOSTAL.finditer(poza_cytatem):
        if WZ_ZWROT_ZMIANY.match(poza_cytatem[trafienie.end():]):
            continue
        if WZ_ZWROT_ZMIANY_PRZED.search(poza_cytatem[: trafienie.start()]):
            continue
        return True
    return False

POZIOM_SKROT = {"paragraf": "§", "ustep": "ust.", "punkt": "pkt", "litera": "lit."}
KOLEJNOSC_POZIOMOW = ["paragraf", "ustep", "punkt", "litera"]


@dataclasses.dataclass
class Jednostka:
    poziom: str
    oznaczenie: str
    sciezka: str
    tekst: str
    kolejnosc: int
    rodzic: int | None  # indeks w liście, nie identyfikator z bazy


@dataclasses.dataclass
class Wynik:
    jednostki: list[Jednostka]
    powod_odrzucenia: str | None
    miara: dict


# ── przygotowanie tekstu ───────────────────────────────────────────────────────


def _znormalizuj(tekst: str) -> str:
    """Ujednolica spacje nierozdzielające, znaki paragrafu i zakończenia wierszy."""
    tekst = unicodedata.normalize("NFC", tekst)
    tekst = tekst.replace("\r\n", "\n").replace("\r", "\n")
    tekst = tekst.replace(" ", " ").replace(" ", " ").replace(" ", " ")
    tekst = tekst.replace("­", "")  # miękki dywiz z PDF-a
    tekst = tekst.replace("", "§").replace("§", "§")
    return tekst


def _sklej(wiersze: list[str]) -> str:
    """Skleja wiersze złamane przez `pdftotext -layout` w jeden ciąg."""
    czesci = [w.strip() for w in wiersze]
    return re.sub(r"\s+", " ", " ".join(c for c in czesci if c)).strip()


# Skład PDF-a powtarza na każdej stronie żywą paginę dziennika. OCR gubi w niej litery
# (`Dz enn k U zędowy Wo ewódz wa Do noś ąsk ego – 30 – Poz 35`), więc wzorzec dopuszcza
# ubytki. Pagina nigdy nie jest treścią przepisu — wiersz z nią odpada przed rozbiorem.
WZ_ZYWA_PAGINA = re.compile(
    r"(?i)^D\s*z\s*.{0,3}e?\s*n\s*n\s*.{0,2}k\s+U\s*.{0,2}z[eę]?\s*dow[yi]")
# Numer strony i pozycja stojące samotnie pod paginą.
WZ_STOPKA_STRONY = re.compile(r"^[–\-—]\s*\d{1,4}\s*[–\-—]\s*(?:Poz\.?\s*\d+)?$")

# Nagłówek załącznika w postaci nadgryzionej przez OCR: `Za ączn k n 1 do uchwa y`.
# Sam zniekształcony wyraz nie wystarcza — wiersz musi jeszcze powoływać akt albo numer,
# żeby zdanie `Załącznikami do uchwały są:` nie zostało wzięte za granicę materiału.
WZ_ZALACZNIK_OCR = re.compile(
    r"(?i)^Z\s?a\s?[łl ]?\s?[aą ]?\s?c\s?z\s?n\s?[i ]?\s?k\b")
WZ_ZALACZNIK_OCR_POTWIERDZENIE = re.compile(
    r"(?i)(?:^|\s)(?:n\s?[ru]?\s*\d|do\s+uchwa|do\s+za[rz]|NR\s*\d)")


# Odstęp kolumnowy składu `pdftotext -layout`: co najmniej trzy spacje między
# znakami. Wiersz przepisu ma najwyżej jeden taki odstęp (wcięcie), wiersz tabeli
# rozstawia nimi kolumny.
WZ_ODSTEP_KOLUMNOWY = re.compile(r"\S {3,}\S")

# Osobowa forma czasownika, po której poznaje się zdanie przepisu. Lista jest
# zamknięta i celowo wąska: ma odróżnić zdanie od wiersza tabeli, nie opisać
# polszczyzny. `się` stoi na niej, bo zwrot bezosobowy (`ustala się`) jest
# w przepisie równie częsty, co forma osobowa.
WZ_CZASOWNIK_OSOBOWY = re.compile(
    r"(?i)\b(?:si[eę]|ustala|uchwala|okre[śs]la|wprowadza|traci|otrzymuje|powierza"
    r"|wykonanie|wykonuje|wchodzi|obowi[ąa]zuje|przyznaje|zarz[ąa]dza|postanawia"
    r"|zatwierdza|ustanawia|zmienia|dodaje|skre[śs]la|nadaje|udziela|mo[żz]e|nale[żz]y"
    r"|podlega|stanowi|przys[łl]uguje|dokonuje|zobowi[ąa]zuje|upowa[żz]nia)\b")


def _przedmiot_stoi(przedmiot: str, tekst: str) -> bool:
    """Czy przedmiot aktu z metryki wydawcy stoi w podanym tekście.

    Dopasowanie przybliżone, bo skan gubi litery. Przedmiot krótszy niż dwanaście
    znaków nie rozstrzyga niczego — taki traktujemy jak brak metryki i bramy
    nie stawiamy.
    """
    klucz, _ = znormalizuj(przedmiot or "")
    klucz = klucz[:60]
    if len(klucz) < 12:
        return True
    return bool(_bitap(znormalizuj(tekst)[0], klucz, max(1, len(klucz) // 8)))


def _wiersz_tabelaryczny(wiersz: str) -> bool:
    """Czy wiersz wygląda na wiersz tabeli, nie na zdanie przepisu."""
    goly = wiersz.strip()
    if len(goly) < MIN_ZNAKOW_WIERSZA_TABELI:
        return False
    if WZ_CZASOWNIK_OSOBOWY.search(goly):
        return False
    return len(WZ_ODSTEP_KOLUMNOWY.findall(wiersz)) >= MIN_ODSTEPOW_KOLUMNOWYCH


def _bloki_tabelaryczne(wiersze: list[str]) -> list[tuple[int, int]]:
    """Maksymalne ciągi wierszy tabelarycznych długości co najmniej progu."""
    bloki: list[tuple[int, int]] = []
    start: int | None = None
    for i, w in enumerate(wiersze):
        if w.strip() and _wiersz_tabelaryczny(w):
            if start is None:
                start = i
        else:
            if start is not None and i - start >= MIN_WIERSZY_BLOKU_TABELI:
                bloki.append((start, i))
            start = None
    if start is not None and len(wiersze) - start >= MIN_WIERSZY_BLOKU_TABELI:
        bloki.append((start, len(wiersze)))
    return bloki


def _wytnij_bloki_tabelaryczne(
    wiersze: list[str], przedmiot: str | None
) -> tuple[list[str], list[list[str]]]:
    """Wyjmuje z korpusu bloki tabelaryczne i oddaje je osobno.

    Blok wolno wyjąć tylko wtedy, gdy nie niesie ani jednego znacznika paragrafu —
    inaczej wycięcie zabrałoby przepis, a nie tabelę. Gdy w metryce wydawcy stoi
    przedmiot aktu, musi on zostać w części zachowanej: blok, w którym przedmiot
    stoi, a poza nim go nie ma, jest początkiem aktu, nie tabelą.
    """
    kandydaci = _bloki_tabelaryczne(wiersze)
    wyjete: list[tuple[int, int]] = []
    for a, b in kandydaci:
        blok = "\n".join(wiersze[a:b])
        if WZ_PARAGRAF_W_KORPUSIE.search(blok):
            continue
        if any(WZ_PARAGRAF.match(w.strip()) for w in wiersze[a:b]):
            continue
        wyjete.append((a, b))
    if not wyjete:
        return wiersze, []
    zostaje = [w for i, w in enumerate(wiersze) if not any(a <= i < b for a, b in wyjete)]
    if przedmiot and not _przedmiot_stoi(przedmiot, "\n".join(zostaje)):
        return wiersze, []
    return zostaje, [wiersze[a:b] for a, b in wyjete]


def _pagina(wiersz: str) -> bool:
    """Czy wiersz jest żywą paginą dziennika albo stopką ze stroną i pozycją."""
    goly = wiersz.strip()
    return bool(WZ_ZYWA_PAGINA.match(goly) or WZ_STOPKA_STRONY.match(goly))


def _naglowek_zalacznika(wiersz: str) -> tuple[bool, str | None]:
    """Czy wiersz jest nagłówkiem materiału dołączonego i jaki numer niesie."""
    goly = wiersz.strip()
    if len(goly) > 140:
        return False, None
    dop = WZ_ZALACZNIK.match(goly)
    if dop:
        return True, dop.group(1)
    if (WZ_ZALACZNIK_OCR.match(goly)
            and WZ_ZALACZNIK_OCR_POTWIERDZENIE.search(goly)
            and not goly.lower().startswith(("załącznikami", "zalacznikami"))):
        numer = re.search(r"(?i)\b(?:nr|n|numer)\.?\s*(\d{1,3})", goly)
        return True, numer.group(1) if numer else None
    dop = WZ_TABELA.match(goly)
    if dop:
        wciecie = len(wiersz) - len(wiersz.lstrip())
        # nagłówek tabeli jest wyrównany do prawej albo powołuje akt, którego dotyczy
        if wciecie >= 20 or re.search(r"do\s+(?:uchwa|zarz\u0105dzenia|rozporz)", goly, re.IGNORECASE):
            return True, f"tabela {dop.group(1)}"
    return False, None


def podziel_na_korpus_i_zalaczniki(tekst: str) -> tuple[list[str], list[tuple[str | None, list[str]]]]:
    """Odcina część normatywną od załączników i rozdziela same załączniki.

    Nagłówek załącznika powtarza się na każdej stronie (`Załącznik nr 4`,
    `Załącznik nr 4 Strona 2 / 2`). Powtórzenie tego samego numeru nie zaczyna
    nowego załącznika, a nagłówek bez numeru po nagłówku numerowanym uznajemy
    za dalszy ciąg poprzedniego.
    """
    wiersze = [w for w in tekst.split("\n") if not _pagina(w)]
    granice: list[tuple[int, str | None]] = []
    for i, w in enumerate(wiersze):
        jest, numer = _naglowek_zalacznika(w)
        if jest:
            granice.append((i, numer))
    if not granice:
        return wiersze, []

    pierwszy = granice[0][0]
    korpus = wiersze[:pierwszy]

    zalaczniki: list[tuple[str | None, list[str]]] = []
    biezacy_numer: str | None = None
    biezace_od: int | None = None
    for i, numer in granice:
        if biezace_od is None:
            biezacy_numer, biezace_od = numer, i
            continue
        ten_sam = numer is None or numer == biezacy_numer
        if ten_sam:
            continue
        zalaczniki.append((biezacy_numer, wiersze[biezace_od:i]))
        biezacy_numer, biezace_od = numer, i
    if biezace_od is not None:
        zalaczniki.append((biezacy_numer, wiersze[biezace_od:]))
    return korpus, zalaczniki


def _obetnij_podpis(wiersze: list[str]) -> list[str]:
    """Zdejmuje z końca korpusu blok podpisu organu."""
    koniec = len(wiersze)
    while koniec > 0:
        w = wiersze[koniec - 1]
        goly = w.strip()
        if not goly:
            koniec -= 1
            continue
        wciecie = len(w) - len(w.lstrip())
        podpis = WZ_PODPIS.match(goly) and len(goly) <= 90
        # Samo imię i nazwisko: krótki, mocno wcięty wiersz bez kropki na końcu.
        imie = wciecie >= 15 and len(goly) <= 70 and not goly.endswith((".", ":", ";", ","))
        if podpis or imie:
            koniec -= 1
            continue
        break
    return wiersze[:koniec]


# ── skaner treści ──────────────────────────────────────────────────────────────


def _nastepne_oznaczenie(biezace: str | None, poziom: str) -> set[str]:
    """Jakie oznaczenie wolno przyjąć w tym miejscu ciągu."""
    if poziom == "litera":
        if biezace is None:
            return {"a"}
        return {chr(ord(biezace[0]) + 1)}
    if biezace is None:
        return {"1"}
    liczba = int(re.match(r"\d+", biezace).group(0))
    litera = biezace[len(str(liczba)):]
    dozwolone = {str(liczba + 1)}
    # jednostka wtrącona nowelizacją: po 1 wolno 1a, po 1a wolno 1b
    dozwolone.add(f"{liczba}{chr(ord(litera) + 1) if litera else 'a'}")
    return dozwolone


def _wolno_przeskoczyc(biezace: str | None, oznaczenie: str, w_korpusie: frozenset[int]) -> bool:
    """Czy wolno przyjąć numer paragrafu wyższy niż następny w ciągu.

    Wolno tylko wtedy, gdy ŻADNEGO z pominiętych numerów nie ma w korpusie w postaci
    znacznika. Numeracja źródła bywa dziurawa: uchwała przechodzi z § 3 na § 5, bo
    redakcja pomyliła się przy składzie. Skoro pominiętego znacznika nigdzie nie ma,
    nie ma też przepisu, który by przepadł — luka jest w numerach, nie w treści.

    Gdy pominięty numer W KORPUSIE JEST, przeskok jest zabroniony: znacznik stoi gdzie
    indziej i to kolejność czytania jest zepsuta, a tego zgadywać nie wolno.
    """
    if biezace is None or not oznaczenie.isdigit():
        return False
    liczba = int(re.match(r"\d+", biezace).group(0))
    nowy = int(oznaczenie)
    if not 1 < nowy - liczba <= MAKS_PRZESKOK_NUMERU + 1:
        return False
    return all(n not in w_korpusie for n in range(liczba + 1, nowy))


def _rozpoznaj(
    goly: str,
    oczekiwane: dict[str, str | None],
    w_korpusie: frozenset[int] = frozenset(),
) -> tuple[str, str, str] | None:
    """Zwraca (poziom, oznaczenie, reszta wiersza) albo nic, gdy to zwykły tekst."""
    proby = (
        ("paragraf", WZ_PARAGRAF),
        ("punkt", WZ_PUNKT),
        ("ustep", WZ_USTEP),
        ("litera", WZ_LITERA),
    )
    for poziom, wzorzec in proby:
        dop = wzorzec.match(goly)
        if not dop:
            continue
        if poziom == "litera":
            oznaczenie = dop.group(1)
        else:
            liczba, litera = dop.group(1), dop.group(2) or ""
            if int(liczba) > MAKS_NUMER_JEDNOSTKI:
                continue
            oznaczenie = f"{int(liczba)}{litera}"
        if oznaczenie not in _nastepne_oznaczenie(oczekiwane.get(poziom), poziom) and not (
                poziom == "paragraf"
                and _wolno_przeskoczyc(oczekiwane.get(poziom), oznaczenie, w_korpusie)):
            continue
        return poziom, oznaczenie, goly[dop.end():].lstrip()
    return None


def _sciezka(stos: list[Jednostka], poziom: str, oznaczenie: str) -> str:
    czesci = []
    for j in stos:
        czesci.append(f"{POZIOM_SKROT[j.poziom]} {j.oznaczenie}")
    czesci.append(f"{POZIOM_SKROT[poziom]} {oznaczenie}")
    return " ".join(czesci)


POWODY_TABELI = (
    "jednostka dłuższa niż próg — tabela wzięta za treść przepisu",
    "jednostka gęsta od cyfr — tabela bez nagłówka w treści przepisu",
)


def segmentuj(tekst: str, przedmiot: str | None = None) -> Wynik:
    """Dzieli tekst aktu na jednostki redakcyjne albo odmawia z podaniem powodu.

    Rozbiór idzie dwa razy tylko wtedy, gdy za pierwszym razem odrzuciła go bramka
    długości albo gęstości cyfr: wtedy z korpusu wyjmuje się bloki tabelaryczne
    i próbuje ponownie. Akt, który przechodzi za pierwszym razem, drugiego przebiegu
    nie widzi — zmiana jest wyłącznie addytywna.
    """
    wynik = _rozbierz(tekst, przedmiot, wytnij_tabele=False)
    if wynik.powod_odrzucenia in POWODY_TABELI:
        drugi = _rozbierz(tekst, przedmiot, wytnij_tabele=True)
        if drugi.powod_odrzucenia is None:
            return drugi
    # Trzeci przebieg: paragraf, ktoremu sklad albo OCR zjadl znak `§`. Wchodzi
    # wylacznie po odrzuceniu wlasnie z tego powodu i wylacznie wtedy, gdy goly
    # numer stoi dokladnie tam, gdzie numeracja go oczekuje — patrz `_dopisz_znak`.
    if wynik.powod_odrzucenia == POWOD_BEZ_ZNAKU:
        trzeci = _rozbierz(tekst, przedmiot, wytnij_tabele=False, dopisz_znak=True)
        if trzeci.powod_odrzucenia is None:
            return trzeci
    return wynik


def _dopisz_znak(korpus_w: list[str]) -> list[str]:
    """Dopisz `§` przed golym numerem, ktory stoi dokladnie na swoim miejscu.

    Skladowi i OCR-owi zdarza sie zgubic sam znak paragrafu; zostaje wiersz
    `30. Dla terenow oznaczonych...`, nieodrozninalny od ustepu. Rozstrzyga
    numeracja, nie ksztalt wiersza: znak dopisujemy tylko wtedy, gdy numer golego
    wiersza jest **nastepnym oczekiwanym numerem paragrafu**, a tego numeru nie ma
    nigdzie w korpusie ze znakiem `§`. Wiersz o numerze innym niz oczekiwany
    zostaje nietkniety — to wyliczenie w tresci, nie paragraf.
    """
    korpus = "\n".join(korpus_w)
    ze_znakiem = {int(n) for n in WZ_PARAGRAF_W_KORPUSIE.findall(korpus)}
    if not ze_znakiem:
        return korpus_w
    nastepny = min(ze_znakiem)
    wyn = []
    for wiersz in korpus_w:
        t = WZ_PARAGRAF_W_KORPUSIE.match(wiersz.lstrip())
        if t:
            numer = int(t.group(1))
            nastepny = max(nastepny, numer) + 1
            wyn.append(wiersz)
            continue
        goly = WZ_PARAGRAF_BEZ_ZNAKU.match(wiersz)
        if goly and int(goly.group(1)) == nastepny and nastepny not in ze_znakiem:
            wyn.append(re.sub(r"^([ \t]*)(?:[$8S5]\s*)?(\d{1,3})", r"\1§ \2", wiersz, count=1))
            nastepny += 1
            continue
        wyn.append(wiersz)
    return wyn


def _rozbierz(tekst: str, przedmiot: str | None, wytnij_tabele: bool,
              dopisz_znak: bool = False) -> Wynik:
    """Jeden przebieg rozbioru."""
    tekst = _znormalizuj(tekst)
    korpus_w, zalaczniki = podziel_na_korpus_i_zalaczniki(tekst)
    korpus_w = _obetnij_podpis(korpus_w)
    if dopisz_znak:
        korpus_w = _dopisz_znak(korpus_w)
    if wytnij_tabele:
        korpus_w, bloki = _wytnij_bloki_tabelaryczne(korpus_w, przedmiot)
        for numer, blok in enumerate(bloki, start=1):
            zalaczniki.append((f"tabela bez nagłówka {numer}", blok))
    korpus = "\n".join(korpus_w)
    w_korpusie = frozenset(int(n) for n in WZ_PARAGRAF_W_KORPUSIE.findall(korpus))

    jednostki: list[Jednostka] = []
    stos: list[Jednostka] = []          # otwarte jednostki, od paragrafu w dół
    indeks_stosu: list[int] = []        # ich pozycje w `jednostki`
    bufor: list[str] = []               # wiersze zbierane do jednostki na szczycie
    oczekiwane: dict[str, str | None] = {p: None for p in KOLEJNOSC_POZIOMOW}
    kolejnosc = 0
    liczba_paragrafow = 0
    pierwszy_paragraf_w = None

    def domknij_do(poziom: str) -> None:
        """Zamyka jednostki od najgłębszej aż po podany poziom włącznie."""
        nonlocal bufor
        glebokosc = KOLEJNOSC_POZIOMOW.index(poziom)
        if stos:
            jednostki[indeks_stosu[-1]].tekst += (" " if jednostki[indeks_stosu[-1]].tekst else "") + _sklej(bufor)
            bufor = []
        while stos and KOLEJNOSC_POZIOMOW.index(stos[-1].poziom) >= glebokosc:
            stos.pop()
            indeks_stosu.pop()

    def otworz(poziom: str, oznaczenie: str, reszta: str) -> None:
        nonlocal kolejnosc
        domknij_do(poziom)
        sciezka = _sciezka(stos, poziom, oznaczenie)
        kolejnosc += 1
        j = Jednostka(
            poziom=poziom,
            oznaczenie=oznaczenie,
            sciezka=sciezka,
            tekst="",
            kolejnosc=kolejnosc,
            rodzic=indeks_stosu[-1] if indeks_stosu else None,
        )
        jednostki.append(j)
        indeks_stosu.append(len(jednostki) - 1)
        stos.append(j)
        oczekiwane[poziom] = oznaczenie
        for glebiej in KOLEJNOSC_POZIOMOW[KOLEJNOSC_POZIOMOW.index(poziom) + 1:]:
            oczekiwane[glebiej] = None
        if reszta:
            dalej = _rozpoznaj(reszta, oczekiwane, w_korpusie)
            # `§ 1. 1. Gmina…` — ustęp pierwszy stoi w tym samym wierszu
            if dalej and KOLEJNOSC_POZIOMOW.index(dalej[0]) > KOLEJNOSC_POZIOMOW.index(poziom):
                otworz(*dalej)
            else:
                do_bufora(reszta)

    def do_bufora(tekst_wiersza: str) -> None:
        """Dokłada wiersz do bieżącej jednostki, pilnując znacznika w środku wiersza.

        `… jak w załączniku nr 3 . § 5.1. Tworzy się rezerwę ogólną …` — paragraf 5
        stoi tu w jednym wierszu z końcem paragrafu 4. Znacznik uznajemy tylko wtedy,
        gdy jego numer jest następnym w ciągu; odwołanie `o którym mowa w § 1` tego
        sprawdzianu nie przejdzie i zostaje częścią zdania.
        """
        oczekiwany = _nastepne_oznaczenie(oczekiwane["paragraf"], "paragraf")
        for dop in WZ_PARAGRAF_W_WIERSZU.finditer(tekst_wiersza):
            znaleziony = f"{int(dop.group(1))}{dop.group(2) or ''}"
            if znaleziony not in oczekiwany and not _wolno_przeskoczyc(
                    oczekiwane["paragraf"], znaleziony, w_korpusie):
                continue
            przed = tekst_wiersza[: dop.start()].strip()
            if przed:
                bufor.append(przed)
            przetworz_wiersz(tekst_wiersza[dop.start():].strip())
            return
        bufor.append(tekst_wiersza)

    def przetworz_wiersz(goly: str) -> None:
        nonlocal liczba_paragrafow, pierwszy_paragraf_w
        rozpoznane = _rozpoznaj(goly, oczekiwane, w_korpusie)
        if rozpoznane and (rozpoznane[0] == "paragraf" or stos):
            if rozpoznane[0] == "paragraf":
                liczba_paragrafow += 1
                if pierwszy_paragraf_w is None:
                    pierwszy_paragraf_w = nr_biezacy
            otworz(*rozpoznane)
        elif stos:
            do_bufora(goly)

    nr_biezacy = 0
    for nr_w, wiersz in enumerate(korpus_w):
        nr_biezacy = nr_w
        goly = wiersz.strip()
        if not goly:
            continue
        if WZ_ROZDZIAL.match(goly):
            # nagłówek rozdziału części normatywnej: domyka paragraf, sam nie jest treścią
            if stos:
                domknij_do("paragraf")
            continue
        przetworz_wiersz(goly)
    if stos:
        jednostki[indeks_stosu[-1]].tekst += (" " if jednostki[indeks_stosu[-1]].tekst else "") + _sklej(bufor)

    for j in jednostki:
        j.tekst = j.tekst.strip()

    miara = {
        "znakow_korpusu": len(korpus),
        "paragrafow": liczba_paragrafow,
        "zalacznikow": len(zalaczniki),
    }

    # ── bramki: kiedy akt idzie do kolejki zamiast do bazy ──────────────────────
    if len(korpus.strip()) < MIN_ZNAKOW_KORPUSU:
        return Wynik([], "korpus krótszy niż próg — tekst pusty albo sam nagłówek", miara)
    if liczba_paragrafow == 0:
        return Wynik([], "brak znacznika paragrafu w korpusie", miara)
    if liczba_paragrafow > MAKS_PARAGRAFOW:
        return Wynik([], "paragrafów ponad próg — podejrzenie tabeli wziętej za treść", miara)
    for j in jednostki:
        if len(j.tekst) > MAKS_ZNAKOW_JEDNOSTKI:
            return Wynik([], "jednostka dłuższa niż próg — tabela wzięta za treść przepisu", miara)
        if len(j.tekst) > DLUGOSC_PODEJRZANA:
            udzial = sum(z.isdigit() for z in j.tekst) / len(j.tekst)
            if udzial > MAKS_UDZIAL_CYFR:
                return Wynik([], "jednostka gęsta od cyfr — tabela bez nagłówka w treści przepisu", miara)

    # Przeskok numeru wolno przyjąć tylko wtedy, gdy pominięty numer nie stoi w korpusie
    # jako wiersz otwierający treść. Gdyby stał, byłby to paragraf, któremu zginął znak
    # `§` — przeskok przykryłby go w treści paragrafu poprzedniego, czyli cicho zgubił
    # przepis. Wiersz wzięty przez rozbiór za ustęp albo punkt jest w porządku: jego
    # treść zaczyna wtedy którąś z jednostek.
    numery_paragrafow = [
        int(re.match(r"\d+", j.oznaczenie).group(0))
        for j in jednostki
        if j.poziom == "paragraf" and j.oznaczenie[0].isdigit()
    ]
    pominiete = {
        n
        for a, b in itertools.pairwise(numery_paragrafow)
        for n in range(a + 1, b)
    }
    if pominiete:
        for dopasowanie in WZ_PARAGRAF_BEZ_ZNAKU.finditer(korpus):
            numer = dopasowanie.group(1)
            if int(numer) not in pominiete:
                continue
            otwiera = _sklej([korpus[dopasowanie.end():].split("\n")[0]])[:60]
            # Wiersz jest w porządku tylko wtedy, gdy rozbiór wziął go za jednostkę
            # o TYM numerze. Sam zbieżny początek treści nie wystarcza: w planie
            # zagospodarowania kilkanaście paragrafów zaczyna się tym samym zdaniem.
            wzieta = any(
                j.oznaczenie == numer and j.tekst.startswith(otwiera) for j in jednostki
            )
            if otwiera and not wzieta:
                return Wynik([], POWOD_BEZ_ZNAKU, miara)

    czesc_normatywna = _sklej(korpus_w[pierwszy_paragraf_w:])
    # Zwrot zmieniajacy stoi w paragrafie, ktory zmiane wprowadza, a cudza numeracja
    # wylewa sie do jego punktow (`2) §2 otrzymuje brzmienie: "§ 2. ..."`), gdzie zadne
    # z czterech zabezpieczen jej juz nie tlumaczy. Sygnal nalezy wiec do calej galezi:
    # dziecko dziedziczy go po rodzicu. Warunek dodatkowy jest sprawdzianem, nie miara:
    # wlasna numeracja paragrafow musi byc ciagla 1..k — wtedy luki nie ma z definicji.
    # Zmierzone na 2 000 aktach z kolejki: przepuszczonych 237 -> 358, wszystkie dolozone
    # z numeracja ciagla, zero nowych aktow z dziura. LUKA-NUMERACJI-UCHWALY-BUDZETOWE.md.
    wlasne = [j.oznaczenie for j in jednostki if j.poziom == "paragraf"]
    ciagla = [x for x in wlasne if x.isdigit()] == [str(n) for n in range(1, len(wlasne) + 1)]
    zmieniajaca = [False] * len(jednostki)
    if ciagla:
        for i, j in enumerate(jednostki):
            wlasny = bool(WZ_JEDNOSTKA_ZMIENIAJACA.search(_bez_cytatow(j.tekst)))
            rodzic = j.rodzic
            zmieniajaca[i] = wlasny or (rodzic is not None and zmieniajaca[rodzic])
    for i, j in enumerate(jednostki):
        if zmieniajaca[i]:
            continue
        if _znacznik_zostal(j.tekst):
            return Wynik([], "znacznik paragrafu został w treści jednostki — luka w numeracji", miara)

    pokrycie = sum(len(j.tekst) for j in jednostki) / max(len(czesc_normatywna), 1)
    miara["pokrycie"] = round(pokrycie, 3)
    if pokrycie < MIN_POKRYCIE:
        return Wynik([], "pokrycie korpusu treścią jednostek poniżej progu", miara)

    # ── załączniki: jedna jednostka na załącznik, bez dzieci ────────────────────
    for i, (numer, wiersze) in enumerate(zalaczniki, start=1):
        oznaczenie = numer if numer else str(i)
        kolejnosc += 1
        tresc = _sklej(wiersze)
        if not tresc:
            continue
        jednostki.append(
            Jednostka(
                poziom="zalacznik",
                oznaczenie=oznaczenie,
                sciezka=f"zał. {oznaczenie}",
                tekst=tresc,
                kolejnosc=kolejnosc,
                rodzic=None,
            )
        )

    # Pusta treść własna jest w porządku tylko wtedy, gdy przepis stoi w dzieciach.
    ma_dzieci = {j.rodzic for j in jednostki if j.rodzic is not None}
    for i, j in enumerate(jednostki):
        if not j.tekst and i not in ma_dzieci:
            return Wynik([], "znacznik bez treści i bez jednostek podrzędnych", miara)

    miara["jednostek"] = len(jednostki)
    return Wynik(jednostki, None, miara)
