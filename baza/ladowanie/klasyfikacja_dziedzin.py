#!/usr/bin/env python
"""PORZUCONE. Nie uruchamiac tego pliku.

Metoda opisana nizej - przypisywanie aktu do wlasnej dziedziny prawa regulami
dopasowanymi do tytulu - zostala zarzucona 16 wrzesnia 2026 r. Klasyfikacja
aktow pochodzi wylacznie od wydawcy: urzedowe hasla przedmiotowe ELI Sejmu
leza w ``wspolne.haslo_przedmiotowe``, a ich przypisanie do aktow w
``akty.akt_haslo`` (ladowarka: ``baza/ladowanie/hasla_wydawcy.py``). Wlasnego
podzialu na dziedziny nie wolno odtwarzac ani rozszerzac; zasada w
``dokumentacja/KLASYFIKACJA-AKTOW.md``. Wszystkie 40 999 przypisan tego biegu
zostalo wycofane, a kolumna ``akty.akt.drzewo_dziedzina_kod`` wyzerowana.

Plik zostaje wylacznie jako slad po biegach 64 i v2 - bez niego nie da sie
odczytac, ktora regula wpisala ktory rekord w rejestrach cofniecia
``naprawy.przypiecie_dziedzina_20260916``, ``naprawy.przypiecie_dziedzina_v2_20260916``,
``naprawy.wycofanie_dziedzina_20260916`` i ``naprawy.wycofanie_podzialu_wlasnego_20260916``.

Ponizszy opis dotyczy stanu sprzed porzucenia i zachowany jest bez zmian.

Przypisanie aktow prawnych do dziedzin prawa na podstawie przedmiotu tytulu.

Zasada naczelna
---------------
Lepiej zostawic akt nieprzypisany niz przypisac go blednie. Przypisanie zapada
wylacznie wtedy, gdy jest jednoznaczne: dokladnie jedna dziedzina pasuje do
przedmiotu aktu. Wszystko inne idzie do ``wspolne.kolejka_dziedzin``.

Wersja 2 zastapila regulowanie po calym tytule. Bieg 64 (wersja 1) mial na
probce 320 aktow 80 % trafnosci, bo wzorce lapaly nazwe organu, date i klauzule
koncowe ustaw wielotematycznych. Wersja 2 dopasowuje wzorce do samego przedmiotu
i odrzuca kazde dopasowanie konkurencyjne.

Jak powstaje przedmiot
----------------------
``przedmiot()`` zdejmuje z tytulu typ aktu, organ wydajacy, date i numer, potem
przedrostki wprowadzajace (``w sprawie``, ``o zmianie ustawy``, ``zmieniajace
rozporzadzenie``). ``glowny()`` obcina to, co juz nie opisuje glownego
przedmiotu: klauzule o dalszych zmienianych aktach (``oraz niektorych innych
ustaw``), odsylacze (``o ktorej mowa w art.``) i ogon powyzej 150 znakow.

Jak dziala regula
-----------------
Regula to trojka: kod dziedziny ze slownika ``wspolne.dziedzina``, nazwa reguly
i wzorzec. Sprawdzane sa wszystkie reguly naraz. Gdy pasuje wiecej niz jedna
dziedzina, akt trafia do kolejki jako dopasowanie konkurencyjne; kolejnosc regul
nie rozstrzyga niczego. Przed regulami dziala lista ``ODRZUCENIA`` dopasowywana
do calego tytulu - akty personalne, obwieszczenia o wolnych stanowiskach i
sprostowania zostaja bez dziedziny.

Uruchomienie
------------
    python3 baza/ladowanie/klasyfikacja_dziedzin.py policz
        liczy rozstrzygniecia bez zapisu

    python3 baza/ladowanie/klasyfikacja_dziedzin.py probka [ile] [ziarno]
        losuje przypisane akty i wypisuje je do ogledzin; nic nie zapisuje

    python3 baza/ladowanie/klasyfikacja_dziedzin.py wycofaj
        wycofuje z akty.akt.drzewo_dziedzina_kod przypisania, ktorych wersja 2
        nie potwierdza, oraz wszystkie pochodzace z dziedziczenia po akcie
        macierzystym; zapisuje je wczesniej do
        naprawy.wycofanie_dziedzina_20260916

    python3 baza/ladowanie/klasyfikacja_dziedzin.py zapisz
        wypelnia puste kolumny partiami po 2000, z rejestrem cofniecia
        naprawy.przypiecie_dziedzina_v2_20260916 i wpisem do dziennika biegow

    python3 baza/ladowanie/klasyfikacja_dziedzin.py kolejka
        wpisuje akty nierozstrzygniete do wspolne.kolejka_dziedzin
"""
import json
import random
import re
import sys
import unicodedata
from datetime import datetime, timezone

import psycopg

DSN = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
PARTIA = 2000
SKRYPT = "baza/ladowanie/klasyfikacja_dziedzin.py"
ETAP = "klasyfikacja-dziedzin-v2"
TABELA_ZAPISU = "naprawy.przypiecie_dziedzina_v2_20260916"
TABELA_WYCOFANIA = "naprawy.wycofanie_dziedzina_20260916"
TABELA_BIEGU_64 = "naprawy.przypiecie_dziedzina_20260916"


def bez_ogonkow(t):
    t = (t or "").replace("ł", "l").replace("Ł", "L")
    t = unicodedata.normalize("NFKD", t)
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t).strip().lower()

MIES = r"(?:stycznia|lutego|marca|kwietnia|maja|czerwca|lipca|sierpnia|wrzesnia|pazdziernika|listopada|grudnia|[IVXivx]{1,4})"
RE_DATA = re.compile(r"\bz dnia \d{1,2}\.? ?" + MIES + r"\.? ?\d{4}\s*(?:r\.?|roku)?", re.DOTALL)
RE_NUMER = re.compile(r"^[\s,.]*(?:nr|no)?[\s.]*(?:[A-Za-z]{0,3}[.\s-]*)?\d[\d.\s/-]*\d\b", re.IGNORECASE)
RE_POROZ = re.compile(r"^[\s,.]*(?:wydan\w+)?\s*w porozumieniu z.{0,300}?(?= o | w sprawie | w przedmiocie |$)")

PRZEDROSTKI = re.compile(
    r"^(?:"
    r"w sprawie|w przedmiocie|dotyczac\w+|co do|"
    r"o zmianie (?:ustawy|ustaw|rozporzadzenia|dekretu|uchwaly|zarzadzenia|konstytucji|niektorych ustaw)?|"
    r"zmieniajac\w+ (?:rozporzadzenie|zarzadzenie|ustawe|uchwale|dekret|obwieszczenie)|"
    r"o|"
    r"w"
    r")\b[\s,:-]*")

def przedmiot(tytul):
    """Tytul obciety do przedmiotu: bez typu aktu, organu, daty i numeru."""
    t = bez_ogonkow(tytul)
    for _ in range(4):
        m = RE_DATA.search(t)
        if not m or m.start() > 300:
            break
        t = t[m.end():].lstrip(" .,")
        t = RE_NUMER.sub("", t, count=1).lstrip(" .,")
        p = RE_POROZ.match(t)
        if p:
            t = t[p.end():].lstrip(" .,")
        # akt zmieniany podany z wlasna data - obetnij jeszcze raz
        nast = RE_DATA.search(t)
        if not (nast and nast.start() < 160 and re.match(r"^(?:o zmianie|zmieniajac|w sprawie zmiany)", t)):
            break
    # zdejmij lancuch przedrostkow wprowadzajacych przedmiot
    for _ in range(3):
        m = PRZEDROSTKI.match(t)
        if not m or m.end() == 0:
            break
        t = t[m.end():]
    return t.strip(" .,")


# Odrzucenia dopasowywane do calego tytulu (bez ogonkow).
ODRZUCENIA = [
    ("akt-personalny", r"\b(?:o |w sprawie )?(?:mianowani\w+|powolani\w+|odwolani\w+|zwolnieni\w+|nominacj\w+)\b.{0,60}\b(?:ambasador|ministr|czlonk|prezes|przewodnicz|sedzi|wojewod|dyrektor|komendant|szef|kierownik|urzedu na stanowisku|do skladu|w sklad)"),
    ("akt-personalny", r"\bo (?:mianowaniu|powolaniu|odwolaniu)\b"),
    ("tytul-naukowy", r"\bnadani\w+ tytulu (?:naukowego )?profesora\b"),
    ("wygasniecie-mandatu", r"\bwygasniecia mandatu\b"),
    ("stopien-wojskowy", r"\bnadaniu stopnia (?:generala|admirala|nadbrygadiera|general)"),
    ("wolne-stanowisko", r"\bwoln\w+ stanowisk\w+\b"),
    ("sprostowanie", r"\bsprostowani\w+ (?:bledu|bledow|omylki)\b"),
    ("zwolanie-izb", r"\bzwolani\w+ (?:sejmu|senatu|zgromadzenia narodowego)\b"),
    ("zaloba", r"\bogloszeniu zaloby\b|\bzalobie narodowej\b"),
    ("nekrolog", r"\bnekrolog"),
]
ODRZUCENIA_RX = [(n, re.compile(w)) for n, w in ODRZUCENIA]

# (kod dziedziny, nazwa reguly, wzorzec) - dopasowanie do PRZEDMIOTU aktu.
REGULY = [
    # ---------- ordery, odznaczenia, tytuly honorowe ----------
    ("ordery-i-odznaczenia", "odznaczenia-nadanie", r"^(?:zarzadzenie o |postanowieni\w+ o )?nadani\w+ (?:orderu|orderow|odznaczen|odznaczenia|odznaki|odznak|medalu|tytulu honorowego)\b|\bnadani\w+ .{0,40}?krzyza (?:zaslugi|walecznych|wojskowego)\b"),
    ("ordery-i-odznaczenia", "odznaczenia-ustanowienie", r"\bustanowieni\w+ (?:orderu|odznaki|medalu|krzyza|tytulu honorowego)\b"),
    ("ordery-i-odznaczenia", "odznaczenia-inne", r"^postanowieni\w+ o odznaczeniu\b|^pozbawieni\w+ odznaczenia\b|^odznaczeniach\b|^lista osob odznaczonych\b|\bo nadanie orderow i odznaczen\b"),
    ("ordery-i-odznaczenia", "odznaczenia-lista", r"^lista osob wyroznionych odznak"),
    ("ordery-i-odznaczenia", "odznaczenia-order-nazwany", r"\border(?:u|ze|ow)? (?:orla bialego|odrodzenia polski|virtuti militari|zaslugi rzeczypospolitej|krzyza wojskowego)\b"),
    ("ordery-i-odznaczenia", "odznaczenia-orderach", r"\borderach i odznaczeniach\b"),

    # ---------- umowy miedzynarodowe i ratyfikacje ----------
    ("umowy-miedzynarodowe", "ratyfikacja", r"\bratyfikacj\w+ (?:przez|umowy|konwencji|protokolu|traktatu|ukladu|porozumienia)\b|\bo ratyfikacji\b"),
    ("umowy-miedzynarodowe", "wymiana-dokumentow", r"\bwymian\w+ dokumentow ratyfikacyjnych\b"),
    ("umowy-miedzynarodowe", "zwiazanie-rp", r"^zwiazania rzeczypospolitej polskiej\b"),
    ("umowy-miedzynarodowe", "wypowiedzenie-umowy", r"\bwypowiedzeni\w+ (?:przez rzeczpospolita polska )?(?:umowy|konwencji|traktatu|ukladu|protokolu|porozumienia)\b"),
    ("umowy-miedzynarodowe", "moc-obowiazujaca", r"^mocy obowiazujacej\b"),
    ("umowy-miedzynarodowe", "umowa-miedzy", r"^(?:umowa|porozumienie|protokol|konwencja|traktat|uklad|konwencja)\b.{0,40}\bmiedzy (?:rzadem )?rzeczypospolitej polskiej\b|^umowa miedzy rzadem\b"),
    ("umowy-miedzynarodowe", "przystapienie-umowa", r"\bprzystapieni\w+ .{0,60}?do (?:\w+ ){0,3}(?:konwencji|umowy|protokolu|traktatu|ukladu|porozumienia|aktu)\b|\brozciagnieci\w+ .{0,60}?(?:konwencji|umowy|protokolu)\b|\buczestnictwa .{0,70}?w (?:\w+ ){0,3}(?:konwencji|umowie|protokole|ukladzie|akcie|porozumieniu)\b"),

    # ---------- ustroj administracji rzadowej ----------
    ("umowy-miedzynarodowe", "instrument-traktatowy", r"\b(?:konwencj\w+|umow\w+|protoko\w+|traktat\w*|uklad\w*|porozumieni\w+|akt\w*) .{0,90}?(?:sporzadzon\w+|podpisan\w+|przejrzan\w+|zawart\w+) w [a-z]"),
    ("ustroj-administracji-rzadowej", "zakres-dzialania-ministra", r"\b(?:szczegolowego )?zakresu dzialania (?:ministra|ministrow|wiceprezesa rady ministrow|przewodniczacego komitetu)\b"),
    ("ustroj-administracji-rzadowej", "utworzenie-komorki", r"^utworzeni\w+ (?:wydzialu|wydzialow|oddzialu|oddzialow|delegatury|delegatur|biura|departamentu)\b(?!.*\b(?:prokuratur\w+|sadzie|sadu|sadach|sadow|akademii|uczelni|uniwersytecie|politechnice|szkole)\b)"),
    ("ustroj-administracji-rzadowej", "statut-ministerstwa", r"\bnadania statutu\b(?! instytutowi| panstwowemu instytutowi| polskiej akademii| przedsiebiorstwu| uczelni| akademii| szkole| uniwersytetowi| politechnice| stowarzyszeniu| stowarzyszenia| fundacji| zwiazkowi)|\bstatutu ministerstwa\b"),
    ("ustroj-administracji-rzadowej", "dzialy-administracji", r"\bdzialach administracji rzadowej\b"),
    ("ustroj-administracji-rzadowej", "utworzenie-urzedu-centralnego", r"\b(?:utworzeni\w+|zniesieni\w+|przeksztalceni\w+) (?:ministerstwa|glownego urzedu|komitetu do spraw)\b"),
    ("ustroj-administracji-rzadowej", "rada-ministrow-ustroj", r"\borganizacji i trybu pracy rady ministrow\b|\bo radzie ministrow\b"),
    ("ustroj-administracji-rzadowej", "wojewoda-administracja", r"\bwojewodzie i administracji rzadowej w wojewodztwie\b|\bo terenowych organach administracji\b"),

    # ---------- statystyka i wskazniki urzedowe ----------
    ("statystyka-i-wskazniki", "wskaznik-cen", r"^wskaznik\w+ (?:cen|wzrostu cen|zmian cen)\b"),
    ("statystyka-i-wskazniki", "przecietne-wynagrodzenie", r"^przecietn\w+ (?:miesiecznego |miesieczne )?wynagrodzeni\w+\b|^przecietnej stopy\b"),
    ("statystyka-i-wskazniki", "statystyka-publiczna", r"\bstatystyce publicznej\b|\bo statystyce panstwowej\b|\bprogramu badan statystycznych\b"),
    ("statystyka-i-wskazniki", "wskaznik-inflacji", r"^(?:srednioroczn\w+|roczn\w+) wskaznik\w+ cen\b"),

    # ---------- kursy walut i stopy ----------
    ("kursy-walut-i-stopy", "kursy", r"^(?:kursow|kursu|sredniego kursu|tabeli kursow)\b.{0,30}\b(?:dewiz|walut|walutowych|pieniedzy zagranicznych|zlotego)\b|\bkursow sredni\w+ walut obcych\b"),
    ("kursy-walut-i-stopy", "stopy-cirr", r"\bstop procentowych\b.{0,40}\bcirr\b|\bstop cirr\b"),

    # ---------- stosunek panstwa do kosciolow ----------
    ("stosunek-panstwa-do-kosciolow", "stosunek-do-kosciola", r"\bstosunku panstwa do (?:kosciola|gminy|zwiazku)\b|\bstosunku panstwa do koscio"),
    ("stosunek-panstwa-do-kosciolow", "gwarancje-wyznaniowe", r"\bgwarancjach wolnosci sumienia i wyznania\b|\bo zwiazkach wyznaniowych\b"),
    ("stosunek-panstwa-do-kosciolow", "konkordat", r"^konkordat\b|\bpostanowien konkordatu\b|\bkonkordatu zawartego\b"),

    # ---------- przedsiebiorstwa panstwowe ----------
    ("przedsiebiorstwa-panstwowe", "utworzenie-pp", r"\b(?:utworzeni\w+|polaczeni\w+|podzial\w*|likwidacj\w+|zniesieni\w+|przeksztalceni\w+) przedsiebiorstw\w* panstwow\w*\b"),
    ("przedsiebiorstwa-panstwowe", "zarzad-przymusowy", r"\bustanowieni\w+ przymusowego zarzadu panstwowego\b|\bprzymusowym zarzadzie panstwowym\b"),
    ("przedsiebiorstwa-panstwowe", "nacjonalizacja", r"\bprzej(?:eciu|sciu) na wlasnosc panstwa przedsiebiorstw\w*\b|\bo nacjonalizacji\b"),
    ("przedsiebiorstwa-panstwowe", "pp-ustawa", r"\bo przedsiebiorstwach panstwowych\b|\bsamorzadzie zalogi przedsiebiorstwa panstwowego\b"),
    ("przedsiebiorstwa-panstwowe", "komercjalizacja", r"\bkomercjalizacji i (?:prywatyzacji|restrukturyzacji)\b|\bo prywatyzacji przedsiebiorstw\b"),

    # ---------- nauka i instytuty ----------
    ("nauka-i-instytuty", "statut-instytutu", r"\bnadania statutu (?:instytutowi|panstwowemu instytutowi|polskiej akademii)\b"),
    ("nauka-i-instytuty", "instytuty-badawcze", r"\binstytutach badawczych\b|\bo jednostkach badawczo-rozwojowych\b|\bo instytutach naukowo-badawczych\b"),
    ("nauka-i-instytuty", "pan", r"\bo polskiej akademii nauk\b|^polskiej akademii nauk\b|\bstatutu (?:organizacyjnego )?polskiej akademii nauk\b"),

    # ---------- kontrola konstytucyjnosci (orzeczenia TK w Dz.U.) ----------
    ("kontrola-konstytucyjnosci", "tk-sygn-k", r"^sygn\. akt (?:k|u|kp|p)\b"),
    ("skarga-konstytucyjna", "tk-sygn-sk", r"^sygn\. akt sk\b"),

    # ---------- srodowisko ----------
    ("srodowisko-i-przyroda", "rezerwat", r"\buznania za rezerwat przyrody\b|\bo rezerwacie przyrody\b|\brezerwatu przyrody\b"),
    ("srodowisko-i-przyroda", "natura2000", r"\bspecjalnego obszaru ochrony siedlisk\b|\bobszaru specjalnej ochrony ptakow\b"),
    ("srodowisko-i-przyroda", "park-narodowy", r"\bpark(?:u|owi|iem|ach)? narodow\w+\b|\bparku krajobrazowego\b|\bo parkach narodowych\b"),
    ("srodowisko-i-przyroda", "ochrona-srodowiska-ustawa", r"\bochronie srodowiska\b|\bprawo ochrony srodowiska\b|\bochrony srodowiska przed\b"),
    ("srodowisko-i-przyroda", "ochrona-przyrody", r"\bochronie przyrody\b|\bochronie gatunkowej\b"),
    ("srodowisko-i-przyroda", "odpady", r"\bo odpadach\b|\bodpadach (?:komunalnych|opakowaniowych|niebezpiecznych|wydobywczych)\b|\bzuzytym sprzecie elektrycznym\b|\bbateriach i akumulatorach\b"),
    ("srodowisko-i-przyroda", "prawo-wodne", r"\bprawo wodne\b|\bprawa wodnego\b"),
    ("srodowisko-i-przyroda", "geologiczne-gornicze", r"\bprawo geologiczne i gornicze\b|\bprawa geologicznego i gorniczego\b"),
    ("srodowisko-i-przyroda", "lasy", r"\bo lasach\b|\bo lasach panstwowych\b|\bprawo lowieckie\b|\bo ochronie gruntow rolnych i lesnych\b"),
    ("srodowisko-i-przyroda", "emisje", r"\bemisji gazow cieplarnianych\b|\bhandlu uprawnieniami do emisji\b"),

    # ---------- podatki ----------
    ("podatek-od-towarow-i-uslug", "vat", r"\bpodatku od towarow i uslug\b|\bpodatek od towarow i uslug\b"),
    ("podatki-dochodowe", "pit-cit", r"\bpodatku dochodowego? od osob (?:fizycznych|prawnych)\b|\bpodatku dochodowym od osob (?:fizycznych|prawnych)\b|\bzryczaltowanym podatku dochodowym\b|\bryczaltu od przychodow ewidencjonowanych\b"),
    ("akcyza-i-clo", "akcyza", r"\bpodatku akcyzowym\b|\bpodatku akcyzowego\b|\bpodatek akcyzowy\b"),
    ("akcyza-i-clo", "clo", r"\bprawo celne\b|\bprawa celnego\b|\bkodeks celny\b|\bkodeksu celnego\b|\btaryfy celnej\b|\bstawek celnych\b|\bwolnych obszarow celnych\b|\bo sluzbie celnej\b"),
    ("podatki-majatkowe", "spadki-darowizny", r"\bpodatku od spadkow i darowizn\b|\bpodatku od czynnosci cywilnoprawnych\b|\bo oplacie skarbowej\b"),
    ("podatki-i-oplaty-lokalne", "lokalne", r"\bpodatkach i oplatach lokalnych\b|\bpodatku rolnym\b|\bpodatku lesnym\b|\bpodatku od nieruchomosci\b|\bpodatku od srodkow transportowych\b"),
    ("gry-hazardowe", "hazard", r"\bgrach hazardowych\b|\bgrach i zakladach wzajemnych\b|\bo grach losowych\b|\bgier losowych\b"),
    ("ordynacja-i-postepowanie-podatkowe", "ordynacja", r"\bordynacj\w+ podatkow\w+\b|\bzaniechania (?:poboru|ustalania i poboru) podatku\b"),
    ("finanse-publiczne", "finanse", r"\bfinansach publicznych\b|\bpostepowaniu egzekucyjnym w administracji\b|\bo dochodach jednostek samorzadu terytorialnego\b|\bsubwencji ogolnej\b|\bregionalnych izbach obrachunkowych\b|\bo naruszenie dyscypliny finansow publicznych\b"),
    ("finanse-publiczne", "budzet", r"^budzet\w* panstwa\b|\bustawa budzetowa\b|\bo prowizorium budzetowym\b|\bprawo budzetowe\b|\bdysponowania rezerwa ogolna budzetu panstwa\b"),

    # ---------- praca i ubezpieczenia ----------
    ("stosunek-pracy", "kodeks-pracy", r"\bkodeks pracy\b|\bkodeksu pracy\b"),
    ("stosunek-pracy", "wynagradzanie", r"\bzasad wynagradzania pracownikow\b|\bwynagradzania pracownikow\b|\bminimalnym wynagrodzeniu za prace\b|\bnajnizszego wynagrodzenia za prace\b"),
    ("stosunek-pracy", "wynagrodzenie-organu", r"^(?:wysokosci )?wynagrodzenia (?:przewodniczacego|czlonkow|prezesa|wiceprzewodniczacego|dyrektora)\b"),
    ("stosunek-pracy", "place", r"\b(?:niepodwyzszania|podwyzszenia|wzrostu) plac\b"),
    ("stosunek-pracy", "stosunek-sluzbowy", r"\bstosunku sluzbowym\b|\bpragmatyce sluzbowej\b"),
    ("stosunek-pracy", "bhp", r"\bbezpieczenstwa i higieny pracy\b"),
    ("stosunek-pracy", "zwiazki-uklady", r"\bo zwiazkach zawodowych\b|\bukladach zbiorowych pracy\b|\bo rokowaniach zbiorowych\b|\bo rozwiazywaniu sporow zbiorowych\b"),
    ("stosunek-pracy", "sluzba-cywilna", r"\bo sluzbie cywilnej\b|\bo pracownikach urzedow panstwowych\b|\bo pracownikach samorzadowych\b"),
    ("stosunek-pracy", "inspekcja-pracy", r"\bpanstwowej inspekcji pracy\b"),
    ("stosunek-pracy", "zatrudnienie", r"\bpromocji zatrudnienia i instytucjach rynku pracy\b|\bo zatrudnieniu i przeciwdzialaniu bezrobociu\b"),
    ("emerytury-i-renty", "emerytury", r"\bemerytur i rent\b|\bemeryturach i rentach\b|\bzaopatrzeniu emerytalnym\b|\bemeryturach pomostowych\b|\bwaloryzacji emerytur i rent\b|\bswiadczeniach przedemerytalnych\b|\bfunduszach emerytalnych\b|\bemeryturach kapitalowych\b"),
    ("system-ubezpieczen-i-skladki", "zus", r"\bsystemie ubezpieczen spolecznych\b|^skladek na ubezpieczeni\w+\b|\bo skladkach na ubezpieczeni\w+\b|\bwysokosci skladek na ubezpieczeni\w+\b|\bpodstawy wymiaru skladek\b|\bzakladzie ubezpieczen spolecznych\b|\bswiadczeniach pienieznych z ubezpieczenia spolecznego\b"),
    ("system-ubezpieczen-i-skladki", "zdrowotne", r"\bubezpieczeniu zdrowotnym\b|\bswiadczeniach opieki zdrowotnej finansowanych\b|\bo powszechnym ubezpieczeniu zdrowotnym\b"),
    ("ubezpieczenie-rolnikow", "krus", r"\bo ubezpieczeniu spolecznym rolnikow\b|^ubezpieczeniu spolecznym rolnikow\b"),
    ("wypadki-przy-pracy", "wypadki", r"\bwypadkow przy pracy i chorob zawodowych\b|\bwypadkach przy pracy\b|\bchorob zawodowych\b"),
    ("zwolnienia-grupowe", "zwolnienia", r"\brozwiazywania z pracownikami stosunkow pracy z przyczyn\b|\bo zwolnieniach grupowych\b|\bszczegolnych zasadach rozwiazywania z pracownikami\b"),

    # ---------- kodeksy i procedury ----------
    ("postepowanie-cywilne-i-koszty", "kpc", r"\bkodeks postepowania cywilnego\b|\bkodeksu postepowania cywilnego\b|\bkosztach sadowych w sprawach cywilnych\b"),
    ("postepowanie-karne", "kpk", r"\bkodeks postepowania karnego\b|\bkodeksu postepowania karnego\b|\boplatach w sprawach karnych\b"),
    ("postepowanie-administracyjne", "kpa", r"\bkodeks postepowania administracyjnego\b|\bkodeksu postepowania administracyjnego\b|\bpostepowaniu przed sadami administracyjnymi\b|\bprawo o ustroju sadow administracyjnych\b"),
    ("karne-materialne", "kk", r"\bkodeks karny\b(?! skarbowy| wykonawczy)|\bkodeksu karnego\b(?! skarbowego| wykonawczego)"),
    ("karne-skarbowe", "kks", r"\bkodeks karny skarbowy\b|\bkodeksu karnego skarbowego\b"),
    ("wykonawcze-i-penitencjarne", "kkw", r"\bkodeks karny wykonawczy\b|\bkodeksu karnego wykonawczego\b|\bwykonywaniu kary pozbawienia wolnosci\b"),
    ("wykroczenia", "kw", r"\bkodeks wykroczen\b|\bkodeksu wykroczen\b|\bkodeks postepowania w sprawach o wykroczenia\b|\bpostepowania w sprawach o wykroczenia\b|\bw drodze mandatu karnego\b"),
    ("zobowiazania", "kc", r"\bkodeks cywilny\b|\bkodeksu cywilnego\b"),
    ("malzenskie", "krio", r"\bkodeks rodzinny i opiekunczy\b|\bkodeksu rodzinnego i opiekunczego\b"),
    ("spolki-i-rejestr", "ksh", r"\bkodeks spolek handlowych\b|\bkodeksu spolek handlowych\b|\bkodeks handlowy\b|\bkrajowym rejestrze sadowym\b"),
    ("spolki-i-rejestr", "dzialalnosc", r"\bswobodzie dzialalnosci gospodarczej\b|\bprawo przedsiebiorcow\b|\bo dzialalnosci gospodarczej\b|\bcentralnej ewidencji i informacji o dzialalnosci\b"),
    ("spolki-i-rejestr", "spoldzielnie-stow", r"\bprawo spoldzielcze\b|\bo spoldzielniach\b|\bprawo o stowarzyszeniach\b|\bo fundacjach\b|\bdzialalnosci pozytku publicznego\b"),
    ("sprawy-publiczne-i-wyborcze", "kodeks-wyborczy", r"\bkodeks wyborczy\b|\bkodeksu wyborczego\b|\bordynacj\w+ wyborcz\w+\b(?!.{0,40}\bizb\b)|\bwyborach do sejmu\b|\bwyborach prezydenta rzeczypospolitej\b|\bwyborach do parlamentu europejskiego\b|\bo referendum\b|\bo partiach politycznych\b|\bpanstwowej komisji wyborczej\b"),

    # ---------- administracja pozostala ----------
    ("samorzad-terytorialny", "samorzad", r"\bsamorzadzie (?:gminnym|powiatowym|wojewodztwa)\b|\bo samorzadzie terytorialnym\b|\bo ustroju miasta\b|\bzwiazku miedzygminnym\b"),
    ("samorzad-terytorialny", "granice-gmin", r"\b(?:utworzeni\w+|zniesieni\w+|zmiany|ustalenia) granic (?:gmin|gminy|powiatow|powiatu|miast|miasta|wojewodztw)\b|\bnadania statusu miasta\b|\bpodziale terytorialnym panstwa\b|\b(?:utworzeni\w+|zniesieni\w+) gminy\b"),
    ("samorzad-terytorialny", "wybory-lokalne", r"\bprzedterminowych wyborow (?:wojta|burmistrza|prezydenta miasta|rady)\b|\bwyborow do rad (?:gmin|powiatow)\b"),
    ("budownictwo-i-zagospodarowanie", "budowlane", r"\bprawo budowlane\b|\bplanowaniu i zagospodarowaniu przestrzennym\b|\bo wyrobach budowlanych\b|\bsamodzielnych funkcji technicznych w budownictwie\b"),
    ("nieruchomosci-i-geodezja", "geodezja", r"\bgospodarce nieruchomosciami\b|\bprawo geodezyjne i kartograficzne\b|\bewidencji gruntow i budynkow\b|\bscalania i wymiany gruntow\b|\bksztaltowaniu ustroju rolnego\b|\bnabywaniu nieruchomosci przez cudzoziemcow\b"),
    ("pomoc-spoleczna-i-swiadczenia", "pomoc", r"\bo pomocy spolecznej\b|^pomocy spolecznej\b|\bswiadczeniach rodzinnych\b|\bo swiadczeniu wychowawczym\b|\bdodatkach mieszkaniowych\b|\bfunduszu alimentacyjnym\b|\bwspieraniu rodziny i systemie pieczy zastepczej\b|\brehabilitacji zawodowej i spolecznej oraz zatrudnianiu osob niepelnosprawnych\b|\bo kombatantach\b"),
    ("oswiata-i-szkolnictwo", "oswiata", r"\bsystemie oswiaty\b|\bprawo oswiatowe\b|\bo szkolnictwie wyzszym\b|\bprawo o szkolnictwie wyzszym\b|\bkarta nauczyciela\b|\bkarty nauczyciela\b|\bo stopniach naukowych i tytule naukowym\b|\bpodstawy programowej\b|\begzaminu maturalnego\b"),
    ("drogi-i-transport", "transport", r"\bo drogach publicznych\b|\bo transporcie drogowym\b|\bprawo o ruchu drogowym\b|\bo kierujacych pojazdami\b|\bo transporcie kolejowym\b|\bprawo lotnicze\b|\bo zegludze srodladowej\b|\bpublicznym transporcie zbiorowym\b|\bo czasie pracy kierowcow\b|\bprawa o ruchu drogowym\b"),
    ("informacja-publiczna", "info", r"\bdostepie do informacji publicznej\b|\bponownym wykorzystywaniu informacji sektora publicznego\b|\bo petycjach\b"),

    # ---------- cywilne / gospodarcze pozostale ----------
    ("najem-i-ochrona-lokatorow", "najem", r"\bochronie praw lokatorow\b|\bo najmie lokali\b|\bspoldzielniach mieszkaniowych\b"),
    ("rzeczowe-i-ksiegi-wieczyste", "kw-hipoteka", r"\bksiegach wieczystych i hipotece\b|\bo wlasnosci lokali\b|\bo zastawie rejestrowym\b|\bo uzytkowaniu wieczystym\b|\bprzeksztalceniu prawa uzytkowania wieczystego\b"),
    ("papiery-wartosciowe", "papiery", r"\bprawo wekslowe\b|\bprawo czekowe\b|\bobrocie instrumentami finansowymi\b|\bofercie publicznej\b|\bfunduszach inwestycyjnych\b|\bo obligacjach\b|\bo listach zastawnych\b|\bnadzorze nad rynkiem kapitalowym\b"),
    ("ochrona-konsumentow", "konsument", r"\bprawach konsumenta\b|\bnieuczciwym praktykom rynkowym\b|\bkredycie konsumenckim\b|\bo timeshare\b"),
    ("prawo-medyczne", "medyczne", r"\bprawach pacjenta\b|\bo zawodzie lekarza\b(?! weterynarii)|\bo zawodach lekarza i lekarza dentysty\b|\bo dzialalnosci leczniczej\b|\bprawo farmaceutyczne\b|\bo izbach lekarskich\b|\bo zakladach opieki zdrowotnej\b|\bo produktach leczniczych\b|\bo publicznej sluzbie krwi\b|\bo zawodach pielegniarki i poloznej\b"),
    ("egzekucja", "komornicy", r"\bo komornikach sadowych\b|\bkosztach komorniczych\b"),
    ("upadlosc-i-restrukturyzacja", "upadlosc", r"\bprawo upadlosciowe\b|\bprawa upadlosciowego\b|\bprawo restrukturyzacyjne\b|\bpostepowaniu upadlosciowym\b"),
    ("zamowienia-publiczne", "zamowienia", r"\bzamowieniach publicznych\b|\bzamowien publicznych\b|\bpartnerstwie publiczno-prywatnym\b|\bo koncesji na roboty budowlane\b"),
    ("ochrona-konkurencji", "konkurencja", r"\bochronie konkurencji i konsumentow\b|\bzwalczaniu nieuczciwej konkurencji\b|\bo pomocy publicznej\b|\bprzeciwdzialaniu nadmiernym opoznieniom\b"),
    ("regulacja-rynkow", "rynki", r"\bprawo energetyczne\b|\bprawa energetycznego\b|\bprawo telekomunikacyjne\b|\bo radiofonii i telewizji\b|\bodnawialnych zrodlach energii\b|\bo efektywnosci energetycznej\b|\bprawo pocztowe\b|\bswiadczeniu uslug droga elektroniczna\b|\bo rynku mocy\b"),
    ("wlasnosc-intelektualna", "ip", r"\bprawie autorskim i prawach pokrewnych\b|\bwlasnosci przemyslowej\b|\bo znakach towarowych\b|\bo wynalazczosci\b|\bochronie baz danych\b|\bochronie prawnej odmian roslin\b"),
    ("gospodarka-komunalna-i-drogi", "komunalna", r"\bgospodarce komunalnej\b|\bzbiorowym zaopatrzeniu w wode\b|\butrzymaniu czystosci i porzadku w gminach\b|\bo autostradach platnych\b"),

    # ---------- karne pozostale ----------
    ("narkotyki-i-uzaleznienia", "narkotyki", r"\bprzeciwdzialaniu narkomanii\b|\bwychowaniu w trzezwosci i przeciwdzialaniu alkoholizmowi\b|\bsrodkow odurzajacych\b|\bsubstancji psychotropowych\b"),
    ("karne-materialne", "karne-inne", r"\bprzeciwdzialaniu praniu pieniedzy\b|\bodpowiedzialnosci podmiotow zbiorowych\b|\bo amnestii\b|\bo abolicji\b"),

    # ---------- ustrojowe ----------
    ("ustroj-sadow-i-organow", "ustroj", r"\bprawo o ustroju sadow powszechnych\b|\bo sadzie najwyzszym\b|\bo sadach wojskowych\b|\bkrajowej radzie sadownictwa\b|\bnajwyzszej izbie kontroli\b|\brzeczniku praw obywatelskich\b|\bnarodowym banku polskim\b|\bo prokuraturze\b|\binstytu(?:cie|towi|tem|t|tu) pamieci narodowej\b|\bo trybunale stanu\b|\bregulamin sejmu\b|\bwykonywaniu mandatu posla i senatora\b|\bo trybunale konstytucyjnym\b|\bregulamin wewnetrznego urzedowania sadow\b|\bustroju najwyzszego trybunalu administracyjnego\b"),

    # ---------- zawodowe ----------
    ("adwokaci-i-radcowie", "adwokaci", r"\bprawo o adwokaturze\b|\bo radcach prawnych\b|\bnieodplatnej pomocy prawnej\b"),
    ("sedziowie-i-prokuratorzy", "sedziowie", r"\bo lawnikach\b|\bodpowiedzialnosci dyscyplinarnej sedziow\b|\baplikacji (?:sedziowskiej|prokuratorskiej)\b|\bkrajowej szkole sadownictwa i prokuratury\b"),
    ("inne-samorzady-zawodowe", "samorzady-zaw", r"\bprawo o notariacie\b|\bo bieglych rewidentach\b|\bo rzecznikach patentowych\b|\bo izbach (?:architektow|inzynierow|gospodarczych|rolniczych|aptekarskich)\b|\bo izbach lekarskich\b|\bsamorzadach zawodowych architektow\b|\bo doradztwie podatkowym\b"),

    # ---------- rodzinne ----------
    ("alimenty", "alimenty", r"\bo alimentach\b|\bpomocy osobom uprawnionym do alimentow\b"),
    ("wladza-rodzicielska-i-opieka", "opieka", r"\bwladzy rodzicielskiej\b|\bo pieczy zastepczej\b|\bo przysposobieniu\b|\brzeczniku praw dziecka\b"),
    ("nieletni", "nieletni", r"\bpostepowaniu w sprawach nieletnich\b|\bwspieraniu i resocjalizacji nieletnich\b"),
    ("zdrowie-psychiczne", "psychiczne", r"\bochronie zdrowia psychicznego\b"),

    # ---------- miedzynarodowe pozostale ----------
    ("prawo-prywatne-miedzynarodowe", "ppm", r"\bprawo prywatne miedzynarodowe\b|\bprawa prywatnego miedzynarodowego\b"),
    ("ekpc", "ekpc", r"\bkonwencj\w+ o ochronie praw czlowieka i podstawowych wolnosci\b"),
]
REGULY_RX = [(k, n, re.compile(w)) for k, n, w in REGULY]


RE_DALSZE = re.compile(r"(?:\s+(?:oraz|a takze|i)|,)\s+(?:niektorych innych ustaw|ustawy|ustaw|rozporzadzenia|dekretu)\b|\bna podstawie (?:przepisow|ustawy|ustaw|art)\b|\bwydawanym na podstawie\b|\s+(?:oraz|i)\s+o\s+")


RE_ODSYL = re.compile(r"\bo ktor\w+ mowa\b|\bw zwiazku z art\b|\bw rozumieniu (?:ustawy|przepisow|art)\b|,\s*(?:ustawy|ustaw)\b|\bprzypadajacego od\b|,\s*o zmianie\b|\bwykladni art\b")


def glowny(przedm):
    """Pierwszy, glowny przedmiot tytulu - bez klauzul o zmianie dalszych aktow."""
    for rx in (RE_DALSZE, RE_ODSYL):
        m = rx.search(przedm)
        if m:
            przedm = przedm[:m.start()]
    return przedm[:150]


def klasyfikuj(przedm, pelny):
    """(kod, nazwa_reguly) albo (None, powod)."""
    for nazwa, rx in ODRZUCENIA_RX:
        if rx.search(pelny):
            return None, "odrzucenie:" + nazwa
    przedm = glowny(przedm)
    trafienia = []
    for kod, nazwa, rx in REGULY_RX:
        if rx.search(przedm):
            trafienia.append((kod, nazwa))
    kody = sorted({k for k, _ in trafienia})
    if not kody:
        return None, "brak-reguly"
    if len(kody) > 1:
        return None, "konkurencja:" + "+".join(kody)
    return kody[0], trafienia[0][1]


def sprawdz_slownik(cur):
    """Kazdy kod uzyty w regulach musi istniec w slowniku dziedzin."""
    cur.execute("SELECT kod FROM wspolne.dziedzina")
    znane = {k for (k,) in cur.fetchall()}
    obce = sorted({kod for kod, _, _ in REGULY} - znane)
    if obce:
        raise SystemExit("kody spoza slownika wspolne.dziedzina: " + ", ".join(obce))


def rozstrzygnij(tytul):
    return klasyfikuj(przedmiot(tytul), bez_ogonkow(tytul))


def czekaj_na_spokoj(cur):
    """Nad baza pracuja inne biegi - zglos, ile zapytan biegnie rownolegle."""
    cur.execute(
        """SELECT count(*) FROM pg_stat_activity
           WHERE datname = 'lex' AND state <> 'idle' AND pid <> pg_backend_pid()"""
    )
    (ile,) = cur.fetchone()
    if ile:
        print(f"uwaga: rownolegle biegi nad baza lex: {ile}", file=sys.stderr)


def wczytaj(cur, tylko_puste):
    warunek = "AND drzewo_dziedzina_kod IS NULL" if tylko_puste else ""
    cur.execute(
        f"SELECT id, tytul, drzewo_dziedzina_kod FROM akty.akt "
        f"WHERE tytul IS NOT NULL {warunek}"
    )
    return cur.fetchall()


def tryb_policz(cur):
    licz, powody = {}, {}
    for _aid, tytul, _obecna in wczytaj(cur, False):
        kod, powod = rozstrzygnij(tytul)
        if kod:
            licz[kod] = licz.get(kod, 0) + 1
        else:
            powody[powod.split(":")[0]] = powody.get(powod.split(":")[0], 0) + 1
    for kod, n in sorted(licz.items(), key=lambda x: -x[1]):
        print(f"{n:7d}  {kod}")
    print(f"przypisane razem: {sum(licz.values())}")
    for p, n in sorted(powody.items(), key=lambda x: -x[1]):
        print(f"{n:7d}  {p}")


def tryb_probka(cur, ile, ziarno):
    trafione = []
    for aid, tytul, _obecna in wczytaj(cur, False):
        kod, powod = rozstrzygnij(tytul)
        if kod:
            trafione.append((aid, kod, powod, przedmiot(tytul)))
    random.seed(ziarno)
    probka = random.sample(trafione, min(ile, len(trafione)))
    probka.sort(key=lambda x: (x[1], x[2]))
    for i, (aid, kod, powod, przedm) in enumerate(probka, 1):
        print(f"{i:4d}\t{aid}\t{kod}\t{powod}\t{przedm[:110]}")
    print(f"# probka {len(probka)} z {len(trafione)} przypisanych", file=sys.stderr)


def tryb_wycofaj(cur, con):
    """Usuwa przypisania niepewne. Wyjatek od zakazu nadpisywania: kasujemy wpis
    bledny, nie zastepujemy go innym - kolumna wraca do NULL."""
    czekaj_na_spokoj(cur)
    cur.execute(f"SELECT akt_id, wzorzec FROM {TABELA_BIEGU_64}")
    znane = {a: ("bieg-64", w) for a, w in cur.fetchall()}
    cur.execute(
        "SELECT to_regclass(%s) IS NOT NULL", (TABELA_ZAPISU,)
    )
    if cur.fetchone()[0]:
        cur.execute(f"SELECT akt_id, regula FROM {TABELA_ZAPISU}")
        znane.update({a: ("bieg-v2", r) for a, r in cur.fetchall()})

    do_wycofania = []
    for aid, tytul, obecna in wczytaj(cur, False):
        if obecna is None:
            continue
        kod, _powod = rozstrzygnij(tytul)
        zrodlo, wzorzec = znane.get(aid, ("dziedziczenie-drzewo_aktow", None))
        if zrodlo == "dziedziczenie-drzewo_aktow":
            do_wycofania.append((aid, obecna, zrodlo, wzorzec, "dziedziczenie po akcie macierzystym"))
        elif kod is None:
            do_wycofania.append((aid, obecna, zrodlo, wzorzec, "wersja 2 nie rozstrzyga jednoznacznie"))
        elif kod != obecna:
            do_wycofania.append((aid, obecna, zrodlo, wzorzec, f"wersja 2 wskazuje {kod}"))

    zdjeto = 0
    for i in range(0, len(do_wycofania), PARTIA):
        with con.transaction():
            for aid, obecna, zrodlo, wzorzec, powod in do_wycofania[i : i + PARTIA]:
                cur.execute(
                    f"""INSERT INTO {TABELA_WYCOFANIA}
                        (akt_id, dziedzina_kod, zrodlo, wzorzec, powod_wycofania)
                        VALUES (%s,%s,%s,%s,%s) ON CONFLICT (akt_id) DO NOTHING""",
                    (aid, obecna, zrodlo, wzorzec, powod),
                )
                cur.execute(
                    "UPDATE akty.akt SET drzewo_dziedzina_kod = NULL "
                    "WHERE id = %s AND drzewo_dziedzina_kod = %s",
                    (aid, obecna),
                )
                zdjeto += cur.rowcount
        con.commit()
        print(f"  wycofano lacznie {zdjeto}", file=sys.stderr)
    print(f"wycofano: {zdjeto}; rejestr: {TABELA_WYCOFANIA}")


def tryb_zapisz(cur, con):
    start = datetime.now(timezone.utc)
    czekaj_na_spokoj(cur)
    cur.execute(
        f"""CREATE TABLE IF NOT EXISTS {TABELA_ZAPISU} (
                akt_id bigint PRIMARY KEY,
                dziedzina_kod text NOT NULL,
                regula text NOT NULL,
                wartosc_przed text,
                wpisano timestamptz NOT NULL DEFAULT now())"""
    )
    con.commit()

    wiersze = wczytaj(cur, True)
    do_zapisu = []
    for aid, tytul, _obecna in wiersze:
        kod, powod = rozstrzygnij(tytul)
        if kod:
            do_zapisu.append((aid, kod, powod))

    zapisano, licz = 0, {}
    for i in range(0, len(do_zapisu), PARTIA):
        with con.transaction():
            for aid, kod, regula in do_zapisu[i : i + PARTIA]:
                # Warunek IS NULL powtorzony w UPDATE: zapis nie nadpisze wartosci
                # wpisanej przez inny bieg miedzy odczytem a zapisem.
                cur.execute(
                    "UPDATE akty.akt SET drzewo_dziedzina_kod = %s "
                    "WHERE id = %s AND drzewo_dziedzina_kod IS NULL",
                    (kod, aid),
                )
                if cur.rowcount == 1:
                    cur.execute(
                        f"""INSERT INTO {TABELA_ZAPISU}
                            (akt_id, dziedzina_kod, regula, wartosc_przed)
                            VALUES (%s,%s,%s,NULL) ON CONFLICT (akt_id) DO NOTHING""",
                        (aid, kod, regula),
                    )
                    zapisano += 1
                    licz[kod] = licz.get(kod, 0) + 1
        con.commit()
        print(f"  partia {i // PARTIA + 1}: zapisano lacznie {zapisano}", file=sys.stderr)

    cur.execute(
        """INSERT INTO wspolne.dziennik_biegow
           (etap, skrypt, start, koniec, wejscie, wyjscie, odrzucone, metryka, wynik)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'ok')""",
        (ETAP, SKRYPT, start, datetime.now(timezone.utc), len(wiersze), zapisano,
         len(wiersze) - zapisano,
         json.dumps({"regul": len(REGULY), "odrzucen": len(ODRZUCENIA),
                     "rozklad": licz, "tabela_cofniecia": TABELA_ZAPISU},
                    ensure_ascii=False)),
    )
    con.commit()
    print(f"zapisano: {zapisano}; rejestr cofniecia: {TABELA_ZAPISU}")


# Grupy kolejki - zeby 4000 rozporzadzen o zakresie dzialania ministra bylo
# jedna decyzja, a nie 4000 decyzji.
GRUPY = [
    ("zakres-dzialania-i-statuty", r"\bzakresu dzialania\b|\bnadania statutu\b|\bstatutu\b|\bregulaminu organizacyjnego\b"),
    ("umowy-i-sprawy-zagraniczne", r"\bkonwencj\w*\b|\bumow\w+ miedzy\b|\bprotokol\w+ (?:do|dodatkow)\w*\b|\bzagranic\w*\b|\bambasad\w*\b|\bkonsul\w*\b"),
    ("koscioly-i-zwiazki-wyznaniowe", r"\bkosciol\w*\b|\bwyznani\w*\b|\bparafi\w*\b|\bosobowosci prawnej\b|\bzakon\w+\b"),
    ("wojsko-i-obronnosc", r"\bsil zbrojnych\b|\bwojskow\w*\b|\bobrony narodowej\b|\bsluzby wojskowej\b|\bzolnierz\w*\b|\bmobilizac\w*\b"),
    ("policja-i-bezpieczenstwo", r"\bpolicj\w*\b|\bmilicj\w*\b|\bstrazy granicznej\b|\bstrazy pozarnej\b|\babw\b|\bbezpieczenstwa panstwa\b|\bwiezien\w*\b"),
    ("praca-place-i-uposazenia", r"\buposazeni\w*\b|\bwynagrodz\w*\b|\bplac\b|\bpremi\w*\b|\bdodatk\w+ do\b|\bpracownikow\b|\bzatrudni\w*\b|\burlop\w*\b"),
    ("swiadczenia-i-ubezpieczenia", r"\bswiadcze\w*\b|\bubezpiecze\w*\b|\bzasilk\w*\b|\brent\w*\b|\bemerytur\w*\b|\bskladk\w*\b"),
    ("podatki-oplaty-i-danina", r"\bpodatk\w*\b|\boplat\w*\b|\bdanin\w*\b|\bcl\w+\b|\bakcyz\w*\b|\bskarbow\w*\b"),
    ("ceny-i-taryfy", r"\bcen\w*\b|\btaryf\w*\b|\bmarz\w+\b|\bstawek za\b|\bnormy\b"),
    ("budzet-i-finanse", r"\bbudzet\w*\b|\bkredyt\w*\b|\bdotacj\w*\b|\bbankow\w*\b|\bfunduszu\b|\bobligac\w*\b|\bpoztczk\w*\b"),
    ("rolnictwo-i-zywnosc", r"\brolnictw\w*\b|\brolnych\b|\bzywnosc\w*\b|\bweterynar\w*\b|\bhodowl\w*\b|\bnasien\w*\b|\bzboz\w*\b|\bskupu\b|\bgruntow\b"),
    ("przemysl-gornictwo-energetyka", r"\bprzemysl\w*\b|\bgorni\w*\b|\bkopaln\w*\b|\bhutni\w*\b|\benergetyc\w*\b|\bpaliw\w*\b|\bzaklad\w+ pracy\b"),
    ("handel-i-zaopatrzenie", r"\bhandl\w*\b|\bzaopatrzeni\w+ (?:rynku|ludnosci)\b|\bsprzedaz\w*\b|\bobrotu towar\w*\b|\breglamentac\w*\b"),
    ("transport-i-lacznosc", r"\btransport\w*\b|\bkolej\w*\b|\bdrog\w*\b|\bpojazd\w*\b|\blotnic\w*\b|\bzeglug\w*\b|\bpoczt\w*\b|\btelekomunikac\w*\b|\bmorsk\w*\b"),
    ("budownictwo-i-mieszkalnictwo", r"\bbudownictw\w*\b|\bbudowlan\w*\b|\bmieszkan\w*\b|\blokal\w*\b|\bnieruchomosc\w*\b|\bgeodez\w*\b"),
    ("zdrowie-i-lecznictwo", r"\bzdrow\w*\b|\bleczni\w*\b|\bszpital\w*\b|\bsanitarn\w*\b|\bepidem\w*\b|\blek\w+\b|\bapteczn\w*\b"),
    ("oswiata-nauka-kultura", r"\bszkol\w*\b|\bnauczyciel\w*\b|\bstudi\w*\b|\buczelni\w*\b|\bnauk\w*\b|\bkultur\w*\b|\bzabytk\w*\b|\bmuze\w*\b|\barchiw\w*\b|\bbibliote\w*\b|\bsport\w*\b"),
    ("sady-i-postepowanie", r"\bsad\w+\b|\bprokurat\w*\b|\bnotari\w*\b|\bkomornik\w*\b|\bpostepowani\w*\b|\bkar\w+\b|\bwykrocze\w*\b"),
    ("kwalifikacje-i-zawody", r"\bkwalifikacj\w*\b|\begzamin\w*\b|\bzawod\w*\b|\buprawnien\w*\b|\bkoncesj\w*\b|\bzezwole\w*\b"),
    ("granice-i-podzial-terytorialny", r"\bgranic\w*\b|\bgmin\w*\b|\bpowiat\w*\b|\bwojewodztw\w*\b|\bwsi\b|\bgromad\w*\b|\bmiast\w*\b"),
    ("ochrona-srodowiska-i-przyroda", r"\bsrodowisk\w*\b|\bprzyrod\w*\b|\blas\w+\b|\bwod\w+\b|\bodpad\w*\b|\bzwierzat\b|\brybolowstw\w*\b"),
    ("organizacja-jednostek", r"\borganizacj\w*\b|\butworzeni\w*\b|\bzniesieni\w*\b|\bprzeksztalce\w*\b|\bpolaczeni\w*\b|\bjednostek organizacyjnych\b|\bkomisji\b|\burzed\w*\b"),
    ("wzory-druki-sprawozdania", r"\bwzor\w*\b|\bdruk\w*\b|\bsprawozda\w*\b|\bformularz\w*\b|\bewidencj\w*\b|\bwykazu\b|\brejestr\w*\b"),
]
GRUPY_RX = [(n, re.compile(w)) for n, w in GRUPY]


def grupa(przedm):
    for nazwa, rx in GRUPY_RX:
        if rx.search(przedm):
            return nazwa
    return "pozostale"


def tryb_kolejka(cur, con):
    czekaj_na_spokoj(cur)
    wpisy, licz = [], {}
    for aid, tytul, obecna in wczytaj(cur, True):
        kod, powod = rozstrzygnij(tytul)
        if kod:
            continue
        rodzaj = powod.split(":")[0]
        if rodzaj == "odrzucenie":
            continue  # swiadomie bez dziedziny, nie wymaga decyzji
        przedm = przedmiot(tytul)
        szczegol = powod.split(":", 1)[1] if ":" in powod else None
        g = grupa(przedm)
        wpisy.append((aid, rodzaj, g, szczegol, przedm[:400]))
        licz[(rodzaj, g)] = licz.get((rodzaj, g), 0) + 1

    wpisanych = 0
    for i in range(0, len(wpisy), PARTIA):
        with con.transaction():
            for w in wpisy[i : i + PARTIA]:
                cur.execute(
                    """INSERT INTO wspolne.kolejka_dziedzin
                       (akt_id, powod, grupa, szczegol, przedmiot)
                       VALUES (%s,%s,%s,%s,%s) ON CONFLICT (akt_id) DO NOTHING""",
                    w,
                )
                wpisanych += cur.rowcount
        con.commit()
    for (rodzaj, g), n in sorted(licz.items(), key=lambda x: -x[1]):
        print(f"{n:7d}  {rodzaj:14s} {g}")
    print(f"wpisano do kolejki: {wpisanych}")


def main():
    raise SystemExit(
        "klasyfikacja_dziedzin.py jest porzucona - klasyfikacje aktow bierzemy od "
        "wydawcy; patrz baza/ladowanie/hasla_wydawcy.py i "
        "dokumentacja/KLASYFIKACJA-AKTOW.md"
    )
    tryb = sys.argv[1] if len(sys.argv) > 1 else "policz"
    con = psycopg.connect(DSN)
    cur = con.cursor()
    sprawdz_slownik(cur)
    if tryb == "policz":
        tryb_policz(cur)
    elif tryb == "probka":
        tryb_probka(cur,
                    int(sys.argv[2]) if len(sys.argv) > 2 else 400,
                    int(sys.argv[3]) if len(sys.argv) > 3 else 20260916)
    elif tryb == "wycofaj":
        tryb_wycofaj(cur, con)
    elif tryb == "zapisz":
        tryb_zapisz(cur, con)
    elif tryb == "kolejka":
        tryb_kolejka(cur, con)
    else:
        raise SystemExit("tryby: policz | probka | wycofaj | zapisz | kolejka")
    con.close()


if __name__ == "__main__":
    main()
