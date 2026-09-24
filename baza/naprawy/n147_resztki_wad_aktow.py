"""Naprawa n147: resztki wad gałęzi akty po trzeciej weryfikacji naprawy n142 (24.09.2026).

Wykazy weryfikatora leżą w <biegi>/zdjete/20260924-wady-aktow/ (WER3-*.tsv). Cztery wady:

1. Przedmiot spoza nagłówka (WER3-przedmiot-spoza-naglowka.tsv, dzienniki wojewódzkie): pole
   „Przedmiot:” ma pochodzić z nagłówka treści tej pozycji. Szukany jest w treści znacznik
   pozycji („Poz. N” albo sam numer N jako osobny kawałek wiersza, N z nazwy pliku), a za nim —
   w tej samej szpalcie — tytuł aktu („Uchwała Nr …”, „Zarządzenie …” itd.), wiersz „z dnia …”
   i fraza „w sprawie …” (także „sprawie …” z urwanym „w” oraz „o …”, „zmieniająca …”,
   „wprowadzająca …”, „do porozumienia …”). Fraza zbierana do pustego wiersza, „Na podstawie”,
   „§”, „Art.”, podpisu albo nagłówka strony; przeniesienia wyrazów złączone, białe znaki
   ściśnięte, przedrostek „w sprawie” zdjęty (tak stoi pole w pozostałych plikach), kropka
   końcowa zdjęta (pole kończy się „r”, nie „r.”, jak w pozostałych plikach). We frazie znaki
   sterujące mapowane jak w punkcie 3, znaki C0 i miękki łącznik usunięte, a litery 1250
   odczytane jako Latin-1 wewnątrz wyrazu („g³osowania”, „DOBRODZIEÑ”) zamienione na polskie
   („m³” zostaje). Szpalty wyznaczane z pionowego odstępu stron dwuszpaltowych; wiersz pusty
   tylko w jednej szpalcie nie jest odstępem. Fraza zamknięta pustym wierszem musi mieć pewny
   koniec (dalej podstawa prawna / paragraf albo kropka po pełnym wyrazie). Przedmiot jest
   zmieniany tylko wtedy, gdy wszystkie znalezione nagłówki pozycji dają to samo brzmienie;
   brak nagłówka, rozbieżne nagłówki, zbyt krótka albo nieliterowa fraza — pole zostaje, plik
   trafia do wykazu pominiętych z powodem.
2. „$” w roli „§” (WER3-dolar-bez-paragrafu.tsv, tylko ocena „dolar-w-roli-paragrafu”,
   5 plików bez „§”): „$” przed numerem jednostki (1–4 cyfry, klasyfikacja budżetowa,
   „$ 283 p. k.”, „w $ 9 ust. 4”) zamieniany na „§”; kwoty („$53.358,00”), śmieć OCR
   („$0-”, „$8'ZCT”, „$1228 8Ł”) i wskazane niżej konteksty zostają. Zmieniany jest sam znak.
3. Znaki sterujące U+0080–U+009F w metryczce (WER3-sterujace-znaki-metryczki.tsv i każdy
   inny plik gałęzi akty z takim znakiem w metryczce): to bajty kodowania 1250 odczytane jako
   Latin-1 — każdy zamieniany na znak cp1250 („\\x84” → „„”, „\\x96” → „–”, „\\x8f” → „Ź” …),
   znaki bez odpowiednika w cp1250 (0x81, 0x83, 0x88, 0x90, 0x98) usuwane. Znak sterujący
   stojący tuż przed literą, którą sam oznacza („\\x9cś”), daje jedną literę. Dwa pliki
   Dz. Urz. UE z wykazu mają całe pola zapisane w 1250 czytanym jako 1252 („Protokó£”,
   „okreœlaj¹cy”) — te wiersze metryczki odkodowane w całości (cp1252 → cp1250), gdy
   odkodowanie jest bezstratne. Treść pliku bez zmian.
4. Tekst skonsolidowany UE DzUrzUE_2013_02013R1242-20131224.txt — biblioteka ma wydanie
   32013R1242; tekst ujednolicony nie jest wydaniem (zasada 6 opisu biblioteki) — zdjęty.

Poza zakresem: pliki z manifestu biegu cięcia Dz.U./M.P. i z jego wykazu
WER4-P1-tekst-sasiada-watpliwy.tsv oraz pliki zmienione przez kogoś w ostatnich 10 minutach
(wypisane w pominiętych).

Pliku nie nadpisuje się w miejscu: zdejmowany plik idzie os.rename do katalogu naprawy,
zmieniany — kopią oryginału do katalogu naprawy, nowa postać przez plik tymczasowy na tym
samym dysku (poza biblioteką) i os.replace. MANIFEST.tsv (rodzaj, ścieżka, ścieżka
w zdjętych, nowa ścieżka, powód) pozwala cofnąć każdy ruch: skopiować plik z katalogu
zdjętych z powrotem pod ścieżkę.

Użycie: python-lex baza/naprawy/n147_resztki_wad_aktow.py [--wykonaj]   (bez: na sucho)

PĘTLA POPRAWKOWA 2 (--petla-2). Zakres wyłącznie dwa wykazy weryfikatora pętli 1, leżące
w katalogu naprawy:

a. WER-dolar-w-roli-paragrafu.tsv (213 plików gałęzi akty bez „§”, w których „$” pełni rolę
   paragrafu). Pliki z kolumną w_zakresie_biegu_ciecia_dzu_mp=tak oraz pliki, które bieg
   cięcia Dz.U./M.P. ma w chwili biegu w swoim manifeście albo w wykazie WER4-P1, są pomijane.
   W treści zamieniane na „§”: „$” przed numerem jednostki na początku wiersza albo po spacji,
   nawiasie, cudzysłowie („$ 2. Wykonanie”, „$2⏎Uchwała”, „w $ 3 ust. 3”, „$ I.”, „$ l.”);
   „$” sklejone z przyimkiem „w”/„z” („w$ 1”, „w$24i”, „z$ 3”); znak „§” odczytany przez OCR
   jako dwa znaki — „S$”/„$S” po „w” („wS$2:”, „w$S 4ust.”) i „S$”, „8$”, „5$” na początku
   wiersza przed numerem („8$ 1.”, „S$ 24a.”) — zamieniany na jeden „§”; samotne „$.” w wierszu
   w miejscu paragrafu. Zostają: śmieć OCR w wyrazach („$praw”, „$ranic”, „Krzy$ tof”,
   „85$/2016”), śmieć tabel („+ + $ Parcele”, „$ F , :”, „Z $ =”) i podpisów („S$⏎Krajowej”).
   Wszystkie 252 wystąpienia „$” w tych plikach przejrzane ręcznie przed biegiem; kwot w USD
   w nich nie ma. Metryczka bez zmian.
b. WER-przedmiot-pominiecie-nieuzasadnione.tsv (30 plików dzienników wojewódzkich): pole
   „Przedmiot:” ustawiane na frazę z nagłówka pozycji podaną w wykazie (sprawdzoną ręcznie
   przez weryfikatora i powtórnie przed tym biegiem). Litery „ś”/„ź” stoją w treści tych stron
   jako znaki sterujące U+009C/U+009F (bajty 1250 czytane jako Latin-1) — fraza ma je
   odczytane jak w punkcie 3, poza tym jest dosłownie z nagłówka (przeniesienia złączone, białe
   znaki ściśnięte, „w sprawie” i kropka końcowa zdjęte). Przed zmianą bieg sprawdza, że wyrazy
   frazy stoją w treści (po odczytaniu znaków sterujących). Fraza pomorskie 2003_1-9 dokończona po łamaniu
   szpalty (dalszy ciąg „w spra-” stoi u góry prawej szpalty tej samej strony). Plik jest
   zmieniany tylko wtedy, gdy obecne pole jest takie, jak je zastał weryfikator. Treść bez
   zmian.

Kopie oryginałów pętli 2 leżą w <katalog naprawy>/petla-2/<ścieżka> (pliki mogły być już
zmieniane w pętli 1 — ich kopie z pętli 1 zostają nietknięte). Wiersze manifestu pętli 2 mają
powód z przedrostkiem „petla-2:”. Wykazy wyniku: POMINIETE-petla-2.tsv, PRZEDMIOTY-petla-2.tsv,
DOLARY-petla-2.tsv, WYNIK-petla-2.json (z przyrostkiem -na-sucho przy próbie) oraz
DOLAR-poza-wykazem-petla-2.tsv — pliki gałęzi bez „§” z podobnym „$” spoza wykazu weryfikatora,
tylko do wglądu, nieruszane.

Użycie: python-lex baza/naprawy/n147_resztki_wad_aktow.py --petla-2 [--wykonaj]

PĘTLA POPRAWKOWA 3 (--petla-3). Zakres wyłącznie dwa wykazy weryfikatora pętli 2, leżące
w katalogu naprawy:

a. WER-petla-3-dolar-w-roli-paragrafu.tsv (168 plików gałęzi akty bez „§”). 19 plików
   z kolumną w_zakresie_biegu_ciecia_dzu_mp=tak oraz pliki, które bieg cięcia Dz.U./M.P. ma
   w chwili biegu w manifeście albo w wykazie WER4-P1, są pomijane do czasu zwolnienia.
   Zostaje 149 plików. Zamieniane na „§” jak w pętli 2 (wzorce DOLAR_P2) oraz dodatkowo
   (DOLAR_P3_DODATKOWE, sprawdzone ręcznie na wszystkich wystąpieniach „$” w tych plikach):
   „W$2:”, „W$ 3/”, „1W$ 16Regulaminu” (wielka litera przyimka); „w S$ 1,”; „„5$ 1.” po
   cudzysłowie; „5$1.” na początku wiersza; „w8$1”, „w8$ 1”; „art. 105 $⏎1”, „zmienianym $⏎5”
   (numer w następnym wierszu); „-$1. W” w zlanych szpaltach; klasyfikacja budżetowa („$ 4300.”,
   „$.0690.”, „w $ 2310-”, „$⏎952 Przychody”); „| $ :2. Rozporządzenie”; „art, 59 $ I ustawy”;
   „Ł3i$ 4 rozporządzenia”; samotne „$i” w wierszu; „$ 1.1. Ustala” na początku wiersza;
   „1) $_2 otrzymuje”. Dwuznakowe odczyty „§” („S$”, „5$”, „8$”) dają jeden „§”, podkreślnik
   w „$_2” zostaje (zmieniany jest sam znak). Zostają: nagłówki kolumn tabel budżetowych
   („$$ NAZWA”, „S$ NAZWA”, „__$. NAŻWA” — „§” kolumny, nie przed numerem jednostki), drugi „$”
   w „w $ 2310- $ dotacje”, legenda mapy „$ OZNACZENIA”, śmieć OCR w wyrazach („$traż”,
   „KLA$Y”, „Dawid$gródeckiej”, „$Srodowisko”, „POII$S”) i odwrócona tabela slaskie
   2009_38-897. Metryczka bez zmian. Pliki uznane przez weryfikatora za śmieć albo kwoty
   (WYKLUCZENIA-dolar-nie-paragraf-petla-3.txt) nie są ruszane.
b. WER-petla-3-przedmiot-pominiecie-nieuzasadnione.tsv (39 plików dzienników wojewódzkich):
   pole „Przedmiot:” ustawiane na frazę z nagłówka pozycji podaną w wykazie, dosłownie —
   także z błędami OCR samego nagłówka („dotycząc o zagadnień”, „administracji owej”, „się
   terenie”, „Sp. z .o. o.”); zdjęta tylko kropka końcowa („r.” → „r”, jak w pozostałych
   polach). Plik jest zmieniany tylko wtedy, gdy obecne pole jest takie, jak je zastał
   weryfikator, i gdy fraza stoi dosłownie w treści: w całym tekście albo w jednej szpalcie
   (szpalty rozdzielane pionowym odstępem strony, przeniesienia złączone, białe znaki
   ściśnięte, znaki sterujące odczytane jak w punkcie 3). Dwie frazy przechodzą przez
   szpalty (PRZEDMIOT_PRZEZ_SZPALTY): pomorskie 2002_61-1407 (prawa szpalta „głosowa-”, dalej
   „nia na terenie … w wybo-” i „rach samorządowych …” na początku wierszy lewej) i pomorskie
   2003_34-449 (dół lewej szpalty do „motywacyjne-”, dalszy ciąg „go, funkcyjnego …” u góry
   prawej szpalty strony 1419) — sprawdzane kawałkami, każdy dosłownie w treści. Poza
   zakresem: 19 informacji o decyzjach Prezesa URE (DO-ROZSTRZYGNIECIA-…) i 79 uzasadnionych
   pominięć z POMINIETE.tsv. Treść bez zmian.

Kopie oryginałów pętli 3 leżą w <katalog naprawy>/petla-3/<ścieżka>. Wiersze manifestu pętli 3
mają powód z przedrostkiem „petla-3:”. Plik zmieniony we wcześniejszej pętli cofa się w odwrotnej
kolejności pętli (najpierw kopia z petla-3/, potem wcześniejsza). Wykazy wyniku:
POMINIETE-petla-3.tsv, PRZEDMIOTY-petla-3.tsv, DOLARY-petla-3.tsv, WYNIK-petla-3.json
(z przyrostkiem -na-sucho przy próbie).

Użycie: python-lex baza/naprawy/n147_resztki_wad_aktow.py --petla-3 [--wykonaj]
"""
import collections
import json
import os
import re
import shutil
import sys
import time
from multiprocessing import Pool

BIB = "/danaco/projekty/danaco-lex/zrodla_biblioteka"
BIEGI = "/danaco/uzytkownik/admin/tmp/danaco-lex-biegi"
ZDJETE = os.path.join(BIEGI, "zdjete", "20260924-wady-aktow-2")
WER = os.path.join(BIEGI, "zdjete", "20260924-wady-aktow")
CIECIE = os.path.join(BIEGI, "zdjete", "20260924-ciecie-dzu-mp")
TMP = os.path.join(BIEGI, "tmp-n147")
MANIFEST = os.path.join(ZDJETE, "MANIFEST.tsv")
ZN = "\n\nTreść:\n"
SKONS = "akty/dziennik-urzedowy-unii-europejskiej/2013/DzUrzUE_2013_02013R1242-20131224.txt"
SKONS_WYDANIE = "akty/dziennik-urzedowy-unii-europejskiej/2013/DzUrzUE_2013_32013R1242.txt"
PROG_OBCY = 600  # s: plik zmieniony tak niedawno przez kogoś innego — pomijany

# --- 3. znaki sterujące --------------------------------------------------------------------
C1 = {chr(b) for b in range(0x80, 0xA0)}


def _cp1250(b):
    try:
        return bytes([b]).decode("cp1250")
    except UnicodeDecodeError:
        return ""


MAPA_C1 = {b: _cp1250(b) for b in range(0x80, 0xA0)}
LITERY_C1 = {chr(b): MAPA_C1[b] for b in range(0x80, 0xA0) if MAPA_C1[b].isalpha()}
W_C1 = re.compile("[\x80-\x9f]")
W_1252 = re.compile("[³¹¿œŸ¥£ê¯]")


def mapuj_c1(s):
    for z, lit in LITERY_C1.items():
        s = s.replace(z + lit, lit)
    return W_C1.sub(lambda m: MAPA_C1[ord(m.group(0))], s)


LACINKA = {"¹": "ą", "³": "ł", "¿": "ż", "œ": "ś", "Ÿ": "ź", "ê": "ę", "æ": "ć", "ñ": "ń",
           "¥": "Ą", "£": "Ł", "¯": "Ż", "Œ": "Ś", "Ê": "Ę", "Æ": "Ć", "Ñ": "Ń"}
W_LACINKA = re.compile("(?<=[^\\W\\d_])[" + "".join(LACINKA) + "]|[" + "".join(LACINKA)
                       + "](?=[^\\W\\d_])")


def mapuj_lacinke(s):
    """Litery 1250 odczytane jako Latin-1 wewnątrz wyrazu („g³osowania”, „DOBRODZIEÑ”);
    „m³” (metr sześcienny) zostaje, bo po „³” nie stoi litera."""
    return W_LACINKA.sub(lambda m: m.group(0) if (m.group(0) in "³¹" and not
                         re.match(r"[^\W\d_]", s[m.end():m.end() + 1] or " ")) and
                         s[m.start() - 1:m.start()] == "m" else LACINKA[m.group(0)], s)


def odkoduj_1252(s):
    """Wartość pola metryczki zapisana w 1250, odczytana jako 1252 — odkodowanie bezstratne
    albo None. Klucz („Tytuł:”) zostaje; „£” po małej literze w wyrazie („Protokó£”) to
    „ł” — małe „ł” w 1250 (0xB3) i duże (0xA3) różnią się jednym bitem."""
    k, sep, v = s.partition(": ")
    if not sep:
        return None
    try:
        w = v.encode("cp1252").decode("cp1250")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return None
    w = re.sub(r"(?<=[a-ząćęłńóśźż])Ł", "ł", w)
    return k + sep + w if w != v else None


# --- 2. dolar ------------------------------------------------------------------------------
W_DOLAR = re.compile(r"(?:(?<=^)|(?<=[\s(]))\$(?=_?[ ]?\d{1,4}[a-z]?(?![\d'’])"
                     r"(?![.,]\d{2})(?:[\s.;,:)]|$))", re.M)
# Konteksty „$” przed liczbą, które nie są paragrafem (śmieć OCR tabel, kolumny tabeli).
DOLAR_NIE = ("$1228 8Ł", "$ 8 -Ś", "5 $ 5 Kierunki", "o $ 05 l", "Z $ 9 10")


def dolary(tresc):
    zakazane = set()
    for k in DOLAR_NIE:
        i = tresc.find(k)
        while i >= 0:
            zakazane.add(i + k.index("$"))
            i = tresc.find(k, i + 1)
    n = 0
    out = []
    last = 0
    for m in W_DOLAR.finditer(tresc):
        if m.start() in zakazane:
            continue
        out.append(tresc[last:m.start()])
        out.append("§")
        last = m.end()
        n += 1
    out.append(tresc[last:])
    return "".join(out), n


# --- 1. przedmiot z nagłówka pozycji -------------------------------------------------------
W_TYTUL = re.compile(r"(UCHWAŁA|Uchwała|ZARZĄDZENIE|Zarządzenie|ROZPORZĄDZENIE|Rozporządzenie|"
                     r"POROZUMIENIE|Porozumienie|OBWIESZCZENIE|Obwieszczenie|POSTANOWIENIE|"
                     r"Postanowienie|DECYZJA|Decyzja|ANEKS|Aneks|UMOWA|Umowa|STATUT|Statut|"
                     r"REGULAMIN|Regulamin|ROZSTRZYGNIĘCIE|Rozstrzygnięcie|OGŁOSZENIE|Ogłoszenie|"
                     r"KOMUNIKAT|Komunikat|STANOWISKO|Stanowisko|INFORMACJA|Informacja)\b")
W_ZDNIA = re.compile(r"(^|\s)z\s+dnia\b|\bdnia\s+\d{1,2}\s+\w+\s+\d{4}", re.I)
W_SPRAWIE = re.compile(r"^(?:[Ww]\s*sprawie|[Ss]prawie)\b[:\s]*(.*)$")
W_STOP = re.compile(r"^(Na\s+podstawie|§|\$|Art\.|Działając|Dziennik\s+Urzędowy|"
                    r"Województwa\s+\w+|Przewodnicząc|Wiceprzewodnicząc|Rada\s+\w+\s+uchwala|"
                    r"\d+\.\s+[A-ZŁŚŻŹ]|Poz\.\s*\d|\*|[-–—_]{3,}|Uchwała\s+wchodzi|"
                    r"zawart\w*\s+(pomiędzy|między)\s*:?\s*$|Wykonanie\s+uchwały|Rozdział|ROZDZIAŁ|Podstawa\s+prawna|Zarządzam|Rada\s+(Gminy|Miejska|Miasta|Powiatu)\b.*\buchwala)")
W_SLAD_OBCY = re.compile(r"§|Wykonanie uchwały|Uchwała wchodzi|Przewodnicząc|uchwala,? co|"
                         r"co następuje|Strony porozumienia|pomiędzy\s*:|przez\s*:|działają\s*:|"
                         r"\s\d\)\s|[-–—]{3,}|\*|:$")
W_GLOWKA = re.compile(r"^(Dziennik\s+Urzędowy|Województwa\s+\w+|Poz\.\s*\d|[-–—]\s*\d+\s*[-–—]$)")
W_SKROT = re.compile(r"(\s|^)(r|nr|Nr|im|ul|pkt|ust|art|poz|św|os|Dz|Urz|Woj|zm|późn|tj|t\.j|"
                     r"lit|str|godz|sp|o\.o)\.$")
W_URWANE = re.compile(r"(\s(dla|w|we|na|z|ze|i|oraz|do|od|o|po|przez|a|lub|albo|pod|nad|"
                      r"przy|jako|od|ich|jej|jego)|[-–,(])$")
W_POCZATEK = re.compile(r"^([Ww]\s*sprawie\b|[Ss]prawie\b|o\s|zmieniając[aey]\b|"
                        r"wprowadzając[aey]\b|"
                        r"uchylając[aey]\b|dotycząc[aey]\b|w\s+przedmiocie\b|"
                        r"do\s+([Pp]orozumienia|[Uu]mowy|[Uu]chwały|[Ss]tatutu)\b)")
LITERA = re.compile(r"[^\W\d_]")


def kawalki(w):
    """Kawałki wiersza oddzielone co najmniej dwiema spacjami: (kolumna, tekst)."""
    return [(m.start(), m.group(0)) for m in re.finditer(r"\S+(?: \S+)*", w)]


def rynna(wiersze):
    """Kolumna pionowego odstępu między szpaltami albo None (układ jednoszpaltowy)."""
    dlugie = [w for w in wiersze if len(w.rstrip()) > 90]
    if len(dlugie) < 8:
        return None
    najl, wynik = 0.0, None
    for c in range(45, 95):
        pusto = sum(1 for w in dlugie if w[c - 1:c + 1].strip() == "")
        f = pusto / len(dlugie)
        if f > najl:
            najl, wynik = f, c
    return wynik if najl >= 0.8 else None


def szpalta(w, lewa, gr):
    if gr is None:
        return w.strip()
    ks = [k for c, k in kawalki(w) if (c < gr) == lewa]
    return "   ".join(ks).strip()


def zlacz(czesci):
    t = ""
    for c in czesci:
        c = re.sub(r"\s+", " ", c).strip()
        if not t:
            t = c
        elif re.search(r"\S-$", t) and c[:1].islower():
            t = t[:-1] + c
        elif re.search(r"\S-$", t):
            t = t + c
        else:
            t = t + " " + c
    return re.sub(r"\s+", " ", t).strip()


def temat_od(kol, i0):
    """Z listy wierszy jednej szpalty, od wiersza i0 (tytuł aktu): fraza przedmiotu albo
    (None, powód). Fraza to pierwszy po wierszu „z dnia” wiersz zaczęty od „w sprawie”
    albo innego początku przedmiotu („o …”, „zmieniająca …”, „do porozumienia …”)."""
    zdnia = bool(W_ZDNIA.search(kol[i0]))
    j = i0 + 1
    while j < len(kol) and j <= i0 + 8:
        k = kol[j]
        if not k:
            j += 1
            continue
        if zdnia and W_POCZATEK.match(k):
            break
        if W_STOP.match(k) and not k.startswith("Województwa"):
            return None, "brak-frazy-w-sprawie-przed-podstawa"
        if W_ZDNIA.search(k):
            zdnia = True
        j += 1
    else:
        return None, ("brak-frazy-po-tytule" if zdnia else "brak-z-dnia-po-tytule")
    if j >= len(kol):
        return None, "brak-frazy-po-tytule"
    m = W_SPRAWIE.match(kol[j])
    czesci = [m.group(1) if m else kol[j]]
    koniec = None
    for n, k in enumerate(kol[j + 1:j + 12], start=j + 1):
        if not k or W_STOP.match(k):
            koniec = n
            break
        czesci.append(k)
    if koniec is None:
        return None, "fraza-bez-konca"
    # Fraza zamknięta podstawą prawną, paragrafem itp. — koniec pewny. Zamknięta pustym
    # wierszem — pewny tylko wtedy, gdy dalej stoi podstawa prawna / paragraf albo fraza
    # kończy się kropką po pełnym wyrazie (inaczej mogła przejść za pusty wiersz).
    if not kol[koniec]:
        dalej = next((k for k in kol[koniec:koniec + 8] if k and not W_GLOWKA.match(k)), "")
        ost = czesci[-1].rstrip()
        if not W_STOP.match(dalej):
            if not (ost.endswith((".", ")", '."', '.”')) and not W_SKROT.search(ost)):
                return None, "fraza-niepewny-koniec"
    if any(re.search(r"\S\s{3,}\S", c) for c in czesci):
        return None, "fraza-z-wielu-szpalt"
    czesci = [re.sub("[\x00-\x08\x0b-\x1f\x7f\xad]", "", mapuj_c1(c)) for c in czesci]
    t = mapuj_lacinke(zlacz(czesci).rstrip(" .").strip())
    if W_SLAD_OBCY.search(t):
        return None, "fraza-z-obcym-tekstem"
    if W_URWANE.search(t):
        return None, "fraza-urwana"
    slowa = t.split()
    if len(t) < 8 or len(slowa) < 2 or len(t) > 700:
        return None, "fraza-zbyt-krotka-albo-dluga"
    lit = sum(1 for s in slowa if len(LITERA.findall(s)) >= max(1, len(s) // 2))
    if lit / len(slowa) < 0.75:
        return None, "fraza-nieliterowa"
    if re.search(r"\s{2,}|[|_\[\]{}<>=]", t):
        return None, "fraza-z-sladami-tabeli"
    return t, None


def naglowki(tresc, poz):
    """Wszystkie nagłówki pozycji poz: lista (przedmiot albo None, powód, nr wiersza)."""
    wiersze = tresc.split("\n")
    znaczniki = {poz, poz + ".", "Poz. " + poz, "Poz. " + poz + ".", "Poz." + poz}
    wyniki = []
    for i, w in enumerate(wiersze):
        for c, k in kawalki(w):
            if k not in znaczniki:
                continue
            gr0 = rynna(wiersze[max(0, i - 40):i + 60])
            for gr in dict.fromkeys([gr0, None]):
                lewa = gr is None or c < gr
                # wiersz pusty tylko w tej szpalcie (druga ma tekst) nie jest odstępem
                kol = [sz for x in wiersze[i:i + 60]
                       for sz in [szpalta(x, lewa, gr)] if sz or not x.strip()][:40]
                # tytuł aktu w ciągu 6 wierszy od znacznika (albo w tym samym kawałku)
                t0 = None
                for j in range(0, 7):
                    if j < len(kol) and W_TYTUL.match(kol[j].replace(k, "", 1).strip()
                                                      if j == 0 else kol[j]):
                        t0 = j
                        break
                if t0 is not None:
                    break
            if t0 is None:
                continue
            if t0 == 0:
                kol[0] = kol[0].replace(k, "", 1).strip()
            przedm, powod = temat_od(kol, t0)
            wyniki.append((przedm, powod, i + 1))
    return wyniki


def przedmiot_pozycji(tresc, poz):
    wyn = naglowki(tresc, poz)
    if not wyn:
        return None, "brak-naglowka-pozycji-w-tresci"
    dobre = {p for p, _, _ in wyn if p}
    if len(dobre) == 1:
        return dobre.pop(), None
    if len(dobre) > 1:
        return None, "rozbiezne-naglowki-pozycji:" + str(len(dobre))
    return None, wyn[0][1]


W_POZ = re.compile(r"_(?:\d+-)?(\d+)\.txt$")


# --- przetwarzanie -------------------------------------------------------------------------
def wykaz(nazwa, katalog=WER):
    with open(os.path.join(katalog, nazwa), encoding="utf-8") as h:
        return [wi.rstrip("\n").split("\t") for wi in list(h)[1:] if wi.strip()]


def przetworz(zad):
    wzgl, rodzaje, wykonaj, start = zad
    sc = os.path.join(BIB, wzgl)
    w = {"wzgl": wzgl, "zmiany": [], "pominiete": [], "manifest": None, "przedmiot": None}
    if not os.path.isfile(sc):
        w["pominiete"].append(("brak-pliku", ""))
        return w
    if start - os.stat(sc).st_mtime < PROG_OBCY:
        w["pominiete"].append(("zmieniony-przez-innego-w-ostatnich-10-min", ""))
        return w
    with open(sc, encoding="utf-8") as h:
        t = h.read()
    p = t.find(ZN)
    if p < 0:
        w["pominiete"].append(("brak-wiersza-tresc", ""))
        return w
    glowa, tresc = t[:p].split("\n"), t[p + len(ZN):]
    if "dolar" in rodzaje:
        if "§" in tresc:
            w["pominiete"].append(("dolar-plik-ma-paragraf", ""))
        else:
            nt, n = dolary(tresc)
            if n:
                tresc = nt
                w["zmiany"].append(f"dolar-w-roli-paragrafu:{n}")
                zost = len(re.findall(r"(^|\s)\$\s?\d", nt, re.M))
                if zost:
                    w["pominiete"].append(("dolar-zostaly-kwoty-albo-smiec-ocr",
                                           f"{zost} trafien wzorca weryfikatora"))
            else:
                w["pominiete"].append(("dolar-brak-trafien", ""))
    if "przedmiot" in rodzaje:
        m = W_POZ.search(wzgl)
        ip = [i for i, wi in enumerate(glowa) if wi.startswith("Przedmiot:")]
        if not m:
            w["pominiete"].append(("przedmiot-brak-numeru-pozycji-w-nazwie", ""))
        elif not ip:
            w["pominiete"].append(("przedmiot-brak-pola", ""))
        else:
            nowy, powod = przedmiot_pozycji(tresc, m.group(1))
            stary = glowa[ip[0]][len("Przedmiot:"):].strip()
            if nowy:
                w["przedmiot"] = (stary, nowy)
                if nowy != stary:
                    glowa[ip[0]] = "Przedmiot: " + nowy
                    w["zmiany"].append("przedmiot-z-naglowka-pozycji")
            else:
                w["pominiete"].append(("przedmiot-" + powod, stary[:120]))
    for i, wi in enumerate(glowa):
        if W_C1.search(wi):
            glowa[i] = mapuj_c1(wi)
            w["zmiany"].append("sterujace-znaki-metryczki")
    if "1252" in rodzaje:
        for i, wi in enumerate(glowa):
            if W_1252.search(wi):
                o = odkoduj_1252(wi)
                if o:
                    glowa[i] = o
                    w["zmiany"].append("metryczka-1250-czytana-jako-1252")
                else:
                    w["pominiete"].append(("1252-odkodowanie-stratne", wi[:80]))
    nowy_t = "\n".join(glowa) + ZN + tresc
    if nowy_t == t:
        w["zmiany"] = []
        return w
    if tresc != t[p + len(ZN):] and "dolar" not in rodzaje:
        w["pominiete"].append(("blad-tresc-zmieniona-poza-dolarem", ""))
        w["zmiany"] = []
        return w
    w["zmiany"] = sorted(set(w["zmiany"]))
    if not wykonaj:
        return w
    cel = os.path.join(ZDJETE, wzgl)
    if os.path.exists(cel):
        w["pominiete"].append(("juz-w-zdjetych", ""))
        w["zmiany"] = []
        return w
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    shutil.copy2(sc, cel)
    tmp = os.path.join(TMP, wzgl.replace("/", "__"))
    with open(tmp, "w", encoding="utf-8") as h:
        h.write(nowy_t)
    os.replace(tmp, sc)
    w["manifest"] = "\t".join(["zmiana", wzgl, cel, "", "+".join(w["zmiany"])])
    return w


def poza_zakresem():
    zb = set()
    for c in wykaz("MANIFEST.tsv", CIECIE):
        if len(c) > 1:
            zb.add(c[1])
    for c in wykaz("WER4-P1-tekst-sasiada-watpliwy.tsv", CIECIE):
        zb.add(c[0])
    return zb


def c1_w_metryczce(sc):
    with open(sc, encoding="utf-8", errors="replace") as h:
        t = h.read(20000)
    p = t.find(ZN)
    return bool(W_C1.search(t[:p if p >= 0 else len(t)]))


def skan_c1():
    lista = []
    for kat, _, nazwy in os.walk(os.path.join(BIB, "akty")):
        for n in nazwy:
            lista.append(os.path.join(kat, n))
    with Pool(10) as pool:
        tr = pool.map(c1_w_metryczce, lista, chunksize=500)
    return {os.path.relpath(s, BIB) for s, x in zip(lista, tr) if x}


def main():
    wykonaj = "--wykonaj" in sys.argv
    start = time.time()
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(ZDJETE, exist_ok=True)
    wyklucz = poza_zakresem()
    zad = collections.defaultdict(set)
    for c in wykaz("WER3-przedmiot-spoza-naglowka.tsv"):
        zad[c[0]].add("przedmiot")
    for c in wykaz("WER3-dolar-bez-paragrafu.tsv"):
        if c[2] == "dolar-w-roli-paragrafu":
            zad[c[0]].add("dolar")
    for c in wykaz("WER3-sterujace-znaki-metryczki.tsv"):
        zad[c[0]].add("sterujace")
        if re.search(r"0x(a3|b3|b9|bf|ea|f1|153)\b", c[1]):
            zad[c[0]].add("1252")
    ze_skanu = skan_c1()
    for s in ze_skanu:
        zad[s].add("sterujace")
    liczby, pomin = collections.Counter(), collections.Counter()
    pominiete, manifest, przedmioty = [], [], []
    lista = []
    for z, r in sorted(zad.items()):
        if not z.startswith("akty/"):
            pomin["poza-galezia-akty"] += 1
            pominiete.append((z, "poza-galezia-akty", ""))
        elif z in wyklucz:
            pomin["w-zakresie-biegu-ciecia-dzu-mp"] += 1
            pominiete.append((z, "w-zakresie-biegu-ciecia-dzu-mp", ""))
        else:
            lista.append((z, frozenset(r), wykonaj, start))
    liczby["zadania"] = len(lista)
    liczby["c1-ze-skanu-calej-galezi"] = len(ze_skanu)
    # Manifest dopisywany wiersz po wierszu, zaraz po każdym ruchu — przerwany bieg zostawia
    # manifest zgodny z tym, co już zmieniono.
    hm = None
    if wykonaj:
        nowy = not os.path.exists(MANIFEST)
        hm = open(MANIFEST, "a", encoding="utf-8")
        if nowy:
            hm.write("rodzaj\tsciezka\tsciezka_w_zdjetych\tnowa_sciezka\tpowod\n")
            hm.flush()

    def do_manifestu(wiersz):
        manifest.append(wiersz)
        if hm:
            hm.write(wiersz + "\n")
            hm.flush()
            os.fsync(hm.fileno())

    with Pool(10) as pool:
        for w in pool.imap_unordered(przetworz, lista, chunksize=8):
            for z in w["zmiany"]:
                liczby[z.split(":")[0]] += 1
            if w["zmiany"]:
                liczby["pliki-zmienione"] += 1
            for k, o in w["pominiete"]:
                pomin[k.split(":")[0]] += 1
                pominiete.append((w["wzgl"], k, o))
            if w["przedmiot"]:
                przedmioty.append((w["wzgl"],) + w["przedmiot"])
            if w["manifest"]:
                do_manifestu(w["manifest"])
    # 4. tekst skonsolidowany UE
    sc = os.path.join(BIB, SKONS)
    if os.path.isfile(sc) and os.path.isfile(os.path.join(BIB, SKONS_WYDANIE)):
        if start - os.stat(sc).st_mtime < PROG_OBCY:
            pomin["zmieniony-przez-innego-w-ostatnich-10-min"] += 1
            pominiete.append((SKONS, "zmieniony-przez-innego-w-ostatnich-10-min", ""))
        else:
            liczby["zdjety-tekst-skonsolidowany-ue"] += 1
            if wykonaj:
                cel = os.path.join(ZDJETE, SKONS)
                os.makedirs(os.path.dirname(cel), exist_ok=True)
                os.rename(sc, cel)
                do_manifestu("\t".join(["zdjecie", SKONS, cel, "",
                                         "tekst-skonsolidowany-nie-jest-wydaniem;wydanie="
                                         + SKONS_WYDANIE]))
    if hm:
        hm.close()
    przyr = "" if wykonaj else "-na-sucho"
    with open(os.path.join(ZDJETE, f"POMINIETE{przyr}.tsv"), "w", encoding="utf-8") as h:
        h.write("sciezka\tpowod\tstan\n")
        h.writelines("\t".join(x) + "\n" for x in sorted(pominiete))
    with open(os.path.join(ZDJETE, f"PRZEDMIOTY{przyr}.tsv"), "w", encoding="utf-8") as h:
        h.write("sciezka\tprzedmiot_byl\tprzedmiot_z_naglowka\n")
        h.writelines("\t".join(x) + "\n" for x in sorted(przedmioty))
    wynik = {"tryb": "wykonanie" if wykonaj else "na-sucho", "liczby": liczby,
             "pominiete": pomin, "manifest": len(manifest)}
    with open(os.path.join(ZDJETE, f"WYNIK{przyr}.json"), "w", encoding="utf-8") as h:
        json.dump(wynik, h, ensure_ascii=False, indent=1)
    print(json.dumps(wynik, ensure_ascii=False, indent=1))


# --- pętla poprawkowa 2 --------------------------------------------------------------------
ZDJETE_P2 = os.path.join(ZDJETE, "petla-2")
DOLAR_P2 = [
    # „$” przed numerem jednostki po początku wiersza, spacji, nawiasie albo cudzysłowie
    re.compile(r"(?<![^\s(„\"”])\$(?= ?(?:\d{1,3}[a-z]?|[Il1i]\.)(?!\d)(?![.,]\d))"),
    # „$” sklejone z przyimkiem: „w$ 1”, „w$24i”, „z$ 3”
    re.compile(r"(?<=\b[wz])\$(?= ?\d)"),
    # „§” odczytany jako dwa znaki: „wS$2:”, „w$S 4ust.”, „8$ 1.”, „S$ 24a.” na początku wiersza
    re.compile(r"(?<=\bw)S\$(?=\d)"),
    re.compile(r"(?<=\bw)\$S(?= \d)"),
    re.compile(r"(?m)^[S85]\$(?= \d)"),
    # samotne „$.” w wierszu w miejscu paragrafu
    re.compile(r"(?m)^\$(?=\.[ \t]*$)"),
]
# Pomorskie 2003 poz. 9: „… z dnia 06 grudnia 2002 r. w spra-” kończy lewą szpaltę, dalszy ciąg
# („wie okrelenia wysokoci stawek podatku od rodków transportowych na obszarze gminy Nowa Wie
# Lęborska na 2003 rok.”) stoi u góry prawej szpalty tej samej strony.
PRZEDMIOT_DOKONCZONY = {
    "akty/dzienniki-urzedowe-wojewodztw/pomorskie/2003/DzUrzWoj-pomorskie_2003_1-9.txt":
        "zmiany Uchwały nr III/13/2002 Rady Gminy Nowa Wieś Lęborska z dnia 06 grudnia 2002 r. "
        "w sprawie określenia wysokości stawek podatku od środków transportowych na obszarze "
        "gminy Nowa Wieś Lęborska na 2003 rok",
}


def dolary_p2(tresc):
    trafienia = []
    for r in DOLAR_P2:
        trafienia += [(m.start(), m.end()) for m in r.finditer(tresc)]
    trafienia.sort()
    out, last, konteksty = [], 0, []
    for a, b in trafienia:
        if a < last:
            continue
        out.append(tresc[last:a])
        out.append("§")
        konteksty.append(tresc[max(0, a - 20):b + 12].replace("\n", "⏎"))
        last = b
    out.append(tresc[last:])
    return "".join(out), konteksty


def _slowa(s):
    return {w for w in re.findall(r"[^\W_]+", mapuj_c1(s).lower()) if len(w) >= 3}


def przetworz_p2(zad):
    wzgl, dolar, przedmiot, byl, wykonaj, start = zad
    sc = os.path.join(BIB, wzgl)
    w = {"wzgl": wzgl, "zmiany": [], "pominiete": [], "manifest": None, "przedmiot": None,
         "dolary": None}
    if not os.path.isfile(sc):
        w["pominiete"].append(("brak-pliku", ""))
        return w
    if start - os.stat(sc).st_mtime < PROG_OBCY:
        w["pominiete"].append(("zmieniony-przez-innego-w-ostatnich-10-min", ""))
        return w
    with open(sc, encoding="utf-8") as h:
        t = h.read()
    p = t.find(ZN)
    if p < 0:
        w["pominiete"].append(("brak-wiersza-tresc", ""))
        return w
    glowa, tresc = t[:p].split("\n"), t[p + len(ZN):]
    if dolar:
        if "§" in tresc:
            w["pominiete"].append(("dolar-plik-ma-paragraf", ""))
        else:
            nt, kont = dolary_p2(tresc)
            zost = [tresc[max(0, m.start() - 15):m.end() + 10].replace("\n", "⏎")
                    for m in re.finditer(r"\$", nt)]
            w["dolary"] = (len(kont), " | ".join(kont), len(zost), " | ".join(zost))
            if kont:
                tresc = nt
                w["zmiany"].append(f"dolar-w-roli-paragrafu:{len(kont)}")
            else:
                w["pominiete"].append(("dolar-brak-trafien", " | ".join(zost)[:300]))
    if przedmiot:
        ip = [i for i, wi in enumerate(glowa) if wi.startswith("Przedmiot:")]
        if not ip:
            w["pominiete"].append(("przedmiot-brak-pola", ""))
        else:
            stary = glowa[ip[0]][len("Przedmiot:"):].strip()
            brak = _slowa(przedmiot) - _slowa(tresc)
            if not (byl and stary.startswith(byl)) and stary != przedmiot:
                w["pominiete"].append(("przedmiot-pole-zmienione-od-weryfikacji", stary[:120]))
            elif len(brak) > max(1, len(_slowa(przedmiot)) // 10):
                w["pominiete"].append(("przedmiot-fraza-niezgodna-z-trescia",
                                       " ".join(sorted(brak))[:200]))
            else:
                w["przedmiot"] = (stary, przedmiot)
                if stary != przedmiot:
                    glowa[ip[0]] = "Przedmiot: " + przedmiot
                    w["zmiany"].append("przedmiot-z-naglowka-pozycji")
    nowy_t = "\n".join(glowa) + ZN + tresc
    if nowy_t == t:
        w["zmiany"] = []
        return w
    if (tresc != t[p + len(ZN):] and not dolar) or ("\n".join(glowa) != t[:p] and not przedmiot):
        w["pominiete"].append(("blad-zmiana-poza-zakresem", ""))
        w["zmiany"] = []
        return w
    w["zmiany"] = sorted(set(w["zmiany"]))
    if not wykonaj:
        return w
    cel = os.path.join(ZDJETE_P2, wzgl)
    if os.path.exists(cel):
        w["pominiete"].append(("juz-w-zdjetych-petli-2", ""))
        w["zmiany"] = []
        return w
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    shutil.copy2(sc, cel)
    tmp = os.path.join(TMP, "p2__" + wzgl.replace("/", "__"))
    with open(tmp, "w", encoding="utf-8") as h:
        h.write(nowy_t)
    os.replace(tmp, sc)
    w["manifest"] = "\t".join(["zmiana", wzgl, cel, "", "petla-2:" + "+".join(w["zmiany"])])
    return w


def poza_zakresem_p2():
    """Pliki biegu cięcia Dz.U./M.P. w chwili biegu: manifest (bez wiersza nagłówka — plik
    go nie ma) i wykaz WER4-P1."""
    zb = set()
    with open(os.path.join(CIECIE, "MANIFEST.tsv"), encoding="utf-8") as h:
        for wi in h:
            c = wi.rstrip("\n").split("\t")
            if len(c) > 1 and c[0] != "rodzaj":
                zb.add(c[1])
    p = os.path.join(CIECIE, "WER4-P1-tekst-sasiada-watpliwy.tsv")
    if os.path.exists(p):
        for c in wykaz("WER4-P1-tekst-sasiada-watpliwy.tsv", CIECIE):
            zb.add(c[0])
    return zb


def dolar_poza_wykazem(sc):
    try:
        with open(sc, encoding="utf-8") as h:
            t = h.read()
    except (OSError, UnicodeDecodeError):
        return None
    p = t.find(ZN)
    tr = t[p:] if p >= 0 else ""
    if "$" not in tr or "§" in tr:
        return None
    _, kont = dolary_p2(tr)
    return (sc, kont) if kont else None


def main_p2():
    wykonaj = "--wykonaj" in sys.argv
    start = time.time()
    os.makedirs(TMP, exist_ok=True)
    wyklucz = poza_zakresem_p2()
    zad = {}
    dol_wer = wykaz("WER-dolar-w-roli-paragrafu.tsv", ZDJETE)
    prz_wer = wykaz("WER-przedmiot-pominiecie-nieuzasadnione.tsv", ZDJETE)
    liczby, pomin = collections.Counter(), collections.Counter()
    pominiete, manifest, przedmioty, dolary_w = [], [], [], []
    for c in dol_wer:
        if c[4] == "tak":
            pomin["w-zakresie-biegu-ciecia-dzu-mp"] += 1
            pominiete.append((c[0], "w-zakresie-biegu-ciecia-dzu-mp", "kolumna wykazu = tak"))
            continue
        zad.setdefault(c[0], [False, None, None])[0] = True
    for c in prz_wer:
        zad.setdefault(c[0], [False, None, None])[1:] = [
            PRZEDMIOT_DOKONCZONY.get(c[0], c[3]), c[2]]
    lista = []
    for z, (d, pr, byl) in sorted(zad.items()):
        if not z.startswith("akty/"):
            pomin["poza-galezia-akty"] += 1
            pominiete.append((z, "poza-galezia-akty", ""))
        elif z in wyklucz:
            pomin["w-zakresie-biegu-ciecia-dzu-mp"] += 1
            pominiete.append((z, "w-zakresie-biegu-ciecia-dzu-mp", "manifest/WER4 biegu ciecia"))
        else:
            lista.append((z, d, pr, byl, wykonaj, start))
    liczby["zadania"] = len(lista)
    hm = None
    if wykonaj:
        hm = open(MANIFEST, "a", encoding="utf-8")

    def do_manifestu(wiersz):
        manifest.append(wiersz)
        if hm:
            hm.write(wiersz + "\n")
            hm.flush()
            os.fsync(hm.fileno())

    with Pool(10) as pool:
        for w in pool.imap_unordered(przetworz_p2, lista, chunksize=4):
            for z in w["zmiany"]:
                k, _, n = z.partition(":")
                liczby[k] += 1
                if n:
                    liczby["dolar-zamian"] += int(n)
            if w["zmiany"]:
                liczby["pliki-zmienione"] += 1
            for k, o in w["pominiete"]:
                pomin[k] += 1
                pominiete.append((w["wzgl"], k, o))
            if w["przedmiot"]:
                przedmioty.append((w["wzgl"],) + w["przedmiot"])
            if w["dolary"]:
                dolary_w.append((w["wzgl"],) + tuple(str(x) for x in w["dolary"]))
            if w["manifest"]:
                do_manifestu(w["manifest"])
    if hm:
        hm.close()
    # pliki spoza wykazu — tylko do wglądu
    pliki = [os.path.join(k, n) for k, _, ns in os.walk(os.path.join(BIB, "akty")) for n in ns]
    with Pool(10) as pool:
        poza = [x for x in pool.map(dolar_poza_wykazem, pliki, chunksize=500) if x]
    w_wykazie = {c[0] for c in dol_wer}
    poza = [(os.path.relpath(s, BIB), k) for s, k in poza
            if os.path.relpath(s, BIB) not in w_wykazie]
    liczby["dolar-poza-wykazem-do-wgladu"] = len(poza)
    przyr = "" if wykonaj else "-na-sucho"
    with open(os.path.join(ZDJETE, f"POMINIETE-petla-2{przyr}.tsv"), "w", encoding="utf-8") as h:
        h.write("sciezka\tpowod\tstan\n")
        h.writelines("\t".join(x) + "\n" for x in sorted(pominiete))
    with open(os.path.join(ZDJETE, f"PRZEDMIOTY-petla-2{przyr}.tsv"), "w", encoding="utf-8") as h:
        h.write("sciezka\tprzedmiot_byl\tprzedmiot_z_naglowka\n")
        h.writelines("\t".join(x) + "\n" for x in sorted(przedmioty))
    with open(os.path.join(ZDJETE, f"DOLARY-petla-2{przyr}.tsv"), "w", encoding="utf-8") as h:
        h.write("sciezka\tzamian\tkonteksty_zamian\tzostalo_dolarow\tkonteksty_zostalych\n")
        h.writelines("\t".join(x) + "\n" for x in sorted(dolary_w))
    with open(os.path.join(ZDJETE, "DOLAR-poza-wykazem-petla-2.tsv"), "w", encoding="utf-8") as h:
        h.write("sciezka\ttrafien\tkonteksty\n")
        h.writelines(f"{s}\t{len(k)}\t{' | '.join(k)[:400]}\n" for s, k in sorted(poza))
    wynik = {"tryb": ("wykonanie" if wykonaj else "na-sucho") + "-petla-2", "liczby": liczby,
             "pominiete": pomin, "manifest": len(manifest)}
    with open(os.path.join(ZDJETE, f"WYNIK-petla-2{przyr}.json"), "w", encoding="utf-8") as h:
        json.dump(wynik, h, ensure_ascii=False, indent=1)
    print(json.dumps(wynik, ensure_ascii=False, indent=1))


# --- pętla poprawkowa 3 --------------------------------------------------------------------
ZDJETE_P3 = os.path.join(ZDJETE, "petla-3")
DOLAR_P3_DODATKOWE = [
    # „W$2:”, „W$ 3/”, „1W$ 16Regulaminu” — wielka litera przyimka, także sklejona z cyfrą
    re.compile(r"(?<=W)\$(?= ?\d)"),
    # „w S$ 1,” — „§” odczytany jako „S$” po przyimku ze spacją
    re.compile(r"(?<=\bw )S\$(?= \d)"),
    # „„5$ 1.” — „§” jako dwa znaki po cudzysłowie otwierającym przytoczenie
    re.compile(r"(?<=[„\"])[S85]\$(?= ?\d)"),
    # „5$1.” na początku wiersza (bez spacji przed numerem)
    re.compile(r"(?m)^[S85]\$(?=\d)"),
    # „w8$1”, „w8$ 1” — „§” jako „8$” po przyimku
    re.compile(r"(?<=\bw)8\$(?= ?\d)"),
    # „art. 105 $⏎1”, „zmienianym $⏎5” — numer jednostki w następnym wierszu
    re.compile(r"(?<= )\$(?=\n\d{1,3}\b)"),
    # „-$1. W” — po łączniku-śmieciu w zlanych szpaltach
    re.compile(r"(?<= -)\$(?=\d\. )"),
    # klasyfikacja budżetowa: „$ 4300.”, „$.0690.”, „w $ 2310-”, „$⏎952 Przychody”
    re.compile(r"(?m)^\$(?= \d{4}\. )"),
    re.compile(r"(?m)^\$(?=\.\d{4}\. )"),
    re.compile(r"(?<=\bw )\$(?= \d{4}-)"),
    re.compile(r"(?m)^\$(?=\n\d{3} [A-ZŁŚŻŹ])"),
    # „| $ :2. Rozporządzenie” — „§ 2.” z dwukropkiem-śmieciem
    re.compile(r"(?<=\| )\$(?= :\d\. [A-ZŁŚŻŹ])"),
    # „art, 59 $ I ustawy” — „I” w miejscu cyfry 1
    re.compile(r"(?<=\d )\$(?= I )"),
    # „Ł3i$ 4 rozporządzenia” — „i § 4”
    re.compile(r"(?<=3i)\$(?= \d )"),
    # samotne „$i” w wierszu (§ 1) i „$ 1.1. Ustala” na początku wiersza
    re.compile(r"(?m)^\$(?=i$)"),
    re.compile(r"(?m)^\$(?= 1\.1\. )"),
    # „1) $_2 otrzymuje” — podkreślnik-śmieć między znakiem a numerem
    re.compile(r"\$(?=_\d )"),
]
DOLAR_P3 = DOLAR_P2 + DOLAR_P3_DODATKOWE
# Frazy przechodzące przez szpalty: kawałki, z których każdy stoi dosłownie w treści.
PRZEDMIOT_PRZEZ_SZPALTY = {
    "akty/dzienniki-urzedowe-wojewodztw/pomorskie/2002/DzUrzWoj-pomorskie_2002_61-1407.txt":
        ["w sprawie utworzenia odrębnych obwodów głosowa-", "nia na terenie miasta Starogardu "
         "Gdańskiego w wybo-", "rach samorządowych na kadencję 2002-2006."],
    "akty/dzienniki-urzedowe-wojewodztw/pomorskie/2003/DzUrzWoj-pomorskie_2003_34-449.txt":
        ["w sprawie dokonania zmian w uchwale Nr XXI/155/2000 Rady Gminy w Ryjewie z dnia "
         "30 sierpnia 2000 r. w spra- wie wynagradzania nauczycieli, ustalenia regulaminu "
         "określającego wysokość oraz szczegółowe warunki przyznawania nauczycielom dodatków: "
         "motywacyjne-", "go, funkcyjnego i za warunki pracy oraz niektórych in- nych "
         "składników wynagrodzenia a także wysokości szczegółowych zasad przyznawania i "
         "wypłacania dodat- ku mieszkaniowego."],
}


def dolary_p3(tresc):
    trafienia = []
    for r in DOLAR_P3:
        trafienia += [(m.start(), m.end()) for m in r.finditer(tresc)]
    trafienia.sort()
    out, last, konteksty = [], 0, []
    for a, b in trafienia:
        if a < last:
            continue
        out.append(tresc[last:a])
        out.append("§")
        konteksty.append(tresc[max(0, a - 20):b + 12].replace("\n", "⏎"))
        last = b
    out.append(tresc[last:])
    return "".join(out), konteksty


def _scisnij(s):
    """Treść do porównania z frazą: znaki sterujące odczytane, przeniesienia złączone
    (także w wierszu zlanych szpalt: „korek- cyjnych”), białe znaki ściśnięte."""
    s = re.sub(r"(?<=[^\W\d_])-[ \t]*\n\s*(?=[^\W\d_])", "", s)
    s = re.sub(r"(?<=[^\W\d_])- (?=[a-ząćęłńóśźż])", "", s)
    return re.sub(r"\s+", " ", s)


def strumienie_szpalt(tresc):
    """Cały tekst i teksty poszczególnych szpalt każdej strony (granica z pionowego odstępu
    albo — gdy go nie wyznaczono — kolejne kolumny 50–89), ściśnięte jak w _scisnij."""
    tresc = mapuj_c1(tresc)
    out = [_scisnij(tresc)]
    for st in re.split(r"\n(?=\s*Dziennik Urzędowy)", tresc):
        w = st.split("\n")
        for gr in {rynna(w)} | set(range(50, 90, 3)):
            if gr is None:
                continue
            for lewa in (True, False):
                out.append(zlacz([szpalta(x, lewa, gr) for x in w]))
    return out


def przetworz_p3(zad):
    wzgl, dolar, przedmiot, byl, wykonaj, start = zad
    sc = os.path.join(BIB, wzgl)
    w = {"wzgl": wzgl, "zmiany": [], "pominiete": [], "manifest": None, "przedmiot": None,
         "dolary": None}
    if not os.path.isfile(sc):
        w["pominiete"].append(("brak-pliku", ""))
        return w
    if start - os.stat(sc).st_mtime < PROG_OBCY:
        w["pominiete"].append(("zmieniony-przez-innego-w-ostatnich-10-min", ""))
        return w
    with open(sc, encoding="utf-8") as h:
        t = h.read()
    p = t.find(ZN)
    if p < 0:
        w["pominiete"].append(("brak-wiersza-tresc", ""))
        return w
    glowa, tresc = t[:p].split("\n"), t[p + len(ZN):]
    if dolar:
        if "§" in tresc:
            w["pominiete"].append(("dolar-plik-ma-paragraf", ""))
        else:
            nt, kont = dolary_p3(tresc)
            zost = [nt[max(0, m.start() - 15):m.end() + 10].replace("\n", "⏎")
                    for m in re.finditer(r"\$", nt)]
            w["dolary"] = (len(kont), " | ".join(kont), len(zost), " | ".join(zost))
            if kont:
                tresc = nt
                w["zmiany"].append(f"dolar-w-roli-paragrafu:{len(kont)}")
            else:
                w["pominiete"].append(("dolar-brak-trafien", " | ".join(zost)[:300]))
    if przedmiot:
        ip = [i for i, wi in enumerate(glowa) if wi.startswith("Przedmiot:")]
        if not ip:
            w["pominiete"].append(("przedmiot-brak-pola", ""))
        else:
            stary = glowa[ip[0]][len("Przedmiot:"):].strip()
            if wzgl in PRZEDMIOT_PRZEZ_SZPALTY:
                strum = strumienie_szpalt(tresc)
                brak = [k for k in PRZEDMIOT_PRZEZ_SZPALTY[wzgl]
                        if not any(_scisnij(k).rstrip("-") in s for s in strum)]
                zlozona = _scisnij(zlacz(PRZEDMIOT_PRZEZ_SZPALTY[wzgl]))
                zlozona = re.sub(r"^w sprawie ", "", zlozona).rstrip(".")
                if zlozona != przedmiot:
                    brak.append("kawalki-nie-daja-frazy-wykazu: " + zlozona[:120])
            else:
                brak = [] if any(przedmiot in s for s in strumienie_szpalt(tresc)) else [
                    "fraza-nie-stoi-w-tresci-ani-w-szpalcie"]
            if stary != byl and stary != przedmiot:
                w["pominiete"].append(("przedmiot-pole-zmienione-od-weryfikacji", stary[:120]))
            elif brak:
                w["pominiete"].append(("przedmiot-fraza-niezgodna-z-trescia",
                                       " | ".join(brak)[:300]))
            else:
                w["przedmiot"] = (stary, przedmiot)
                if stary != przedmiot:
                    glowa[ip[0]] = "Przedmiot: " + przedmiot
                    w["zmiany"].append("przedmiot-z-naglowka-pozycji")
    nowy_t = "\n".join(glowa) + ZN + tresc
    if nowy_t == t:
        w["zmiany"] = []
        return w
    if (tresc != t[p + len(ZN):] and not dolar) or ("\n".join(glowa) != t[:p] and not przedmiot):
        w["pominiete"].append(("blad-zmiana-poza-zakresem", ""))
        w["zmiany"] = []
        return w
    w["zmiany"] = sorted(set(w["zmiany"]))
    if not wykonaj:
        return w
    cel = os.path.join(ZDJETE_P3, wzgl)
    if os.path.exists(cel):
        w["pominiete"].append(("juz-w-zdjetych-petli-3", ""))
        w["zmiany"] = []
        return w
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    shutil.copy2(sc, cel)
    tmp = os.path.join(TMP, "p3__" + wzgl.replace("/", "__"))
    with open(tmp, "w", encoding="utf-8") as h:
        h.write(nowy_t)
    os.replace(tmp, sc)
    w["manifest"] = "\t".join(["zmiana", wzgl, cel, "", "petla-3:" + "+".join(w["zmiany"])])
    return w


def main_p3():
    wykonaj = "--wykonaj" in sys.argv
    start = time.time()
    os.makedirs(TMP, exist_ok=True)
    wyklucz = poza_zakresem_p2()
    zad = {}
    dol_wer = wykaz("WER-petla-3-dolar-w-roli-paragrafu.tsv", ZDJETE)
    prz_wer = wykaz("WER-petla-3-przedmiot-pominiecie-nieuzasadnione.tsv", ZDJETE)
    liczby, pomin = collections.Counter(), collections.Counter()
    pominiete, manifest, przedmioty, dolary_w = [], [], [], []
    for c in dol_wer:
        if c[4] == "tak":
            pomin["w-zakresie-biegu-ciecia-dzu-mp"] += 1
            pominiete.append((c[0], "w-zakresie-biegu-ciecia-dzu-mp", "kolumna wykazu = tak"))
            continue
        zad.setdefault(c[0], [False, None, None])[0] = True
    for c in prz_wer:
        zad.setdefault(c[0], [False, None, None])[1:] = [c[3].strip().rstrip(".").strip(),
                                                         c[2].strip()]
    lista = []
    for z, (d, pr, byl) in sorted(zad.items()):
        if not z.startswith("akty/"):
            pomin["poza-galezia-akty"] += 1
            pominiete.append((z, "poza-galezia-akty", ""))
        elif z in wyklucz:
            pomin["w-zakresie-biegu-ciecia-dzu-mp"] += 1
            pominiete.append((z, "w-zakresie-biegu-ciecia-dzu-mp", "manifest/WER4 biegu ciecia"))
        else:
            lista.append((z, d, pr, byl, wykonaj, start))
    liczby["zadania"] = len(lista)
    hm = None
    if wykonaj:
        hm = open(MANIFEST, "a", encoding="utf-8")

    def do_manifestu(wiersz):
        manifest.append(wiersz)
        if hm:
            hm.write(wiersz + "\n")
            hm.flush()
            os.fsync(hm.fileno())

    with Pool(10) as pool:
        for w in pool.imap_unordered(przetworz_p3, lista, chunksize=4):
            for z in w["zmiany"]:
                k, _, n = z.partition(":")
                liczby[k] += 1
                if n:
                    liczby["dolar-zamian"] += int(n)
            if w["zmiany"]:
                liczby["pliki-zmienione"] += 1
            for k, o in w["pominiete"]:
                pomin[k] += 1
                pominiete.append((w["wzgl"], k, o))
            if w["przedmiot"]:
                przedmioty.append((w["wzgl"],) + w["przedmiot"])
            if w["dolary"]:
                dolary_w.append((w["wzgl"],) + tuple(str(x) for x in w["dolary"]))
                liczby["dolar-zostalo"] += w["dolary"][2]
            if w["manifest"]:
                do_manifestu(w["manifest"])
    if hm:
        hm.close()
    przyr = "" if wykonaj else "-na-sucho"
    with open(os.path.join(ZDJETE, f"POMINIETE-petla-3{przyr}.tsv"), "w", encoding="utf-8") as h:
        h.write("sciezka\tpowod\tstan\n")
        h.writelines("\t".join(x) + "\n" for x in sorted(pominiete))
    with open(os.path.join(ZDJETE, f"PRZEDMIOTY-petla-3{przyr}.tsv"), "w", encoding="utf-8") as h:
        h.write("sciezka\tprzedmiot_byl\tprzedmiot_z_naglowka\n")
        h.writelines("\t".join(x) + "\n" for x in sorted(przedmioty))
    with open(os.path.join(ZDJETE, f"DOLARY-petla-3{przyr}.tsv"), "w", encoding="utf-8") as h:
        h.write("sciezka\tzamian\tkonteksty_zamian\tzostalo_dolarow\tkonteksty_zostalych\n")
        h.writelines("\t".join(x) + "\n" for x in sorted(dolary_w))
    wynik = {"tryb": ("wykonanie" if wykonaj else "na-sucho") + "-petla-3", "liczby": liczby,
             "pominiete": pomin, "manifest": len(manifest)}
    with open(os.path.join(ZDJETE, f"WYNIK-petla-3{przyr}.json"), "w", encoding="utf-8") as h:
        json.dump(wynik, h, ensure_ascii=False, indent=1)
    print(json.dumps(wynik, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if "--petla-3" in sys.argv:
        main_p3()
    elif "--petla-2" in sys.argv:
        main_p2()
    else:
        main()
