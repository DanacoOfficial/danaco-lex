"""Wspólne reguły oceny treści aktów prawnych.

Reguły stoją w jednym module, bo krok skanujący pliki źródłowe i krok oceniający
tekst z naszego wyciągu muszą mierzyć to samo tak samo. Gdyby każdy krok liczył
udział złej diakrytyki po swojemu, porównanie „wyciąg gorszy niż źródło" mierzyłoby
różnicę reguł, a nie różnicę tekstów.

Katalog projektu i ścieżki korpusów są tu stałymi, żeby żaden krok nie zgadywał,
gdzie leży materiał.
"""

import os
import re
import unicodedata

KATALOG_PROJEKTU = "/danaco/projekty/danaco-lex"
KATALOG_ZRODEL = os.path.join(KATALOG_PROJEKTU, "zrodla", "akty-prawne")
KATALOG_WYCIAGU = os.path.join(KATALOG_PROJEKTU, "zrodla", "wyciag")
KATALOG_WYNIKU = os.path.join(KATALOG_PROJEKTU, "weryfikacja", "akty-tresc", "wynik")
KATALOG_PRODUKTU = os.path.join(KATALOG_WYCIAGU, "naprawa")

PLIK_REJESTRU = os.path.join(
    KATALOG_ZRODEL, "eli-rejestr-2026", "rejestr-164434-aktow.json"
)
KATALOG_NALEGALU = os.path.join(KATALOG_ZRODEL, "nalegalu-cc0", "rozpakowane")

# Korpusy plików treści: nazwa -> (katalog, postać). Kolejność bez znaczenia,
# pierwszeństwo rozstrzyga dopiero krok 02.
KORPUSY = {
    "eli-U": os.path.join(KATALOG_ZRODEL, "eli-U"),
    "eli-T": os.path.join(KATALOG_ZRODEL, "eli-T"),
    "eli-W": os.path.join(KATALOG_ZRODEL, "eli-W"),
    "eli-sejm-html": os.path.join(KATALOG_ZRODEL, "eli-sejm-html"),
    "eli-sejm-pdf": os.path.join(KATALOG_ZRODEL, "eli-sejm-pdf"),
    "nalegalu": KATALOG_NALEGALU,
    "przepisane": os.path.join(KATALOG_ZRODEL, "przepisane"),
    "wersje-tekstow": os.path.join(KATALOG_ZRODEL, "wersje-tekstow"),
}

# Progi. Zaślepka HTML ma poniżej 3 000 bajtów albo po odarciu ze znaczników
# zostawia mniej niż 400 znaków — sam rozmiar nie wystarcza, bo część zaślepek
# niesie rozbudowane skrypty nawigacyjne i przekracza 3 000 bajtów.
PROG_ZASLEPKI_BAJTY = 3000
PROG_ZASLEPKI_ZNAKI = 400
# Poniżej 200 znaków na stronę PDF nie ma warstwy tekstowej, jest obraz.
# Strona ogłoszenia urzędowego z tekstem ma od 1 500 do 4 000 znaków, więc próg
# 200 nie pomyli strony tytułowej z brakiem warstwy.
PROG_ZNAKOW_NA_STRONE = 200
PROG_TRESCI_NIEPUSTEJ = 200

# Znaki, które powstają, gdy tekst złożony czcionką Univers-PL albo zapisany
# w CP1250 zostanie odczytany jako Latin-1 lub MacRoman. Litera „ł" wychodzi jako
# „³" albo „∏", „ą" jako „¹" albo „à", „ę" jako „ê" albo „´". Zestaw obejmuje obie
# rodziny przekłamań, bo w jednym pliku potrafią wystąpić naraz.
ZNAKI_ZLEJ_DIAKRYTYKI = set("³¹êœñ¿¯£æÆŒÑ∏à´ÊƒÂ˝¸˚¢ç")
# Poprawne polskie znaki diakrytyczne — mianownik udziału przekłamań.
ZNAKI_POLSKIE = set("ąćęłńóśżźĄĆĘŁŃÓŚŻŹ")
PROG_ZLEJ_DIAKRYTYKI = 0.30  # udział znaków przekłamanych wśród diakrytycznych
PROG_ZLEJ_DIAKRYTYKI_MIN = 15  # ...przy co najmniej tylu znakach przekłamanych

# Bełkot OCR: wyraz jest „obcy", gdy zawiera literę spoza alfabetu polskiego
# albo miesza litery ze znakami interpunkcyjnymi w środku wyrazu.
PROG_BELKOTU = 0.25
PROG_BELKOTU_MIN_WYRAZOW = 80

ALFABET_POLSKI = set("aąbcćdeęfghijklłmnńoóprsśtuwyzźżAĄBCĆDEĘFGHIJKLŁMNŃOÓPRSŚTUWYZŹŻ")
# Litery obce, które legalnie stoją w polskim tekście prawnym (nazwy własne,
# jednostki, cytaty obcojęzyczne) — nie liczymy ich jako bełkotu.
LITERY_DOPUSZCZALNE = set("qvxQVX")

# Ślady strony zapory zamiast treści. Serwer ISAP przy blokadzie odsyła stronę
# z identyfikatorem zgłoszenia zamiast aktu, o rozmiarze zbliżonym do krótkiego aktu.
SLADY_ZAPORY = ("support ID", "Please enable JavaScript", "Reference&#32;&#35;")

_RE_ZNACZNIK = re.compile(r"<[^>]+>")
_RE_SKRYPT = re.compile(r"<(script|style)\b.*?</\1>", re.IGNORECASE | re.DOTALL)
_RE_BIALE = re.compile(r"[ \t\r\f\v ]+")
_RE_WIELE_PUSTYCH = re.compile(r"\n{3,}")
_RE_WYRAZ = re.compile(r"[^\s]+")


def tekst_z_html(surowy):
    """Tekst widoczny z HTML bez biblioteki zewnętrznej. Skrypty i style lecą
    w całości, bo drzewo nawigacyjne aktu z api.sejm.gov.pl siedzi w <script> i
    liczone razem z treścią zawyżyłoby długość zaślepki dziesięciokrotnie."""
    bez = _RE_SKRYPT.sub(" ", surowy)
    bez = _RE_ZNACZNIK.sub(" ", bez)
    bez = (
        bez.replace("&nbsp;", " ")
        .replace("&amp;", "&")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&quot;", '"')
        .replace("&#8211;", "-")
    )
    bez = _RE_BIALE.sub(" ", bez)
    return _RE_WIELE_PUSTYCH.sub("\n\n", bez).strip()


def tekst_z_markdown(surowy):
    """Treść z pliku nalegalu: odcina nagłówek YAML i tabelę metryki, zostawia korpus.
    Nagłówek i tabela to metadane — wliczone do długości udawałyby treść w aktach,
    których korpus jest pusty."""
    tresc = surowy
    if tresc.startswith("---"):
        koniec = tresc.find("\n---", 3)
        if koniec != -1:
            tresc = tresc[koniec + 4 :]
    wiersze = [w for w in tresc.split("\n") if not w.startswith("|")]
    return "\n".join(wiersze).strip()


def naglowek_markdown(surowy):
    """Pola nagłówka YAML pliku nalegalu jako słownik. Parser własny, bo nagłówek
    ma płaską postać klucz: wartość i nie warto wciągać zależności dla trzech pól."""
    if not surowy.startswith("---"):
        return {}
    koniec = surowy.find("\n---", 3)
    if koniec == -1:
        return {}
    pola = {}
    for wiersz in surowy[3:koniec].split("\n"):
        if ":" not in wiersz:
            continue
        klucz, _, wartosc = wiersz.partition(":")
        pola[klucz.strip()] = wartosc.strip().strip('"')
    return pola


def czy_zapora(surowy):
    """Czy w miejscu treści stoi strona zapory. Sprawdzamy początek pliku, bo
    strona zapory jest krótka, a szukanie po całym akcie trafiałoby w cytaty."""
    poczatek = surowy[:20000]
    return any(slad in poczatek for slad in SLADY_ZAPORY)


def udzial_zlej_diakrytyki(tekst):
    """Udział znaków przekłamanej diakrytyki wśród wszystkich znaków diakrytycznych.
    Mianownikiem są znaki diakrytyczne, a nie długość tekstu, bo akt złożony
    poprawnie i akt przekłamany mają tę samą długość i różnią się tylko tym,
    po której stronie leżą ogonki."""
    zle = sum(1 for ch in tekst if ch in ZNAKI_ZLEJ_DIAKRYTYKI)
    dobre = sum(1 for ch in tekst if ch in ZNAKI_POLSKIE)
    if zle + dobre == 0:
        return 0.0, 0
    return zle / (zle + dobre), zle


def udzial_belkotu(tekst, limit=200000):
    """Udział wyrazów zawierających litery spoza alfabetu polskiego. Miara łapie
    tekst po złym OCR („1\\U NOM DE L1\\"), bo tam litery mieszają się z cyframi
    i znakami graficznymi wewnątrz wyrazu. Liczymy na próbce, bo miara jest
    stabilna po kilkudziesięciu tysiącach znaków, a pełny przebieg po tekście
    jednolitym na 700 stron kosztowałby sekundy bez zysku dokładności."""
    probka = tekst[:limit]
    wyrazy = _RE_WYRAZ.findall(probka)
    liczone = 0
    obce = 0
    for wyraz in wyrazy:
        litery = [ch for ch in wyraz if ch.isalpha()]
        if len(litery) < 2:
            continue
        liczone += 1
        if any(
            ch not in ALFABET_POLSKI and ch not in LITERY_DOPUSZCZALNE for ch in litery
        ):
            obce += 1
    if liczone < PROG_BELKOTU_MIN_WYRAZOW:
        return 0.0, liczone
    return obce / liczone, liczone


def ocen_tekst(tekst):
    """Miary jakości jednego tekstu plus lista wad. Wada jest oznaczeniem, nie
    wyrokiem — plik z przekłamaną diakrytyką nadal niesie pełną treść i nadaje się
    do naprawy mapą znaków, więc nie dyskwalifikuje go tak jak pustka."""
    wady = []
    znakow = len(tekst)
    udzial_zlej, ile_zlych = udzial_zlej_diakrytyki(tekst)
    udzial_obcych, wyrazow = udzial_belkotu(tekst)

    if znakow == 0:
        wady.append("pusta-tresc")
    elif znakow < PROG_TRESCI_NIEPUSTEJ:
        wady.append("tresc-szczatkowa")
    if ile_zlych >= PROG_ZLEJ_DIAKRYTYKI_MIN and udzial_zlej >= PROG_ZLEJ_DIAKRYTYKI:
        wady.append("zla-diakrytyka")
    if wyrazow >= PROG_BELKOTU_MIN_WYRAZOW and udzial_obcych >= PROG_BELKOTU:
        wady.append("belkot-ocr")

    return {
        "znakow": znakow,
        "wyrazow": wyrazow,
        "udzial_zlej_diakrytyki": round(udzial_zlej, 4),
        "znakow_zlej_diakrytyki": ile_zlych,
        "udzial_wyrazow_obcych": round(udzial_obcych, 4),
        "wady": wady,
    }


_RE_ELI = re.compile(r"^(DU|MP)/(\d{4})/(\d+)$")
_RE_ADRES = re.compile(r"^W(DU|MP)(\d{4})(\d{3})(\d{4})$")


def eli_z_adresu(adres):
    """Adres ISAP (WDU19971581042) na identyfikator ELI (DU/1997/1042). Numer
    pozycji siedzi w czterech ostatnich cyfrach, rocznik w czterech pierwszych po
    literach publikatora; środkowe trzy cyfry to numer zeszytu i nie wchodzą do ELI."""
    if not adres:
        return None
    m = _RE_ADRES.match(adres.strip())
    if not m:
        return None
    return f"{m.group(1)}/{int(m.group(2))}/{int(m.group(4))}"


def normalizuj_eli(wartosc):
    """Identyfikator ELI sprowadzony do postaci DU/RRRR/NNN, bez zer wiodących."""
    if not wartosc:
        return None
    s = str(wartosc).strip()
    m = _RE_ELI.match(s)
    if m:
        return f"{m.group(1)}/{int(m.group(2))}/{int(m.group(3))}"
    # Postacie zastępcze identyfikatora spotykane w nazwach plików wyciągu:
    # „DU2026.100" w segregacji po roczniku i „DU_1918_17" w plikach jednostek.
    m = re.match(r"^(DU|MP)[_.]?(\d{4})[_.](\d+)$", s)
    if m:
        return f"{m.group(1)}/{int(m.group(2))}/{int(m.group(3))}"
    return eli_z_adresu(s)


def bez_ogonkow(tekst):
    """Tekst bez znaków diakrytycznych — do porównań nazw plików i skrótów."""
    rozlozony = unicodedata.normalize("NFKD", tekst)
    return "".join(c for c in rozlozony if not unicodedata.combining(c))
