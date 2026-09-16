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
# Zbiór spisany z rzeczywistego rozkładu kodów w 203 454 pozycjach katalogu SN, nie
# z pamięci. Kody, które Sąd Najwyższy dzieli z sądami powszechnymi (Cz, Co, Ko, Kz),
# są tu wpisane celowo: skoro stoją także w zbiorze powszechnym, funkcja odczytu zwróci
# dla nich brak rozstrzygnięcia i przesądzi dopiero treść.
KODY_SN = {
    "ARN", "AZP", "ARZ", "RN", "PRN", "PZP", "CZP", "KZP", "UZP", "BSA",
    "CSK", "CSKP", "CKN", "CNP", "CK", "CSP", "CBP", "CBU",
    "PK", "PKN", "PZ", "PPK", "PSK", "PSKP", "PS", "UK", "UKN", "USK", "USKP", "UZ",
    "KK", "KKN", "KZS", "KSP", "KRS", "KS", "KB", "SNO", "ID", "DI",
    "WA", "WK", "WZ", "WO", "WD", "WSP", "WPK",
    "NSNC", "NSNU", "NSNK", "NSNP", "NSNZ", "NSNL",
    "NSW", "NSWR", "NSP", "NWW", "NO", "ZO",
    "CO", "CZ", "KO", "KZ",
}

# Trybunał Konstytucyjny. Ts i Tw to wstępne rozpoznanie skargi i wniosku — pozycje
# formalnie trybunalskie, choć nie są rozstrzygnięciem sprawy co do istoty.
# Kody K, P, U, W i S są w Trybunale kompletnymi sygnaturami spraw („K 18/10"), ale
# tych samych liter używają repertoria sądów powszechnych. Wpisane są w obu zbiorach,
# więc odczyt z kodu ich nie rozstrzyga i decyduje komparycja.
KODY_TK = {"TS", "TW", "SK", "KP", "KPT", "KW", "UW", "PP", "T", "K", "P", "U", "W", "S"}

# Naczelny Sąd Administracyjny — repertoria kasacyjne i zażaleniowe drugiej instancji.
KODY_NSA = {"OSK", "FSK", "GSK", "OZ", "FZ", "GZ", "OW", "FW", "GW", "OPS", "FPS", "GPS", "II OSK"}

# Krajowa Izba Odwoławcza — jedyny organ używający kodu KIO, a wcześniej UZP/ZO.
KODY_KIO = {"KIO", "KIOUZP", "KIO/UZP", "KIO/UZO", "KIO/UPZ", "UZP/ZO"}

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


def czy_interpretacja(rek, tekst, kod, organ_sadowy=None, okno=2000):
    """Zwraca (czy interpretacja, powód). Dwa niezależne znaki: kształt sygnatury
    i nagłówek treści. Wystarczy jeden, bo część pozycji ma pustą treść, a część
    ma sygnaturę przepisaną niedbale — ale gdy oba milczą, a organ w metryce jest
    skarbowy, to też przesądza.
    """
    syg = (rek.get("sygnatura") or "").strip()
    if syg and WZORZEC_SYGN_INTERPRETACJI.match(syg):
        return True, "sygnatura-wnioskowa"
    if organ_sadowy:
        # Sąd administracyjny kontrolujący interpretację przepisuje jej nagłówek i nazwę
        # organu skarbowego w pierwszych zdaniach uzasadnienia. Gdy komparycja wskazała
        # sąd, dalsze znaki interpretacji są cytatem z akt, nie charakterem dokumentu —
        # bez tego zastrzeżenia 2 146 wyroków NSA z jednego rocznika zostałoby uznanych
        # za interpretacje podatkowe.
        return False, ""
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


# ---------------------------------------------------------------------------
# Pozycje rozpoznawane po polu `rodzaj` z metryki.
#
# Poza interpretacjami podatkowymi w zbiorze orzeczeń siedzą jeszcze akty, które
# orzeczeniem sądu nie są i orzeczeniem nigdy nie były: wiążące informacje stawkowe
# i akcyzowe, informacje o opiniach zabezpieczających, odpowiedzi na interpelacje
# poselskie i wyjaśnienia resortu. Rozpoznajemy je po nazwie rodzaju, bo ich treść
# bywa nieodróżnialna od uzasadnienia — cytują te same przepisy i tę samą sprawę.
# ---------------------------------------------------------------------------

# Akty organów skarbowych — idą do wykazu interpretacji, bo to ten sam rodzaj materiału.
RODZAJE_SKARBOWE = {
    "interpretacja indywidualna", "interpretacja ogólna", "interpretacja ogolna",
    "wiążąca informacja stawkowa", "wiazaca informacja stawkowa",
    "wiążąca informacja akcyzowa", "wiazaca informacja akcyzowa",
    "wiążąca informacja o pochodzeniu", "opinia zabezpieczająca",
}

# Pisma i informacje urzędowe — nie są ani orzeczeniem, ani interpretacją.
PRZEDROSTKI_NIEORZECZNICZE = (
    "odpowiedź na interpelację", "odpowiedz na interpelacje", "odpowiedź dla senator",
    "informacja o wydaniu opinii", "informacja o odmowie wydania opinii",
    "wytyczne/wyjaśnienia", "wytyczne/wyjasnienia", "broszura", "komunikat",
)

# Czynności sądu, które nie rozstrzygają sprawy co do istoty: zarządzenie
# przewodniczącego i wyciąg z protokołu rozprawy. Zostają w wykazie, bo pochodzą od
# tego organu i dotyczą tej sprawy, ale dostają własny znacznik, żeby dało się je
# odjąć przy liczeniu orzeczeń merytorycznych. Decyzję o ich losie podejmuje Operator —
# tu zostają wyłącznie oznaczone.
RODZAJE_NIEMERYTORYCZNE = {
    "zarządzenie", "zarzadzenie", "wyciąg z protokołu", "wyciag z protokolu",
    "orzeczenia sądów", "orzeczenia sadow",
}


def charakter_z_rodzaju(rodzaj):
    """Zwraca „skarbowy", „nieorzeczenie", „niemerytoryczne" albo None."""
    if not rodzaj:
        return None
    r = str(rodzaj).strip().lower()
    if r in RODZAJE_SKARBOWE:
        return "skarbowy"
    if r in RODZAJE_NIEMERYTORYCZNE:
        return "niemerytoryczne"
    for przedrostek in PRZEDROSTKI_NIEORZECZNICZE:
        if r.startswith(przedrostek):
            return "nieorzeczenie"
    return None


# Numer wydziału zapisany cyfrą rzymską przed kodem repertorium. Trybunał Konstytucyjny
# nie dzieli się na wydziały i nigdy takiego numeru nie nadaje, a sąd powszechny nadaje
# go zawsze. Sprawdzone na materiale: wśród 15 500 pozycji o kodach K, P, U, W i S
# wszystkie 1 980 pozycji trybunalskich jest bez numeru wydziału, a wszystkie 13 766
# rozpoznanych z treści jako sądy powszechne ten numer mają. Reguła rozstrzyga więc te
# kody tam, gdzie treść milczy — bez niej 1 441 pozycji zostałoby bez przypisania.
WZORZEC_WYDZIALU = re.compile(r"^[IVXLC]{1,5}\s")

KODY_TK_LUB_POWSZECHNE = {"K", "P", "U", "W", "S"}


def organ_z_numeru_wydzialu(kod, sygnatura_norm):
    """Organ dla kodów dzielonych przez Trybunał i sądy powszechne, rozstrzygnięty
    obecnością numeru wydziału. Zwraca None dla pozostałych kodów."""
    if not kod or kod.upper() not in KODY_TK_LUB_POWSZECHNE or not sygnatura_norm:
        return None
    return "powszechny" if WZORZEC_WYDZIALU.match(sygnatura_norm) else "TK"


def rozstrzygnij_organ(z_kodu, z_pola, z_tresci):
    """Zwraca (organ, podstawa, czy_zgodne) z trzech torów rozpoznania.

    Tory nie są równorzędne w dokładności: kod repertorium sądu powszechnego mówi tylko
    „jakiś sąd powszechny", a treść mówi wprost „Sąd Okręgowy w Piotrkowie". Zgodą jest
    więc nie tylko identyczność, ale i zawieranie się w rodzinie, a wynikiem najwęższe
    z rozpoznań.

    Przy sprzeczności decyduje większość, a nie sam dokument. Powód jest konkretny:
    „III ARN 49/88" ma kod wyłączny Sądu Najwyższego i pole `sad` wskazujące ten sąd,
    a pierwsza nazwa sądu w treści to Naczelny Sąd Administracyjny — ale pada w tezie
    cytującej ustawę o NSA, nie w komparycji. Sam prymat treści przypisałby 342 takie
    orzeczenia Sądu Najwyższego niewłaściwemu organowi.

    Przy remisie pierwszeństwo ma kod wskazujący konkretny organ, bo repertorium jest
    faktem rejestracyjnym: sprawy „II SA/Wa 123/15" nie prowadzi Naczelny Sąd
    Administracyjny, choćby indeks dostawcy tak twierdził. Kod rodzinny „powszechny"
    tego pierwszeństwa nie ma — mówi za mało — i wtedy rozstrzyga treść. Każda
    sprzeczność, niezależnie od rozstrzygnięcia, zostaje odnotowana jako spór:
    Operator ma ją zobaczyć, nie odgadnąć.
    """
    glosy = [g for g in (z_kodu, z_pola, z_tresci) if g]
    if not glosy:
        return None, "brak-przeslanek", False

    sprzecznosc = any(not w_tej_samej_rodzinie(a, b)
                      for i, a in enumerate(glosy) for b in glosy[i + 1:])
    if not sprzecznosc:
        wynik = glosy[0]
        for g in glosy[1:]:
            wynik = uszczegolow(wynik, g)
        return wynik, {1: "jeden-tor", 2: "dwa-tory", 3: "trzy-tory"}[len(glosy)], True

    liczba = {}
    for g in glosy:
        liczba[g] = liczba.get(g, 0) + 1
    najwyzsza = max(liczba.values())
    przewazajace = [g for g, n in liczba.items() if n == najwyzsza]
    if len(przewazajace) == 1:
        return przewazajace[0], "wiekszosc-torow", False
    if z_kodu in przewazajace and z_kodu != "powszechny":
        return z_kodu, "kod-wbrew-polu", False
    if z_tresci in przewazajace:
        return z_tresci, "tresc-wbrew-metryce", False
    if z_kodu in przewazajace:
        return z_kodu, "kod-wbrew-polu", False
    return przewazajace[0], "pole-sad", False
