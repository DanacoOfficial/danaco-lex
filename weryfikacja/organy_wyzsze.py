"""Reguły rozpoznawania organu i charakteru pozycji w gałęzi orzecznictwa wyższego.

Gałąź obejmuje SN, TK, NSA, WSA, TSUE i KIO, a obok nich dwa zbiory, które orzeczeniem
sądowym nie są: interpretacje podatkowe organów skarbowych i pozycje, które trafiły do
worka „inny" bez ustalonego organu. Rozpoznanie idzie trzema niezależnymi torami —
kod repertorium, pole `sad` z metryki i inicjał własnej treści — bo każdy z nich bywa
pusty albo błędny osobno, ale rzadko wszystkie trzy naraz. Gdy tory się nie zgadzają,
pozycja dostaje jawny powód braku rozstrzygnięcia, nigdy cichego przypisania.
"""

import re

# ---------------------------------------------------------------------------
# Kody repertorium przypisane jednoznacznie do organu.
#
# Kod repertorium jest w polskim sądownictwie znacznikiem organu i rodzaju sprawy.
# Poniższe zbiory zawierają wyłącznie kody, które NIE występują w więcej niż jednym
# organie — kody wieloznaczne (np. „C", „K", „U") celowo pominięto, bo prowadzą
# zarówno do sądu rejonowego, jak i okręgowego, a rozstrzyga je dopiero treść.
# Zapis jest w postaci znormalizowanej: wielkie litery, bez ogonków.
# ---------------------------------------------------------------------------

# Sąd Najwyższy. ARN, AZP, RN, PRN to dawne repertoria rewizji nadzwyczajnych i uchwał
# składu siedmiu sędziów Izby Administracyjnej, Pracy i Ubezpieczeń Społecznych —
# nie istnieją w żadnym innym sądzie, więc sam kod wystarcza do przypisania.
KODY_SN = {
    "ARN", "AZP", "ARZ", "RN", "PRN", "PZP", "CZP", "KZP", "UZP", "BSA",
    "CSK", "CSKP", "CKN", "CNP", "CK", "CSP", "CBP", "CBU",
    "PK", "PKN", "PZ", "PPK", "UK", "UKN", "USKP", "UZ",
    "KK", "KKN", "KZS", "KSP", "KRS", "SNO", "ID", "DI",
    "WA", "WK", "WZ", "WO", "WD", "WSP", "WPK",
    "NSNC", "NSNU", "NSNK", "NSNP", "NSNZ", "NSNL",
}

# Trybunał Konstytucyjny. Ts i Tw to wstępne rozpoznanie skargi i wniosku — pozycje
# formalnie trybunalskie, choć nie są rozstrzygnięciem sprawy co do istoty.
KODY_TK = {"TS", "TW", "SK", "KP", "KPT", "KW", "UW", "PP", "T"}

# Naczelny Sąd Administracyjny — repertoria kasacyjne i zażaleniowe drugiej instancji.
KODY_NSA = {"OSK", "FSK", "GSK", "OZ", "FZ", "GZ", "OW", "FW", "GW", "OPS", "FPS", "GPS", "II OSK"}

# Krajowa Izba Odwoławcza — jedyny organ używający kodu KIO, a wcześniej UZP/ZO.
KODY_KIO = {"KIO", "KIOUZP"}

# Sąd Apelacyjny — repertoria z wiodącą literą A, poza kodami SOKiK poniżej.
KODY_SA = {
    "ACA", "ACZ", "ACO", "AKA", "AKZ", "AKZW", "AKO", "AKP", "AUA", "AUZ",
    "AGA", "AGZ", "AGO", "APA", "APZ", "APO", "AS", "ASZ",
}

# Sąd Okręgowy w Warszawie, XVII Wydział Ochrony Konkurencji i Konsumentów.
# Kody AmA, AmC, AmE, AmT, AmK, AmZ, AmW po normalizacji tracą małe „m", ale i tak
# pozostają unikalne — żaden inny sąd ich nie używa. Przypisanie idzie do sądu
# okręgowego, nie apelacyjnego, mimo wiodącej litery A.
KODY_SOKIK = {"AMA", "AMC", "AME", "AMT", "AMK", "AMZ", "AMW", "AMM"}

# Repertoria wyłącznie sądów powszechnych pierwszej i drugiej instancji.
KODY_POWSZECHNE = {
    "C", "CA", "CZ", "CO", "CG", "CGG", "CPS", "NC", "GNC", "NS", "NSM", "RC", "RNS",
    "K", "KA", "KZ", "KZW", "KO", "KOW", "KP", "KOP",
    "P", "PA", "PO", "PM", "U", "UA", "W", "WS", "WSC",
    "GC", "GA", "GZ", "GCO", "GO", "S", "SZ", "ZP", "ZS", "N", "NSKP",
}

# Wojewódzkie sądy administracyjne — kod niesie skrót siedziby po ukośniku.
# „I SA/Wa 1/20" to WSA w Warszawie; ten sam kod w drugiej instancji poprzedza numer
# NSA, dlatego samo dopasowanie kodu nie przesądza i wymaga zgody z treścią.
KODY_WSA = {
    "SA/WA", "SA/GL", "SA/KR", "SA/WR", "SA/PO", "SA/GD", "SA/LD", "SA/LU", "SA/SZ",
    "SA/BD", "SA/RZ", "SA/BK", "SA/OL", "SA/GO", "SA/KE", "SA/OP",
}

MAPA_KODOW = [
    (KODY_SN, "SN"),
    (KODY_TK, "TK"),
    (KODY_NSA, "NSA"),
    (KODY_KIO, "KIO"),
    (KODY_SA, "SA"),
    (KODY_SOKIK, "SO"),
    (KODY_WSA, "WSA"),
    (KODY_POWSZECHNE, "powszechny"),
]


# Kody, które mówią tylko tyle, że sprawę prowadził jakiś sąd powszechny, bez wskazania
# instancji. Traktujemy je jako przesłankę rodzinową, słabszą od kodu wyłącznego —
# inaczej „V Kz 777/19" z treścią sądu okręgowego liczyłoby się jako spór, choć sąd
# okręgowy jest sądem powszechnym i żadnej sprzeczności tu nie ma.
RODZINY = {
    "powszechny": {"SR", "SO", "SA", "powszechny"},
}


def w_tej_samej_rodzinie(a, b):
    """Czy dwa rozpoznania da się pogodzić: identyczne albo jedno jest rodziną drugiego."""
    if a == b:
        return True
    return b in RODZINY.get(a, ()) or a in RODZINY.get(b, ())


def uszczegolow(a, b):
    """Z dwóch zgodnych rozpoznań zwraca węższe — sąd okręgowy jest dokładniejszą
    odpowiedzią niż „sąd powszechny"."""
    if a == "powszechny":
        return b
    return a


# Sygnatura sprawy przed Trybunałem Sprawiedliwości ma własny kształt: litera sprawy,
# łącznik, numer, rok („C-430/13", „T-125/03 P"). Kod „C" z tej sygnatury jest tym samym
# znakiem co repertorium cywilne sądu rejonowego, więc bez rozpoznania kształtu całości
# każde orzeczenie TSUE lądowałoby wśród spraw cywilnych sądu powszechnego.
WZORZEC_SYGN_TSUE = re.compile(r"^\s*[CTF]\s*-\s*\d{1,4}\s*/\s*\d{2,4}\b")


def czy_sygnatura_tsue(sygnatura):
    return bool(sygnatura and WZORZEC_SYGN_TSUE.match(str(sygnatura)))


def organ_z_kodu(kod):
    """Organ wywiedziony z samego kodu repertorium albo None, gdy kod jest wieloznaczny.

    Kolejność sprawdzania ma znaczenie tylko tam, gdzie zbiory się stykają: kod „KP"
    prowadzi i do Trybunału (wniosek Prezydenta), i do sądu rejonowego (sprawy karne
    wykonawcze). Taki kod zwracamy jako nierozstrzygnięty, żeby rozstrzygnęła treść.
    """
    if not kod:
        return None
    k = kod.upper()
    trafienia = [organ for zbior, organ in MAPA_KODOW if k in zbior]
    if len(trafienia) == 1:
        return trafienia[0]
    return None


# ---------------------------------------------------------------------------
# Rozpoznanie organu z inicjału własnej treści.
#
# Orzeczenie zaczyna się od komparycji, w której organ nazywa sam siebie. To najmocniejszy
# dowód, jaki mamy w materiale — mocniejszy od metryki, bo metryka pochodzi z indeksu
# dostawcy, a komparycja z dokumentu. Szukamy w oknie 3000 znaków, bo przed komparycją
# stoi bywa nagłówek zrzutu i teza.
# ---------------------------------------------------------------------------

WZORCE_ORGANU = [
    ("KIO", re.compile(r"Krajow[ay][a-ząćęłńóśźż]*\s+Izb[ayę]\s+Odwoławcz", re.I)),
    # Orzeczenie TSUE w polskiej wersji zaczyna się od „WYROK TRYBUNAŁU (druga izba)"
    # albo „POSTANOWIENIE TRYBUNAŁU" — bez słowa „Sprawiedliwości". Zaraz potem stoi
    # nazwa sądu odsyłającego, więc wzorzec trybunalski musi być sprawdzany pierwszy,
    # inaczej każde odesłanie prejudycjalne zostałoby przypisane sądowi krajowemu.
    ("TSUE", re.compile(r"(WYROK|POSTANOWIENIE|OPINIA)\s+(TRYBUNA[ŁL]U|S[ĄA]DU\s+\(|S[ĄA]DU\s+PIERWSZEJ)"
                        r"|Trybuna[łl]\s+Sprawiedliwo[śs]ci|TRYBUNA[ŁL]\s+SPRAWIEDLIWO"
                        r"|regulaminu\s+post[ęe]powania\s+przed\s+Trybuna[łl]em"
                        r"|Odes[łl]anie\s+prejudycjalne", re.I)),
    ("TK", re.compile(r"Trybuna[łl]\s+Konstytucyjn", re.I)),
    ("NSA", re.compile(r"Naczeln[ye]\w*\s+S[ąa]d\w*\s+Administracyjn", re.I)),
    ("WSA", re.compile(r"Wojew[óo]dzki\w*\s+S[ąa]d\w*\s+Administracyjn", re.I)),
    ("SN", re.compile(r"S[ąa]d\w*\s+Najwy[żz]sz", re.I)),
    ("SA", re.compile(r"S[ąa]d\w*\s+Apelacyjn", re.I)),
    ("SO", re.compile(r"S[ąa]d\w*\s+Okr[ęe]gow", re.I)),
    ("SR", re.compile(r"S[ąa]d\w*\s+Rejonow", re.I)),
]

# Interpretacja podatkowa nazywa się wprost w pierwszym wierszu i wskazuje organ
# skarbowy. Rozpoznajemy oba znaki osobno, bo część zrzutów gubi nagłówek, a część
# gubi nazwę organu.
WZORZEC_INTERPRETACJA = re.compile(
    r"INTERPRETACJA\s+(INDYWIDUALNA|OG[ÓO]LNA)|Dyrektor\s+Krajowej\s+Informacji\s+Skarbowej"
    r"|Dyrektor\s+Izby\s+Skarbowej|Minister\s+Finans[óo]w\s+.{0,40}interpretacj"
    r"|zmienia\s+z\s+urz[ęe]du\s+interpretacj",
    re.I,
)
WZORZEC_PODSTAWA_INTERPRETACJI = re.compile(r"art\.\s*14[bcde]\s*(§|par)", re.I)

# Kody wnioskowe Dyrektora Krajowej Informacji Skarbowej i dawnych izb skarbowych.
# Sygnatura interpretacji nie ma kształtu sygnatury sądowej: to kod izby, symbol
# ustawy podatkowej i numer sprawy, np. „IPPB1/415-149/12-4/ASZ" albo „0114-KDIP3-2...".
WZORZEC_SYGN_INTERPRETACJI = re.compile(
    r"^(?:\d{4}[-.])?(?:IPPB|IPPP|IPPD|IBPB|IBPP|IBPBI|ILPB|ILPP|ITPB|ITPP|IPTPB|IPTPP"
    r"|DD\d|PT\d|PB\d|KDIP|KDIB|KDIL|KDIT|KDWP|KDST|DKI|DOP|PP\d|PL/|AG-|DPP)",
    re.I,
)


def organ_z_tresci(tekst, okno=3000):
    """Zwraca (organ albo None, dowód). Bierzemy pierwsze dopasowanie w oknie, bo dalej
    w uzasadnieniu cytowane są orzeczenia innych sądów — „Sąd Najwyższy w wyroku z dnia"
    w środku uzasadnienia wyroku sądu rejonowego nie czyni z niego orzeczenia SN.
    """
    if not tekst:
        return None, "brak-tresci"
    fragment = tekst[:okno]
    najlepsze = None
    for organ, wzorzec in WZORCE_ORGANU:
        m = wzorzec.search(fragment)
        if m and (najlepsze is None or m.start() < najlepsze[1]):
            najlepsze = (organ, m.start())
    if najlepsze:
        return najlepsze[0], "komparycja"
    return None, "nie-znaleziono"


def czy_interpretacja(rek, tekst, kod, okno=2000):
    """Zwraca (czy interpretacja, powód). Dwa niezależne znaki: kształt sygnatury
    i nagłówek treści. Wystarczy jeden, bo część pozycji ma pustą treść, a część
    ma sygnaturę przepisaną niedbale — ale gdy oba milczą, a organ w metryce jest
    skarbowy, to też przesądza.
    """
    syg = (rek.get("sygnatura") or "").strip()
    if syg and WZORZEC_SYGN_INTERPRETACJI.match(syg):
        return True, "sygnatura-wnioskowa"
    if tekst:
        fragment = tekst[:okno]
        if WZORZEC_INTERPRETACJA.search(fragment):
            return True, "naglowek-tresci"
        # Powołanie art. 14b Ordynacji podatkowej przesądza tylko wtedy, gdy stoi na
        # samym początku dokumentu i sygnatura nie jest sądowa. Sąd administracyjny
        # i Trybunał też cytują ten przepis, kontrolując interpretację — bez tego
        # zastrzeżenia każdy taki wyrok zostałby uznany za interpretację.
        if kod is None and WZORZEC_PODSTAWA_INTERPRETACJI.search(fragment[:600]):
            return True, "podstawa-art-14b"
    sad = (rek.get("sad") or "") + " " + (rek.get("sad_norm") or "")
    if re.search(r"Dyrektor\s+(Krajowej\s+Informacji\s+Skarbowej|Izby\s+Skarbowej)"
                 r"|Minister\s+Finans[óo]w", sad, re.I):
        return True, "organ-skarbowy-w-metryce"
    return False, ""


# Pozycje, które nie są ani orzeczeniem sądu, ani interpretacją: pisma urzędowe,
# komunikaty, wzory. Wykrywamy je po inicjale treści, bo sygnatura bywa sądowa.
WZORZEC_NIEORZECZENIE = re.compile(
    r"^\s{0,40}(KOMUNIKAT|OBWIESZCZENIE|ZAWIADOMIENIE|INFORMACJA\s+O\b|WZ[ÓO]R\b"
    r"|UZASADNIENIE\s+PROJEKTU|PROJEKT\s+USTAWY|OPINIA\s+PRAWNA|PISMO\s+OKÓLNE"
    r"|INTERPELACJA|ODPOWIED[ŹZ]\s+NA\s+INTERPELACJ)",
    re.I,
)


def czy_nieorzeczenie(tekst, okno=400):
    if not tekst:
        return False, ""
    m = WZORZEC_NIEORZECZENIE.match(tekst[:okno].lstrip())
    if m:
        return True, m.group(1).upper()
    return False, ""
