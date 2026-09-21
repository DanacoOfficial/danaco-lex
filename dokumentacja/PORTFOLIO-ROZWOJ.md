---
name: PORTFOLIO-ROZWOJ
description: Propozycja rozwoju portfolio produktowego Danaco LEX — rozbiór portfolio Woltersa Kluwera na warstwy, przewaga wynikająca z grafu powołań i cytowań, z geografii sądowej oraz z warstwy prawa unijnego i międzynarodowego, system nazw, trzynaście produktów rozpisanych do wdrożenia, półki segmentowe i kolejność prac
product: Danaco LEX
version: 1.1.0
date: 17.09.2026
mark: opracowanie strategiczne — podstawa faktyczna sprawdzona zapytaniami do bazy produkcyjnej 17.09.2026; wydanie 1.1.0 prostuje warstwę prawa unijnego i międzynarodowego wedle poprawki zamawiającego i dokłada produkty 4.12 i 4.13
---

# Rozwój portfolio produktowego Danaco LEX

| Pole | Wartość |
|---|---|
| Dokument | propozycja rozbudowy portfolio: co budować, z czego, w jakiej kolejności |
| Podstawa faktyczna | zapytania odczytowe do bazy `lex` i do Qdranta, 17.09.2026; nic nie zmieniano |
| Zakres | analiza konkurencji, przewaga zasobowa, system nazw, trzynaście produktów, półki handlowe, kolejność |
| Czego dokument nie rozstrzyga | cennika, umów licencyjnych na cudze piśmiennictwo, zatrudnienia redakcji |
| Decyzje dla Operatora | rozdział 7 — dwadzieścia sześć pytań, na każde odpowiedź brzmi „tak" albo „nie" |

---

## 0. Co sprawdziłem w bazie, zanim to napisałem

Wszystkie liczby w tym dokumencie pochodzą z zapytań wykonanych 17 września 2026 do bazy
produkcyjnej. Kilka z nich różni się od tego, co było w zleceniu, i różnią się na korzyść.

Baza ma dziś **2 871 304 orzeczenia** w tabeli `orzecznictwo.orzeczenie`, z czego
**2 756 841 z pełną treścią**. Przypisanie do konkretnego sądu — nie do rodzaju organu, tylko
do wskazanego z nazwy sądu — ma **2 364 798 orzeczeń**. Przypisanie do wydziału ma zaledwie
**12 914**, i to jest jedna z ważniejszych luk, bo od wydziału zależy kilka rzeczy, które
chciałbym sprzedawać.

Akty: **164 434 pozycje** w `akty.akt`, z czego **80 031 w mocy**, w tym 6 067 ustaw
i 21 172 rozporządzenia. Jednostek redakcyjnych jest **1 966 570**, brzmień **2 265 658**,
a rozbiór na jednostki ma **56 074 akty** — więcej, niż mówiło zlecenie.

I rzecz najważniejsza, bo zmienia całą rozmowę o tym, „czego nie mamy". W bazie stoją już,
w schematach budowy, cztery zbiory, o których zlecenie mówiło, że ich nie ma:

| Zbiór | Tabela | Pozycji |
|---|---|---|
| Prawo Unii Europejskiej | `prawo_ue_budowa.akt_ue` | 108 209 |
| Prawo miejscowe | `prawo_miejscowe_budowa.akt_miejscowy` | 1 680 172 |
| Dzienniki urzędowe resortowe | `dzienniki_resortowe_budowa.akt_resortowy` | 28 409 |
| Wzory pism | `wzory_budowa.wzor` | 92 |

To nie są produkty, bo siedzą w schematach roboczych i nie widzi ich ani usługa zapytań,
ani Qdrant. Ale to znaczy, że droga od „nie mamy" do „mamy" prowadzi przez wejście na
produkcję wedle procedury z `CLAUDE.md`, a nie przez pozyskiwanie od zera. To różnica
między tygodniami a kwartałami i to jest, moim zdaniem, najtańszy punkt do uderzenia.

### 0.1. Warstwa unijna i międzynarodowa — sprostowanie

Zlecenie w pierwotnym brzmieniu podawało, że nie mamy prawa Unii ani międzynarodowego jako
osobnej warstwy. To nieprawda i rzecz jest zbyt ważna, żeby ją zbyć przypisem, bo z tego
sprostowania wychodzą dwa osobne produkty.

Prawo unijne mamy **z tekstem**, nie tylko z metryką. Tabela `prawo_ue_budowa.tekst_aktu`
ma dokładnie tyle wierszy, ile tabela aktów — **108 209** — a `prawo_ue_budowa.jednostka_ue`
niesie **583 394 jednostki redakcyjne rozłożone na 79 709 aktów**. Do tego
**667 897 deskryptorów EuroVoc**, **310 883 powiązania** między aktami unijnymi
i — to jest najcenniejsza tabela w całym tym schemacie — **42 936 odesłań polskich**
w `prawo_ue_budowa.odeslanie_polskie`, wiążących identyfikator ELI polskiego aktu
z numerem CELEX dyrektywy. Rozkład aktów unijnych po sektorach CELEX wygląda tak:
sektor 3 (akty wtórne) 69 882, sektor 0 (teksty skonsolidowane) 21 442, sektor 2 (umowy
międzynarodowe Unii) 10 309, sektor 1 (akty pierwotne) 3 813, sektor E 2 043, sektor 4 720.
Wedle rodzaju: 21 445 tekstów skonsolidowanych, 21 149 rozporządzeń, 20 556 decyzji,
12 651 rozporządzeń wykonawczych, 3 465 dyrektyw, 3 406 traktatów.

Czego brakuje: reszty. W źródłach na dysku leży wykaz **421 255 pozycji CELEX**
(`zrodla_biblioteka/akty-prawne/eurlex-wykazy`, 88 plików TSV od rocznika 1951) i **389 647 rekordów
metadanych** (`eurlex-metadane`, 181 MB JSONL). Katalog `zrodla_biblioteka/prawo-ue-cellar`,
do którego ma spłynąć reszta treści z repozytorium CELLAR, jest **pusty** — pobieranie
nie ruszyło. Czyli: skatalogowane mamy wszystko, z tekstem jedną czwartą.

Warstwa międzynarodowa jest u nas zrobiona porządniej, niż zakładałem, i to w sposób,
którego konkurencja zwykle nie odtwarza. W `akty.akt` stoi **1 778 umów międzynarodowych**,
**656 konwencji**, **266 protokołów** i **82 traktaty** ogłoszone w Dzienniku Ustaw,
a obok nich **6 534 oświadczenia rządowe** o ratyfikacji i wejściu w życie. Dziedzina
„Prawo międzynarodowe" obejmuje 15 698 aktów, a w słowniku gałęzi stoi osobna gałąź
„Międzynarodowe i europejskie" z 27 596 przypisanymi orzeczeniami.

Orzecznictwo europejskie: **18 019 wyroków TSUE, wszystkie z treścią**, oraz **9 576
orzeczeń ETPCz, z czego 8 679 z treścią**. Dociąg TSUE do około 102 tysięcy jest w toku,
a w `zrodla_biblioteka/orzecznictwo/tsue-cellar` leży już 19 591 plików o łącznej objętości 1,9 GB.

Jedna rzecz sprawdziła się gorzej, niż zakładało zlecenie, i muszę to powiedzieć od razu,
bo na tym stoi połowa moich propozycji. Powołań orzeczenie→przepis jest faktycznie
**12 661 002**. Ale rozkładają się one na zaledwie **21 512 jednostek redakcyjnych
należących do 837 aktów**. Innymi słowy: rozpoznawanie adresów przepisu w treści orzeczeń
zadziałało świetnie dla kodeksów i najważniejszych ustaw, a dla reszty porządku prawnego
nie zadziałało wcale. Kto powie klientowi „pokażemy ci, co sądy robią z każdym przepisem",
ten skłamie. Kto powie „pokażemy ci to dla stu najważniejszych ustaw, na których stoi
dziewięćdziesiąt procent praktyki", ten powie prawdę i to wystarczy na produkt. Rozszerzenie
pokrycia opisuję przy produkcie trzecim.

Podobnie z geografią. Obszarów właściwości miejscowej jest **10 074** — 8 619 gmin,
1 291 miejscowości, 164 dzielnice. Ale kolumna `teryt` jest **pusta we wszystkich 10 074
wierszach**. Mamy nazwy obszarów i mamy osobno 101 242 miejscowości SIMC oraz 2 875 jednostek
TERC w schemacie prawa miejscowego. Nikt ich dotąd nie połączył. To robota na dni, nie na
miesiące, i otwiera produkt, którego nie ma nikt na rynku.

Reszta zgadza się ze zleceniem: **12 661 002** powołania, **4 266 733** cytowania,
**908 464** tezy, **553 466** linii orzeczniczych (z czego 40 096 oznaczonych jako
ugruntowane), **8 049** komentarzy, **396** sądów, **2 191** wydziałów, **19 322 530**
wpisów w indeksie adresów trwałych. W Qdrancie stoi sześć kolekcji, największa
`lex_akty` ze 155 039 punktami po 1024 wymiary.

---

## 1. Portfolio Woltersa Kluwera rozłożone na warstwy

Lista liczy siedemdziesiąt dziewięć pozycji. Wygląda to imponująco i ma wyglądać
imponująco — to jest cel tej konstrukcji, nie jej efekt uboczny. Rozbierzmy ją.

### 1.1. Rdzeń: jeden produkt

Bazą wszystkiego jest **LEX**: akty, orzecznictwo, komentarze, piśmiennictwo, wyszukiwarka.
To jest jedna pozycja. Wszystko inne albo tę bazę filtruje, albo coś do niej dokłada,
albo stoi obok niej jako osobny program.

### 1.2. Półki segmentowe: trzydzieści siedem pozycji, zero nowego kodu

Do tej warstwy zaliczam: LEX Administracja, LEX Akademia, LEX Aplikant, LEX Banki,
LEX Bezpieczeństwo i Zarządzanie Kryzysowe, LEX BHP, LEX Biuro Rachunkowe, LEX Biznes,
LEX Budownictwo, LEX Compliance Medica, LEX Cyberbezpieczeństwo, LEX ESG, LEX Finanse,
LEX HR, LEX Kadry, LEX Kancelaria Notarialna, Kancelaria Notarialna, LEX Kancelaria Podatkowa
z Expert AI, LEX Kancelaria Prawna, LEX Kontrola Zarządcza, LEX Księgowość, LEX Medica,
LEX Ochrona Danych Osobowych, LEX Ochrona Środowiska, LEX Ochrona Zdrowia, LEX Pomoc Społeczna,
LEX Prawo Europejskie, LEX Prawo Miejscowe, LEX Prawo Oświatowe, LEX Prawo Sztucznej
Inteligencji, LEX Sądy, LEX Szkolnictwo Wyższe i Nauka, LEX Urząd, LEX Windykacje,
LEX Zamówienia Publiczne, LEX Student, Oferta 360 dla Centrum Usług Wspólnych.

Do tego LEX Enterprise, LEX Flex i LEX Cloud, które są warunkami licencji, a nie produktami:
wielostanowiskowość, elastyczne płatności, dysk sieciowy.

Czy to oszustwo? Nie do końca — i tu chcę być uczciwy wobec konkurenta, bo z tej uczciwości
wynika nasza strategia. Pozorne w tym rozczłonkowaniu jest to, że treść w LEX Banki i LEX BHP
pochodzi z tej samej bazy i część klientów dopłaca za filtr. Realne jest to, że dla części
z tych półek Wolters faktycznie zatrudnia redakcję dziedzinową, która pisze komentarze,
prowadzi procedury i odpowiada na pytania użytkowników — LEX Ochrona Danych Osobowych
i LEX Zamówienia Publiczne to nie tylko filtr, to również redakcja.

Wniosek dla nas jest taki: **półka bez własnego narzędzia albo własnej treści jest pusta
i klient to wyczuje po kwartale.** Wracam do tego w rozdziale 5.

### 1.3. Warstwy treści sprzedawane osobno: dwanaście pozycji

LEX Komentarze, LEX Monografie, LEX Czasopisma Premium, Czasopisma Wolters Kluwer Polska,
LEX Systemy Prawa, LEX Linie Orzenicze, LEX Tłumaczenia, LEXOTEKA, LEXOTEKA Plus,
LEX Testy, LEX do Egzaminu, UpToDate (baza medyczna, kupiona z zewnątrz).

To jest realna wartość, ale wartość **redakcyjna i licencyjna**, nie technologiczna.
Wolters ma tu przewagę, której nie da się nadrobić kodem: trzydzieści lat umów z autorami
i wydawnictwo, które te komentarze produkuje. Mamy 8 049 komentarzy i 553 466 linii
orzeczniczych, więc nie zaczynamy od zera, ale nie udawajmy, że to jest pole, na którym
wygramy w dwa lata.

### 1.4. Realnie osobne narzędzia: dziewiętnaście pozycji

Tu jest konkurencja, którą trzeba traktować poważnie, bo to są osobne programy:

LEX Navigator (procedury jako interaktywne schematy), LEX Kompas Orzeczniczy 2.0,
LEX Kompas Interpretacje Podatkowe, LEX Edytor (wtyczka do Worda), LEX Context (wsparcie
przy pisaniu), LEX Link (wtyczka do przeglądarki), LEX Baza Dokumentów, LEX Informator
Prawno-Gospodarczy, LEX API IPG, LegalDesk, LegalDesk Kara Łączna, Legisway, LEX Puls
(aplikacja mobilna), LEX Alert Urzędowy, Legal Alert, TAX Alert, LEX Expert AI, LEX Script,
LEX Rejestr Długów, Progman i ProgMedica (oprogramowanie dla oświaty i ochrony zdrowia,
z zupełnie innej półki).

### 1.5. Dodatki marketingowe: cztery pozycje

„AI w Wolters Kluwer" to hasło parasolowe, nie produkt. „Prawo na Oko" to podcast.
„Rising Stars" to konkurs. „LEX Certyfikacja" to szkolenie z obsługi własnego programu.

### 1.6. Ile jest naprawdę produktów

Z siedemdziesięciu dziewięciu pozycji: **jeden rdzeń bazodanowy, dwanaście warstw treści,
dziewiętnaście–dwadzieścia jeden osobnych narzędzi, trzydzieści siedem półek segmentowych,
trzy warianty licencji, cztery dodatki marketingowe.**

Technicznie odrębnych bytów jest zatem około **trzydziestu trzech** (rdzeń plus treści plus
narzędzia), a handlowo sprzedaje się siedemdziesiąt dziewięć. Mnożnik wynosi w przybliżeniu
**dwa i pół**. To jest liczba, którą warto zapamiętać, bo wyznacza realistyczny cel dla nas:
z dwunastu produktów, które proponuję poniżej, da się zbudować portfolio trzydziestu pozycji
handlowych bez udawania.

### 1.7. Gdzie Wolters ma lukę

Przeszedłem tę listę pozycja po pozycji, szukając rzeczy, których **nie ma**. Znalazłem sześć
i wszystkie sześć mają wspólny mianownik: Wolters jest wydawnictwem, które dorobiło sobie
wyszukiwarkę, więc myśli **tekstem**, a nie **liczbą**.

Po pierwsze, **nie ma statystyki orzeczniczej**. Nigdzie na tej liście nie ma produktu, który
odpowie na pytanie „ile spraw z tego artykułu wpłynęło w zeszłym roku, ile skończyło się
uwzględnieniem skargi, a ile oddaleniem, i czy Sąd Okręgowy w Katowicach odbiega od średniej".
LEX Kompas Orzeczniczy pokazuje orzeczenia i opracowania — to jest lektura, nie rozkład.

Po drugie, **nie ma geografii sądowej**. Mają LEX Sądy jako półkę dla sędziów, ale nie mają
narzędzia, które z adresu klienta wyprowadzi właściwy sąd i wydział, a potem pokaże, jak
ten konkretny wydział orzeka. Właściwość miejscowa to dla nich informacja z widoku, nie dana.

Po trzecie, **nie ma grafu cytowań jako produktu**. Linie orzecznicze są pisane ręcznie przez
redaktorów — to piękna robota, ale nie skaluje się i nie odpowie na pytanie „czy ten wyrok
z 2019 roku jest jeszcze żywy, czy późniejsze orzecznictwo go porzuciło".

Po czwarte, **nie ma otwartego dostępu do treści prawa przez API**. Jest LEX API IPG, ale to
są dane gospodarcze o firmach, nie akty i orzeczenia. Cały rynek polskiego LegalTechu —
kancelarie budujące własne narzędzia, uczelnie, działy compliance — nie ma skąd wziąć
uporządkowanego korpusu prawa polskiego i buduje go sobie sam, źle i po raz setny.

Po piąte, **prawo miejscowe mają szczątkowo**. LEX Prawo Miejscowe to półka redakcyjna.
My mamy w bazie budowy 1 680 172 akty miejscowe i 165 tysięcy PDF-ów dzienników wojewódzkich.

Po piąte i pół — i to jest luka, której szukałem najdłużej — **nikt nie sprzedaje mapy
transpozycji**. Wolters ma LEX Prawo Europejskie i nazywa je jedynym kompleksowym produktem
na rynku, ale kompleksowość znaczy u niego: dużo tekstów i redakcyjne opracowania. Nie znaczy:
„pokaż mi, którą dyrektywę wdraża ten polski przepis i czy wdraża ją poprawnie". Tymczasem
Unia sama prowadzi taki rejestr — to jest sektor 7 nomenklatury CELEX, krajowe środki
wykonawcze, i mamy go spisany w wykazach: **16 966 pozycji**. Do tego 42 936 odesłań
polskich już wczytanych do bazy. Piszę o tym osobno w produkcie 4.13, bo uważam,
że to jest najmocniejsza pojedyncza karta, jaką mamy przeciw ich produktowi europejskiemu.

Po szóste, **nie ma rzetelnej warstwy wersjonowania w czasie sprzedawanej jako funkcja**.
Pokazują tekst na dzień, ale nie sprzedają „pokaż mi, jak ten artykuł zmieniał się przez
dwadzieścia lat i które orzeczenia zapadły pod którym brzmieniem". Mamy 2 265 658 brzmień
z flagą obowiązywania, więc mamy z czego to zbudować.

---

## 2. Nasza przewaga — konkretnie, co z czego wynika

### 2.1. Powołania: 12,66 miliona faktów o tym, co sąd naprawdę stosuje

Tabela `orzecznictwo.powolanie` ma 12 661 002 wiersze, każdy z oznaczeniem źródła i pewności.
Rozkład źródeł jest taki: 11 456 789 wyciągniętych z treści orzeczenia (pewność 0,80),
795 919 z odsyłaczy Portalu Orzeczeń (0,95), 394 416 z przypisania redakcyjnego (1,00),
10 484 z treści o obniżonej pewności.

Co z tego wynika praktycznie? Wynika **ranking przepisów wedle rzeczywistego użycia**, a nie
wedle tego, co redaktor uważa za ważne. Najczęściej powoływanym przepisem w polskim
orzecznictwie jest art. 145 Prawa o postępowaniu przed sądami administracyjnymi —
246 220 powołań. Za nim art. 98 Kodeksu postępowania cywilnego (227 022) i art. 7 Kodeksu
postępowania administracyjnego (197 451). Żaden komentarz nie powie ci tego z taką pewnością,
bo żaden komentarz nie liczy.

Wynika z tego również **mapa współwystępowania**: które przepisy sądy powołują razem.
To jest zapytanie samozłączeniem po `orzeczenie_nr`, liczone raz i zmaterializowane.
Efekt użytkowy: prawnik pisze pismo z art. 233 k.p.c. i dowiaduje się, że w 61 procentach
spraw powoływanych jest razem z art. 328, więc może o czymś zapomniał. Tego nie ma nikt.

Ograniczenie, które trzeba nazwać: 21 512 jednostek z 837 aktów. Produkt opiera się na
kodeksach i głównych ustawach. To jest, przypadkiem, mniej więcej ta część porządku prawnego,
o którą toczy się dziewięćdziesiąt procent sporów, więc produkt ma sens już dziś — ale nie
wolno go sprzedawać jako pokrycia całości.

### 2.2. Cytowania: 4,27 miliona krawędzi grafu

`orzecznictwo.cytowanie` ma 4 266 733 wiersze z kolumnami `pewnosc`, `zrodlo`, `przeslanka`
i `do_rankingu`. Kolumna `cytowan` w tabeli orzeczeń niesie już policzony stopień wejściowy —
najczęściej cytowanym orzeczeniem w bazie jest uchwała NSA II GPS 1/16 z 8 737 cytowaniami,
za nią II FPS 8/09 (8 290) i I OPS 10/09 (7 481).

Z grafu wynikają trzy rzeczy, których rynek nie ma. **Waga orzeczenia** liczona z sieci,
a nie z tego, czy trafiło do zbioru urzędowego. **Żywotność**: orzeczenie cytowane w tym roku
jest inne niż orzeczenie ostatnio cytowane w 2011. I **linia orzecznicza wykrywana maszynowo**
jako gęste skupisko w grafie, co daje pokrycie dziedzin, do których redakcja nie dotarła.

Czego brakuje: znaku cytowania. Nie wiemy, czy sąd cytujący aprobuje, czy odrzuca. Przesłanka
jest wypełniona tylko w 63 548 wierszach, reszta ma pustą. To jest zadanie do zrobienia
i opisuję je przy produkcie czwartym.

### 2.3. Geografia sądowa: 10 074 obszary właściwości plus TERYT

Mamy 396 sądów z pełnymi danymi teleadresowymi, NIP-em, REGON-em i adresem ePUAP,
2 191 wydziałów z rodzajem spraw (430 cywilnych, 414 karnych, 295 rodzinnych, 238
wieczystoksięgowych, 132 gospodarcze i tak dalej) oraz 10 074 obszary właściwości miejscowej.
Osobno mamy 101 242 miejscowości i 2 875 jednostek TERC.

Wynika z tego produkt, którego nie ma ani Wolters, ani Legalis, ani — o ile mi wiadomo —
nikt w Europie Środkowej: **od adresu do wydziału i od wydziału do jego orzecznictwa**.
Klient wpisuje adres nieruchomości, dostaje sąd rejonowy, wydział wieczystoksięgowy,
adres, telefon, ePUAP, a pod spodem to, jak ten konkretny sąd orzeka w sprawach tego rodzaju
— bo 2 364 798 orzeczeń ma przypisany `sad_id`.

### 2.4. Skala orzecznictwa pierwszej instancji

2 756 841 orzeczeń z pełną treścią, w tym 377 614 sądów okręgowych i 150 599 rejonowych.
To jest warstwa, której komercyjne bazy tradycyjnie mają mało, bo historycznie zbierały
orzecznictwo „istotne", czyli wyższych instancji. Tymczasem prawnik procesowy działa właśnie
przed sądem rejonowym i okręgowym i chce wiedzieć, jak orzeka jego sąd, a nie jak orzeka
Sąd Najwyższy.

### 2.5. Prawo międzynarodowe związane w jeden byt

To jest przewaga cicha i łatwa do przeoczenia. Umowa międzynarodowa w polskim porządku
prawnym nie jest jednym dokumentem, tylko trzema: tekstem umowy ogłoszonym w Dzienniku Ustaw,
oświadczeniem rządowym o ratyfikacji i dacie wejścia w życie oraz — często — ustawą
wyrażającą zgodę na ratyfikację. Bazy komercyjne trzymają te trzy rzeczy jako trzy osobne
pozycje i zostawiają użytkownikowi ich zestawienie, a użytkownik zwykle tego nie robi
i powołuje umowę, nie wiedząc, czy i od kiedy ona Polskę wiąże.

My mamy wszystkie trzy elementy w jednej tabeli `akty.akt` — 2 782 akty umowne i
6 534 oświadczenia rządowe — a do tego mechanizm `akty.powiazanie_aktu`, który potrafi je
związać. Nikt tego jeszcze nie związał, ale nie ma tu żadnej przeszkody poza brakiem biegu.
Produkt 4.12 opiera się właśnie na tym.

### 2.6. Czego nam brakuje i nie ma sensu udawać

Nie mamy redakcji. Nie mamy praw do komentarzy Wielkich Komentarzy i nie będziemy ich mieli.
Nie mamy marki, której sędzia ufa od dwudziestu lat. Nie mamy GPU, więc każde rozwiązanie
oparte na dużym modelu językowym jest u nas albo kosztem zewnętrznym, albo biegiem wsadowym
na wynajętym podzie, nigdy odpowiedzią w czasie rzeczywistym dla tysiąca użytkowników naraz.

Z tego wynika strategia w jednym zdaniu: **nie ścigamy się na treść redakcyjną, ścigamy się
na liczbę, na graf i na geografię, bo tam mamy dane, a oni mają redaktorów.**

---

## 3. System nazw

### 3.1. Reguła

Proponuję jedną regułę i żadnych wyjątków: **przedrostek marki plus rzeczownik nazywający
funkcję**. „Danaco Orzecznictwo", „Danaco Właściwość", „Danaco Zmiany". Nazwa ma powiedzieć,
co produkt robi, zanim ktokolwiek przeczyta opis.

Wykluczam trzy rzeczy. Wykluczam metafory — żadnego „Kompasu", „Nawigatora" ani „Pulsu",
bo kompas nie mówi, czy to jest wyszukiwarka, czy kalendarz. Wykluczam oznaczenia
literowo-numeryczne — żadnego „Danaco LEX 2.0 Pro" ani „modułu DL-04". I wykluczam obce
słowa tam, gdzie jest polskie — „Danaco Dostęp", nie „Danaco API Gateway", chociaż
w dokumentacji technicznej wolno pisać o punkcie API.

### 3.2. Dwa poziomy: narzędzia i półki

Narzędzia dostają rzeczownik funkcji: **Danaco Właściwość**, **Danaco Statystyka**,
**Danaco Podstawa**, **Danaco Cytowania**, **Danaco Zmiany**, **Danaco Pisma**,
**Danaco Dostęp**, **Danaco Biblioteka**, **Danaco Odpowiedź**, **Danaco Wersje**,
**Danaco Transpozycja**.

Półki segmentowe dostają konstrukcję przyimkową: **Danaco dla Kancelarii**, **Danaco dla Sądu**,
**Danaco dla Urzędu**, **Danaco dla Gminy**, **Danaco dla Księgowości**, **Danaco dla Uczelni**,
**Danaco dla Ochrony Zdrowia**, **Danaco dla Zamówień Publicznych**.

Różnica jest czytelna dla klienta bez tłumaczenia: rzeczownik to narzędzie, „dla kogoś" to
zestaw. A zbiory treści nazywam po prostu tym, czym są: **Danaco Akty**, **Danaco Orzecznictwo**,
**Danaco Prawo Miejscowe**, **Danaco Prawo Europejskie**, **Danaco Prawo Międzynarodowe**,
**Danaco Komentarze**.

### 3.3. Dlaczego nie „LEX coś"

Poza oczywistym — że „LEX" jest znakiem towarowym Woltersa i wejście w to kończy się sądem —
jest powód mocniejszy. Klient, który widzi „Danaco LEX Kancelaria", odczytuje to jako tańszą
podróbkę LEX-a. Klient, który widzi „Danaco Właściwość", odczytuje to jako narzędzie, którego
w LEX-ie nie ma. Pierwsza pozycja to walka o cenę, druga o funkcję. My mamy przegrać walkę
o cenę, jeśli w nią wejdziemy, bo Wolters ma głębsze kieszenie.

Nazwa parasolowa całości niech zostanie **Danaco LEX** jako nazwa systemu wewnętrznego
i marki bazy, a na rynek niech idzie **Danaco Prawo** jako nazwa serwisu. Do rozstrzygnięcia
przez Operatora, pytanie 3 w rozdziale 7.

---

## 4. Produkty

Każdy opis jest ułożony tak samo: czym to jest, dla kogo, z czego zbudowane, czego brakuje,
jak zbudować, co w pierwszym wydaniu, wykonalność u nas, pracochłonność, bramka odbioru.

---

### 4.1. Danaco Właściwość

**Czym jest.** Narzędzie, które z adresu, gminy albo numeru TERYT wyprowadza właściwy sąd
i wydział, podaje jego dane kontaktowe i pokazuje, jak ten sąd orzeka w sprawach tego rodzaju.

**Dla kogo i po co.** Dla każdego prawnika procesowego, dla działów windykacji, dla komorników,
dla obywateli. Problem, który rozwiązuje, jest prozaiczny i dlatego wart pieniędzy: ustalenie
właściwości miejscowej to dziś kwadrans grzebania w wyszukiwarce Ministerstwa Sprawiedliwości
i rozporządzeniu o ustaleniu siedzib sądów, a przy pomyłce — zwrot pozwu i kilka tygodni
straty. Kancelaria windykacyjna składająca dwieście pozwów miesięcznie oszczędza na tym
kilkadziesiąt godzin rocznie i eliminuje klasę błędów, która kosztuje terminy.

**Z czego.** `wspolne.wlasciwosc_miejscowa` (10 074 wiersze, rodzaje obszaru: gmina,
miejscowość, dzielnica), `wspolne.sad` (396 z adresem, telefonem, ePUAP), `wspolne.wydzial`
(2 191 z `rodzaj_spraw`), `prawo_miejscowe_budowa.miejscowosc` (101 242 SIMC),
`prawo_miejscowe_budowa.jednostka_terytorialna` (2 875 TERC), `orzecznictwo.orzeczenie.sad_id`
(2 364 798 orzeczeń przypiętych do konkretnego sądu).

**Czego brakuje.** Trzech rzeczy. Kolumna `teryt` w `wlasciwosc_miejscowa` jest pusta we
wszystkich 10 074 wierszach — mamy tylko `nazwa_norm`. Trzeba ją dowiązać do SIMC i TERC po
nazwie znormalizowanej, z ręcznym rozstrzygnięciem kolizji (miejscowości o tej samej nazwie
w różnych województwach; szacuję kilkaset przypadków). Nie mamy ulic ULIC wgranych do bazy —
zlecenie mówi o 309 192 ulicach, w bazie ich nie znalazłem, więc albo leżą poza PostgreSQL,
albo trzeba je dociągnąć z GUS; bez nich nie obsłużymy miast, gdzie właściwość dzieli się
po ulicach (Warszawa, Kraków, Łódź, Wrocław). I nie mamy właściwości sądów administracyjnych
— szesnaście wojewódzkich sądów administracyjnych ma właściwość wojewódzką, co jest trywialne
do dopisania ręcznie, ale trzeba to zrobić.

**Jak zbudować.** Warstwa danych: nowa tabela `wspolne.wlasciwosc_adres` łącząca TERYT
z parą sąd–wydział, budowana biegiem, który dopasowuje `nazwa_norm` do SIMC i TERC, zapisuje
pewność dopasowania i wrzuca nierozstrzygnięte do `wspolne.kolejka_reczna` — mechanizm
kolejki ręcznej już w bazie jest i działa. Warstwa logiki: funkcja w usłudze zapytań,
która przyjmuje adres albo TERYT i rodzaj sprawy, mapuje rodzaj sprawy na `rodzaj_spraw`
wydziału przez słownik `wspolne.wlasciwosc_rzeczowa` (26 pozycji, już jest), zwraca sąd,
wydział, dane kontaktowe i podstawę prawną właściwości. Warstwa interfejsu: pojedyncze pole
z podpowiadaniem adresu i karta wyniku; osobny punkt w API dla klientów hurtowych.

**Pierwsze wydanie.** Właściwość ogólna cywilna i karna po gminie, właściwość
wieczystoksięgowa, właściwość sądów administracyjnych, dane kontaktowe, podstawa prawna.
**Na później:** właściwość po ulicy w miastach dzielonych, właściwość wyłączna dla spraw
szczególnych (upadłość, własność intelektualna, sprawy morskie), prokuratury i komornicy,
statystyka orzecznicza wydziału (to przyjdzie z produktem 4.2).

**Wykonalność.** Czysty SQL i logika reguł. Zero modeli. Zero GPU. Najłatwiejszy produkt
w całym tym dokumencie.

**Pracochłonność.** Dwa–trzy tygodnie łącznie z ręcznym rozstrzyganiem kolizji nazw.

**Bramka odbioru.** Bierzemy dwieście losowych adresów z całej Polski, w tym trzydzieści
z miast dzielonych po ulicach, i porównujemy wynik z wyszukiwarką Ministerstwa
Sprawiedliwości. Odbieramy przy **zgodności nie niższej niż 98 procent** dla właściwości
po gminie, przy zerowej liczbie odpowiedzi błędnych podanych z pełną pewnością
(lepiej „nie wiem" niż zły sąd) i przy pokryciu wszystkich 380 powiatów.

---

### 4.2. Danaco Statystyka

**Czym jest.** Warstwa liczbowa nad orzecznictwem: ile spraw danego rodzaju, jak się kończą,
jak rozkładają się w czasie, jak konkretny sąd odbiega od średniej.

**Dla kogo i po co.** Dla kancelarii, która musi powiedzieć klientowi, czy warto iść do sądu.
Dla działu prawnego, który szacuje ryzyko sporu. Dla ubezpieczyciela ochrony prawnej. Dla
sędziego, który chce wiedzieć, jak orzeka reszta kraju. Dzisiaj prawnik odpowiada na pytanie
„jakie mam szanse" swoją intuicją z dwudziestu spraw, które prowadził. Produkt daje odpowiedź
z dwustu tysięcy. Oszczędność nie polega na czasie — polega na tym, że klient dostaje cenę
ryzyka zamiast wróżenia, a kancelaria może za tę odpowiedź policzyć osobno.

**Z czego.** `orzecznictwo.orzeczenie` — kolumny `organ`, `sad_id`, `wydzial_id`,
`data_orzeczenia`, `galaz`, `rodzaj`, `przepis_glowny_id` (wypełniony w 1 942 731 wierszach),
`tresc`. Plus `orzecznictwo.powolanie` do wyboru przekroju po przepisie.
Rozkład w czasie mamy dobry: 1 946 518 orzeczeń z lat 2010–2019, 498 497 z 2000–2009,
392 951 z 2020–2025.

**Czego brakuje.** Najważniejszej rzeczy: **wyniku sprawy**. W tabeli nie ma kolumny mówiącej,
czy skarga została uwzględniona, czy oddalona. To trzeba wydobyć z sentencji. Dobra wiadomość
jest taka, że sentencje w polskim orzecznictwie są silnie sformalizowane — „uchyla zaskarżoną
decyzję", „oddala skargę", „oddala apelację", „zmienia zaskarżony wyrok w ten sposób, że" —
i regułowy klasyfikator na pierwszych tysiącu znaków treści załatwi większość przypadków.
Brakuje też przedmiotu sprawy w postaci nadającej się do zliczania oraz wartości przedmiotu
sporu i wysokości zasądzonych kwot, których nie ma nigdzie poza tekstem i których na pierwsze
wydanie bym nie wyciągał.

**Jak zbudować.** Warstwa danych: tabela `statystyka.rozstrzygniecie` z polami numer orzeczenia,
kod rozstrzygnięcia, pewność, źródło rozpoznania. Biegnie nad nią bieg regułowy na wyrażeniach
regularnych zbudowanych osobno dla pięciu rodzajów postępowania. Przypadki nierozpoznane
i próbka kontrolna idą do modelu językowego przez API zewnętrzne — to jest bieg wsadowy,
jednorazowy, a nie zapytanie użytkownika, więc koszt jest policzalny z góry i nie rośnie
z ruchem. Nad tym warstwa agregatów zmaterializowanych: przekroje po sądzie, wydziale, gałęzi,
przepisie głównym, roku i rozstrzygnięciu, odświeżane raz na tydzień w oknie obiegu aktualizacji.
Warstwa interfejsu: wykres słupkowy rozkładu rozstrzygnięć, szereg czasowy i porównanie
„ten sąd wobec średniej krajowej", zawsze z odsyłaczem do listy orzeczeń, które stoją
za słupkiem — bez tego odsyłacza prawnik nie uwierzy ani jednej liczbie.

**Pierwsze wydanie.** Rozkład rozstrzygnięć dla sądownictwa administracyjnego (1 603 670
orzeczeń gałęzi administracyjnej, najbardziej sformalizowane sentencje), przekrój po sądzie
i po przepisie, szereg czasowy, porównanie sądu ze średnią.
**Na później:** sprawy cywilne i karne, czas trwania postępowania (wymaga daty wpływu,
której nie mamy), wysokość zasądzonych kwot, przewidywanie wyniku dla opisanego stanu
faktycznego — z tym ostatnim bym bardzo uważał, bo to jest obietnica, której dane nie udźwigną
i która ściągnie słuszną krytykę środowiska.

**Wykonalność.** Reguły i SQL na dziewięćdziesiąt procent. Model przez API tylko na resztę
i tylko wsadowo. Agregaty liczone raz i zmaterializowane, więc zapytanie użytkownika to odczyt
z gotowej tabeli i działa na procesorze bez problemu.

**Pracochłonność.** Miesiąc do pierwszego wydania obejmującego sądownictwo administracyjne.
Drugi miesiąc na sprawy cywilne i karne.

**Bramka odbioru.** Pięćset sentencji oznaczonych ręcznie, wylosowanych proporcjonalnie
do rodzajów postępowania. Odbieramy, gdy klasyfikator osiąga **F1 nie niższe niż 0,95**
na sądownictwie administracyjnym i **nie niższe niż 0,90** na cywilnym, oraz gdy dla każdego
prezentowanego słupka da się wyświetlić stojącą za nim listę orzeczeń i lista ta zgadza się
z liczbą na słupku.

---

### 4.3. Danaco Podstawa

**Czym jest.** Widok przepisu od strony praktyki: ile razy powołany, przez które sądy,
w jakich latach, z jakimi innymi przepisami razem i w których orzeczeniach najważniejszych.

**Dla kogo i po co.** Dla każdego, kto pisze pismo albo decyzję. Problem: prawnik zna
przepis, ale nie wie, czy powołując go samotnie, nie pomija czegoś, co sądy uważają za
nierozłączne. Oszczędność: czas na przeglądaniu orzecznictwa do jednego artykułu spada
z godziny do kilku minut, a ryzyko przeoczenia równoległej podstawy — do zera tam, gdzie
mamy pokrycie.

**Z czego.** `orzecznictwo.powolanie` (12 661 002 wiersze z `pewnosc` i `powolan`),
`akty.jednostka` (1 966 570), `akty.brzmienie` (2 265 658, z flagą `obowiazuje`),
`orzecznictwo.orzeczenie` (data, sąd, `cytowan`), `pismiennictwo.teza` (908 464),
`pismiennictwo.norma_tezy` (408 783, w tym 406 215 oznaczonych jako publikowalne)
oraz kolekcje Qdranta `lex_przepisy_trzy` i `lex_tezy_v3`.

**Czego brakuje.** Pokrycia. Jak napisałem w rozdziale zerowym, powołania rozkładają się na
21 512 jednostek z 837 aktów. Trzeba to rozszerzyć i droga jest znana: rozpoznawanie adresu
przepisu w treści opiera się dziś na słowniku skrótów (`uslugi/zapytania/skroty.py`,
`wspolne.alias_skrotu`) i ten słownik zna kodeksy, a nie zna trzech tysięcy ustaw
szczegółowych. Uzupełnienie polega na wygenerowaniu aliasów z tytułów aktów w mocy
(mamy 80 031 aktów w mocy z tytułami i kolumną `skrot`), rozszerzeniu rozbioru o postaci
„art. 5 ust. 2 ustawy o [tytuł]" i „art. 5 ustawy z dnia [data] o [tytuł]" i ponownym
przejściu przez korpus. Drugi brak: nie wiemy, **po co** sąd powołał przepis — jako podstawę
rozstrzygnięcia czy jako tło. Kolumna `przepis_glowny_id` częściowo to rozstrzyga
(1 942 731 orzeczeń), ale tylko dla jednego przepisu na orzeczenie.

**Jak zbudować.** Warstwa danych: rozszerzony bieg rozpoznawania adresów, pisany w schemacie
`_budowa` i wchodzący na produkcję przemianowaniem, plus zmaterializowana tabela
współwystępowania przepisów liczona samozłączeniem po `orzeczenie_nr` z progiem
minimalnej liczby wspólnych wystąpień (proponuję pięćdziesiąt, żeby odciąć szum) i miarą
skojarzenia — wystarczy zwykły iloraz szans, nie ma po co wymyślać nic mądrzejszego.
Warstwa logiki: punkt usługi zapytań zwracający dla identyfikatora jednostki komplet
statystyk, listę orzeczeń posortowaną po `cytowan`, tezy przypięte przez `norma_tezy`
i listę przepisów współwystępujących. Warstwa interfejsu: panel doklejany do widoku
przepisu w serwisie — nie osobny ekran, tylko zakładka przy tekście artykułu, bo tam
użytkownik już jest.

**Pierwsze wydanie.** Licznik powołań z rozbiciem na sądy i lata, lista dziesięciu
najważniejszych orzeczeń wedle stopnia cytowania, tezy przypięte do przepisu, pięć przepisów
najczęściej powoływanych razem. **Na później:** rozbicie powołań na brzmienia przepisu
w czasie (czyli połączenie z produktem 4.10), rozróżnienie podstawy od tła, powołania
w piśmiennictwie.

**Wykonalność.** SQL i agregaty. Rozszerzenie rozpoznawania adresów to praca regułowa
plus pomiar; model niepotrzebny. Bez GPU, bez API.

**Pracochłonność.** Dwa tygodnie na wersję z obecnym pokryciem. Sześć–osiem tygodni
na rozszerzenie pokrycia do, powiedzmy, pięciuset ustaw.

**Bramka odbioru.** Dla wersji pierwszej: sto losowych jednostek z kodeksów, ręczna kontrola,
czy dziesięć pokazanych orzeczeń faktycznie stosuje ten przepis — **próg 95 procent trafności**.
Dla rozszerzenia pokrycia: liczba aktów z rozpoznanymi powołaniami rośnie z 837 do co najmniej
500 ustaw w mocy, przy czym na próbce dwustu ręcznie sprawdzonych powołań z nowo objętych
ustaw trafność nie spada poniżej tej, którą mamy dziś na kodeksach.

---

### 4.4. Danaco Cytowania

**Czym jest.** Graf orzeczeń: czy to orzeczenie jest żywe, kto je cytuje, co ono cytuje
i czy późniejsze orzecznictwo poszło za nim, czy od niego odeszło.

**Dla kogo i po co.** Dla każdego, kto powołuje orzeczenie w piśmie. Powołanie wyroku,
od którego orzecznictwo odeszło pięć lat temu, to wstyd przed sądem i przegrana sprawa.
Dzisiaj sprawdzenie tego to godzina czytania. Produkt daje odpowiedź w sekundę i to jest
dokładnie ten rodzaj funkcji, za który anglosaskie bazy prawnicze biorą największe pieniądze
i którego na polskim rynku nie ma.

**Z czego.** `orzecznictwo.cytowanie` (4 266 733 wiersze, kolumny `pewnosc`, `przeslanka`,
`do_rankingu`), `orzecznictwo.orzeczenie.cytowan` (stopień wejściowy już policzony),
`pismiennictwo.linia` (553 466, w tym 40 096 z flagą `ugruntowana`),
`pismiennictwo.linia_orzeczenie` (4 842 045 przypisań).

**Czego brakuje.** Znaku cytowania. Nie wiemy, czy sąd cytujący aprobuje, dystansuje się,
czy wprost odrzuca pogląd. Kolumna `przeslanka` opisuje sposób rozpoznania cytowania
(„jedyny-wyrok-lub-uchwala", „data-pelna+rodzaj"), a nie jego wydźwięk, i jest wypełniona
tylko w 63 548 wierszach. Brakuje też dat granicznych: żeby powiedzieć „ostatni raz cytowane
w 2011", trzeba dołożyć do grafu daty orzeczeń cytujących, co jest złączeniem, ale
zmaterializowanym, bo liczonym na czterech milionach krawędzi.

**Jak zbudować.** Warstwa danych: zmaterializowany widok `orzecznictwo.profil_cytowania`
z liczbą cytowań, rokiem pierwszego i ostatniego cytowania, liczbą cytowań w ostatnich pięciu
latach, liczbą cytujących sądów wyższej instancji i miarą wpływu. Miara wpływu: nie wymyślajmy
niczego nowego, wystarczy PageRank liczony na grafie skierowanym z wagą krawędzi równą
`pewnosc`. Cztery i ćwierć miliona krawędzi to dla implementacji w Go na dwudziestu czterech
wątkach kwestia minut, nie godzin — to się liczy raz na tydzień w oknie aktualizacji.
Znak cytowania: z każdego orzeczenia cytującego wycinamy zdanie zawierające sygnaturę
i sto znaków przed oraz po; to daje korpus fragmentów, na którym uruchamiamy model językowy
przez API na próbce dziesięciu tysięcy, oznaczamy trzy klasy (aprobata, dystans, neutralne
przywołanie), a potem uczymy na tym prostą głowicę klasyfikacyjną nad osadzeniami BGE-M3,
które liczymy lokalnie. To jest ten sam schemat, który sprawdził się przy autotezach:
drogi model oznacza próbkę, tani model lokalny robi resztę.
Warstwa interfejsu: znacznik przy każdym odsyłaczu do orzeczenia w całym serwisie —
zielony, żółty, czerwony — plus osobny widok historii cytowań z osią czasu.

**Pierwsze wydanie.** Profil cytowania bez znaku: liczba cytowań, żywotność, miara wpływu,
lista cytujących. To już dziś daje ostrzeżenie „to orzeczenie nie było cytowane od jedenastu lat",
a ono samo w sobie jest wartościowe.
**Na później:** znak cytowania, wykrywanie zmiany linii (moment, w którym gęstość cytowań
przenosi się z jednego orzeczenia na drugie), ostrzeżenie „powołujesz orzeczenie, od którego
odeszła uchwała siedmiu sędziów".

**Wykonalność.** Warstwa pierwsza to SQL i jeden bieg PageRanku w Go — całkowicie w naszych
możliwościach. Warstwa znaku wymaga modelu przez API na próbce; koszt jednorazowy i policzalny,
a potem klasyfikacja lokalna na procesorze, wsadowo, w tempie, które przy czterech milionach
fragmentów zajmie kilka dni ciągłej pracy. Da się, ale trzeba to zaplanować jako bieg,
nie jako funkcję.

**Pracochłonność.** Dwa tygodnie na profil cytowania. Dwa miesiące na znak cytowania.

**Bramka odbioru.** Profil: dla pięćdziesięciu orzeczeń o znanej doniosłości (uchwały składu
siedmiu sędziów, orzeczenia TK) miara wpływu musi je plasować w górnym percentylu — jeśli
nie plasuje, miara jest zła. Znak cytowania: trzysta par ocenionych ręcznie przez prawnika,
odbieramy przy **trafności nie niższej niż 0,85 dla klasy „dystans"**, bo to klasa kosztowna
w pomyłce, i przy jawnym oznaczaniu przypadków niepewnych jako niepewne zamiast zgadywania.

---

### 4.5. Danaco Zmiany

**Czym jest.** Monitoring: powiadomienie o tym, że zmienił się przepis, który klient śledzi,
wraz z pokazaniem, co dokładnie się zmieniło i co z tego wynika.

**Dla kogo i po co.** Dla działów compliance, dla biur rachunkowych, dla urzędów, dla
kancelarii obsługujących stałych klientów. To jest produkt, który konkurencja ma
(Legal Alert, TAX Alert, LEX Alert Urzędowy) i który sprzedaje się dobrze, bo kupuje go nie
prawnik, tylko dyrektor, który boi się kary. Oszczędność: etat młodszego prawnika, który dziś
przegląda Dziennik Ustaw.

**Z czego.** `akty.brzmienie` (2 265 658 z flagą `obowiazuje` i kolumną `akt_zmieniajacy`),
`akty.powiazanie_aktu` (87 330 wierszy, z czego 75 073 o roli „zmienia" i 9 395 „tekst-jednolity"),
`akty.akt` z kolumnami `czy_nowelizowany`, `aktow_zmieniajacych`, `data_ostatniej_nowelizacji`
i — to jest cenne — `najblizsza_nowelizacja_przyszla`, dzięki której da się ostrzegać przed
zmianą, zanim wejdzie w życie. Plus `akty.akt_haslo` (362 516) i `wspolne.haslo_przedmiotowe`
(2 476) do budowania obszarów obserwacji.

**Czego brakuje.** Etapu legislacyjnego przed ogłoszeniem. Widzimy akt po publikacji
w Dzienniku Ustaw, a klient chce wiedzieć o projekcie na etapie Rządowego Centrum Legislacji
albo druku sejmowego. Tego w bazie nie ma i trzeba to pozyskać: RCL i API Sejmu udostępniają
to otwarcie, a katalog `pozyskiwanie/` ma już wzorzec pobieracza, więc jest to rozbudowa,
nie budowa od zera. Brakuje też jednej rzeczy trudniejszej: **skutku zmiany opisanego po ludzku**.
Różnica tekstowa między brzmieniami to nie jest odpowiedź, której oczekuje dyrektor.

**Jak zbudować.** Warstwa danych: tabela obserwacji (kto, co obserwuje — akt, jednostka, hasło
przedmiotowe, gałąź) i tabela zdarzeń zmiany, zasilana biegiem, który po każdym obiegu
aktualizacji porównuje zbiór brzmień obowiązujących z poprzednim pokoleniem. Mechanizm
pokoleń jest w bazie (`wspolne.pokolenie_aktywne`) i to jest dokładnie to, do czego się nadaje.
Warstwa logiki: dla każdej zmiany wyliczamy różnicę tekstową między brzmieniem starym
a nowym na poziomie jednostki redakcyjnej, ustalamy krąg dotkniętych obserwacji i składamy
wiadomość. Opis skutku po ludzku: model przez API, wsadowo, raz na obieg — zmian obowiązujących
przepisów jest rzędu setek tygodniowo, więc koszt jest niewielki i przewidywalny; każdy opis
idzie z cytatem starego i nowego brzmienia obok, żeby dało się sprawdzić.
Warstwa interfejsu: lista obserwacji, kanał wiadomości w serwisie, poczta elektroniczna
z podsumowaniem tygodniowym, kanał RSS dla tych, którzy chcą sobie to wpiąć u siebie.

**Pierwsze wydanie.** Obserwacja aktu i jednostki, wykrycie zmiany brzmienia, różnica
tekstowa, powiadomienie pocztą, ostrzeżenie o nowelizacji przyszłej z kolumny
`najblizsza_nowelizacja_przyszla`. **Na później:** obserwacja po haśle przedmiotowym
i po gałęzi, projekty z RCL i Sejmu, opis skutku po ludzku, powiadamianie o zmianie linii
orzeczniczej (to wymaga produktu 4.4).

**Wykonalność.** Rdzeń to SQL i porównanie pokoleń. Opis skutku to model przez API, wsadowo,
przewidywalnie. Nic tu nie wymaga GPU u nas.

**Pracochłonność.** Trzy tygodnie na rdzeń. Dodatkowe cztery–sześć tygodni na pobieranie
projektów z RCL i Sejmu.

**Bramka odbioru.** Bierzemy trzy zamknięte miesiące i odtwarzamy, co system by wysłał.
Porównujemy z rzeczywistą listą nowelizacji w tym okresie. Odbieramy przy **zerowej liczbie
zmian przeoczonych** dla ustaw w mocy — to jest produkt, w którym przeoczenie jest błędem
nieakceptowalnym, a fałszywy alarm tylko uciążliwym — i przy udziale fałszywych alarmów
poniżej pięciu procent.

---

### 4.6. Danaco Prawo Miejscowe

**Czym jest.** Uchwały rad gmin, zarządzenia wójtów, akty prawa miejscowego wojewodów —
przeszukiwalne, z przypisaniem do jednostki terytorialnej i z informacją o obowiązywaniu.

**Dla kogo i po co.** Dla gmin i powiatów (potrzebują wzorców uchwał innych gmin i pewności,
że ich uchwała nie zostanie uchylona przez wojewodę), dla kancelarii obsługujących samorząd,
dla deweloperów i firm budowlanych (plany miejscowe, opłaty), dla obywateli. To jest obszar,
w którym konkurencja jest słaba, bo zbieranie tego materiału jest żmudne i nikomu się nie
chciało. Nam się chciało: **1 680 172 akty miejscowe** leżą w `prawo_miejscowe_budowa`.

**Z czego.** `prawo_miejscowe_budowa.akt_miejscowy` (1 680 172, z polami województwo, rok,
pozycja, publikator, typ, organ, przedmiot, `jednostka_teryt`, `poziom_obowiazywania`,
`stan_prawny` z pewnością i datą), `prawo_miejscowe_budowa.tekst_aktu` (15 GB),
`prawo_miejscowe_budowa.jednostka_redakcyjna` (17 GB — czyli rozbiór redakcyjny już jest),
`podstawa_prawna`, `organ`, `miejscowosc` (101 242), `jednostka_terytorialna` (2 875).

**Czego brakuje.** Nie tyle danych, ile domknięcia. Dokumentacja projektu ma osobny plik
opisie wstrzymania z 16.09 (skasowany 18.09), więc bieg był świadomie zatrzymany i trzeba wiedzieć,
dlaczego, zanim się go wznowi. Brakuje wektorów — prawo miejscowe nie ma swojej kolekcji
w Qdrancie. Brakuje też, i to jest najtrudniejsze, wiarygodnej informacji o uchyleniu:
uchwała gminna bywa uchylana rozstrzygnięciem nadzorczym wojewody albo wyrokiem sądu
administracyjnego, a te dane są rozproszone. Mamy jednak 1 603 670 orzeczeń administracyjnych,
więc część uchyleń da się wyprowadzić z naszego własnego orzecznictwa przez powołania.

**Jak zbudować.** Warstwa danych: dokończenie biegu budowy prawa miejscowego (zasięg zbioru i drogi
pozyskania: `dokumentacja/ZRODLA-KANALY.md`), wejście na produkcję do schematu `prawo_miejscowe`
przemianowaniem, wektoryzacja do nowej kolekcji `lex_miejscowe` — przy 1,68 miliona aktów
i osadzeniach BGE-M3 przez ONNX na procesorze trzeba to potraktować jako bieg wielodniowy,
a nie jako operację jednego popołudnia, i zawęzić do aktów obowiązujących.
Warstwa logiki: wyszukiwanie z obowiązkowym filtrem terytorialnym, bo bez niego wynik jest
bezużyteczny — nikogo nie interesuje uchwała o opłacie targowej w gminie oddalonej o pół
kraju, chyba że szuka wzorca, i wtedy filtr trzeba świadomie zdjąć.
Warstwa interfejsu: wybór jednostki terytorialnej najpierw, wyszukiwanie potem;
osobny tryb „pokaż, jak to rozwiązały inne gminy", który jest odwrotnością filtru
i który uważam za funkcję sprzedażową tego produktu.

**Pierwsze wydanie.** Akty obowiązujące, wyszukiwanie pełnotekstowe z filtrem terytorialnym,
tryb porównania między gminami, odsyłacz do PDF-u źródłowego.
**Na później:** wektory, uchylenia z rozstrzygnięć nadzorczych, plany miejscowe z warstwą
mapową, powiązanie uchwały z podstawą ustawową.

**Wykonalność.** Rdzeń to przeniesienie z budowy na produkcję i indeks pełnotekstowy — mamy
już indeks GIN ze słownikiem polskim. Wektory wymagają czasu procesora, nie nowego sprzętu.

**Pracochłonność.** Cztery–sześć tygodni do wejścia na produkcję z wyszukiwaniem
pełnotekstowym, przy założeniu, że powód wstrzymania biegu nie okaże się poważny.
Wektory to dodatkowe kilka tygodni czasu maszynowego, który biegnie w tle.

**Bramka odbioru.** Dla stu losowych gmin z całej Polski sprawdzamy, czy w bazie jest komplet
uchwał opublikowanych w dzienniku wojewódzkim za rok 2024 — **próg kompletności 95 procent**.
Sprawdzamy też sto losowych aktów pod kątem zgodności nagłówka (organ, data, przedmiot)
ze źródłowym PDF-em — **próg 98 procent**.

---

### 4.7. Danaco Prawo Europejskie

**Czym jest.** Rozporządzenia, dyrektywy i decyzje Unii z tekstem i rozbiorem redakcyjnym,
wraz z orzecznictwem Trybunału Sprawiedliwości i z wyszukiwaniem po deskryptorach EuroVoc.

**Dla kogo i po co.** Dla wszystkich pracujących na prawie regulowanym unijnie: ochrona
danych, zamówienia publiczne, ochrona środowiska, prawo bankowe, transport, rolnictwo,
farmacja. Problem, który rozwiązuje: prawnik czyta polski przepis i nie wie, że jest on
wdrożeniem dyrektywy, której wykładnia w Luksemburgu przesądza sprawę. Odwrotnie też —
czyta wyrok TSUE i nie wie, którego polskiego przepisu on dotyka. Konkurent sprzedaje
LEX Prawo Europejskie jako jedyny kompleksowy produkt na rynku; mamy czym to podważyć,
ale najpierw trzeba dociągnąć treści.

**Z czego.** `prawo_ue_budowa.akt_ue` (108 209 pozycji z numerem CELEX, sektorem, rodzajem,
wersją skonsolidowaną i datą konsolidacji), `prawo_ue_budowa.tekst_aktu` (108 209 — komplet,
2,5 GB), `prawo_ue_budowa.jednostka_ue` (583 394 jednostki na 79 709 aktach),
`prawo_ue_budowa.deskryptor_eurovoc` (667 897), `prawo_ue_budowa.powiazanie_ue` (310 883),
`prawo_ue_budowa.odeslanie_polskie` (42 936). Plus 18 019 wyroków TSUE z treścią
i 9 576 orzeczeń ETPCz w tabeli orzeczeń.

**Czego brakuje.** Trzech czwartych korpusu. W wykazach na dysku jest 421 255 pozycji CELEX,
w bazie 108 209. Brakuje w szczególności sektora 6 (orzecznictwo, 102 803 pozycje w wykazie
wobec 18 019 wyroków w bazie) oraz uzupełnienia sektora 3 (101 214 w wykazie wobec 69 882
w bazie). Katalog `zrodla_biblioteka/prawo-ue-cellar` jest pusty — pobieranie treści aktów
z repozytorium CELLAR nie ruszyło. Dla orzecznictwa TSUE jest lepiej: w
`zrodla_biblioteka/orzecznictwo/tsue-cellar` leży 19 591 plików, 1,9 GB, więc dociąg jest w toku.
Brakuje też wektorów — prawo unijne nie ma kolekcji w Qdrancie.

Skąd to wziąć: z repozytorium CELLAR Urzędu Publikacji Unii Europejskiej, przez punkt
SPARQL i pobieranie treści po identyfikatorze CELEX. W katalogu `pozyskiwanie/eurlex/`
stoi już plik `dociag_ue_sparql.py`, więc pobieracz jest zaczęty i nie budujemy od zera.
Materiał jest otwarty i wolny od opłat licencyjnych, co jest rzadką i miłą okolicznością.

**Jak zbudować.** Warstwa danych: dokończenie pobierania treści z CELLAR-a wedle wykazu
421 255 pozycji, z podziałem na bieg dla sektorów użytkowych (3, 0, 2, 1 — czyli prawo,
które ktoś realnie stosuje) i osobny, późniejszy bieg dla sektorów 5 i 9 (prace
przygotowawcze i pytania parlamentarne, wartość głównie badawcza). Potem wejście
z `prawo_ue_budowa` na produkcję przemianowaniem schematu. Dowiązanie orzeczeń TSUE
do aktów unijnych po numerze CELEX występującym w treści wyroku — wzorzec CELEX jest
regularny i rozpoznaje się go wyrażeniem regularnym, bez modelu.
Warstwa logiki: dwukierunkowy punkt „co to wdraża" i „co to wdraża u nas" oparty na tabeli
odesłań, wyszukiwanie po deskryptorach EuroVoc (667 897 deskryptorów to gotowa taksonomia
tematyczna, której nie trzeba wymyślać), obsługa wersji skonsolidowanych — 21 445 tekstów
skonsolidowanych oznacza, że da się pokazać rozporządzenie w brzmieniu na dzień, podobnie
jak w produkcie 4.10 dla prawa polskiego.
Warstwa interfejsu: przy polskim przepisie zakładka „podstawa unijna", przy akcie unijnym
zakładka „wdrożenia w Polsce" i zakładka „orzecznictwo Trybunału".

**Pierwsze wydanie.** To, co już jest w bazie — 108 209 aktów z tekstem, rozbiór redakcyjny,
wyszukiwanie pełnotekstowe, EuroVoc, odesłania polskie w obecnym zakresie, dowiązanie TSUE
po CELEX-ie. To jest produkt gotowy do wydania po przeniesieniu, bez czekania na dociąg.
**Na później:** dociąg pozostałych sektorów z CELLAR-a, wektory, wersje skonsolidowane
z suwakiem daty, wykrywanie niezgodności wdrożenia — tego ostatniego bym nie obiecywał,
bo to jest ocena prawna, nie zapytanie.

**Wykonalność.** Przeniesienie i reguły — całkowicie w naszych możliwościach, bez modeli.
Dociąg z CELLAR-a to praca sieciowa i dyskowa, nie obliczeniowa; ograniczeniem jest tempo,
na jakie pozwala serwer Urzędu Publikacji, i to trzeba zmierzyć przed obietnicą terminu.

**Pracochłonność.** Trzy–cztery tygodnie na wejście tego, co już mamy. Dociąg pozostałych
sektorów — dwa–trzy miesiące czasu kalendarzowego, przy niewielkim udziale czasu człowieka,
bo to bieg w tle.

**Bramka odbioru.** Dla dwustu losowych aktów unijnych z bazy sprawdzamy zgodność tekstu
z serwisem EUR-Lex — **próg 99 procent**, bo to jest kopia cudzego dokumentu i albo się
zgadza, albo jest wadliwa. Dla dwustu losowych wyroków TSUE system musi wskazać akt unijny,
którego dotyczą — **próg 95 procent**. Dla dociągu: liczba aktów sektorów 0, 1, 2 i 3
z tekstem rośnie ze 105 446 do co najmniej 90 procent tego, co niesie wykaz dla tych sektorów.

---

### 4.8. Danaco Dostęp

**Czym jest.** Programowy dostęp do całej bazy: punkt API i zrzuty hurtowe, sprzedawane
na abonament wedle liczby zapytań.

**Dla kogo i po co.** Dla firm LegalTech, które dziś budują sobie korpus prawa same i robią
to źle. Dla uczelni i zespołów badawczych. Dla dużych działów prawnych, które chcą wpiąć
prawo we własne systemy. Dla integratorów systemów kancelaryjnych. To jest produkt
o najwyższej marży w całym portfolio, bo nie wymaga interfejsu, wsparcia ani szkoleń,
a jednocześnie buduje zależność: kto raz zbuduje swoją aplikację na naszym API, nie odejdzie.
Konkurencja tego nie sprzedaje — LEX API IPG dotyczy danych gospodarczych, nie treści prawa.

**Z czego.** Ze wszystkiego. Kluczowa jest tabela `wspolne.indeks` (19 322 530 wierszy
z `adres_trwaly` i etykietą) — to jest gotowy system trwałych identyfikatorów, bez którego
nie ma sensownego API, bo klient musi mieć pewność, że adres, który zapisał u siebie,
będzie działał za rok.

**Czego brakuje.** Warstwy technicznej dostępu: uwierzytelniania kluczem, ograniczania
tempa zapytań, liczenia zużycia i rozliczania. Nic z tego nie jest trudne, ale nic z tego
nie istnieje. Brakuje też rozstrzygnięcia licencyjnego, i to jest brak poważniejszy niż
techniczny: część zasobu — komentarze, tezy z bazy zastanej, piśmiennictwo — ma kolumnę
`licencja` i przed uruchomieniem API ktoś musi przejść przez to pole i rozstrzygnąć, co wolno
oddać dalej. Akty i orzeczenia to materiał publiczny, więc rdzeń jest bezpieczny; obudowa
niekoniecznie.

**Jak zbudować.** Warstwa danych: żadnej nowej, tylko widoki ograniczające do tego, co wolno
udostępniać, oparte na kolumnie `licencja`. Warstwa logiki: usługa w Go przed usługą zapytań,
trzymająca klucze, licznik zużycia i ograniczenie tempa; Go, nie Python, bo to warstwa,
która ma wytrzymać ruch, a nie liczyć. Punkty: pobranie aktu, pobranie jednostki z brzmieniami,
wyszukiwanie dosłowne, wyszukiwanie wektorowe, pobranie orzeczenia, powołania przepisu,
profil cytowania, właściwość miejscowa. Warstwa interfejsu: dokumentacja z przykładami
i panel klienta z kluczem i licznikiem — nic więcej.
Osobno zrzuty hurtowe: raz na miesiąc paczka JSONL na dysku sieciowym, dla tych, którzy
chcą całość i nie chcą pytać milion razy.

**Pierwsze wydanie.** Pięć punktów (akt, jednostka, orzeczenie, wyszukiwanie dosłowne,
powołania), klucz, ograniczenie tempa, licznik, dokumentacja. **Na później:** wyszukiwanie
wektorowe (droższe, więc osobno taryfikowane), zrzuty hurtowe, kanał zmian dla klientów
utrzymujących własną kopię.

**Wykonalność.** Bardzo dobra. To jest warstwa nad czymś, co już działa.

**Pracochłonność.** Trzy–cztery tygodnie na wersję pierwszą, przy założeniu, że przegląd
licencji zrobi ktoś równolegle.

**Bramka odbioru.** Test obciążeniowy narzędziem k6: **sto zapytań na sekundę przy medianie
odpowiedzi poniżej 200 milisekund** dla punktów odczytowych i poniżej dwóch sekund dla
wyszukiwania wektorowego. Plus wymóg twardszy: każdy adres trwały zwrócony przez API musi
dać ten sam obiekt po odświeżeniu pokolenia bazy — sprawdzane automatycznie po każdym obiegu
aktualizacji na próbce dziesięciu tysięcy adresów.

---

### 4.9. Danaco Odpowiedź

**Czym jest.** Wyszukiwanie, które odpowiada zdaniem i podpiera każde zdanie cytatem
z przepisu albo orzeczenia, z odsyłaczem, który da się kliknąć i sprawdzić.

**Dla kogo i po co.** Dla wszystkich. To jest dziś warunek wejścia na rynek, nie przewaga —
Wolters ma LEX Expert AI i klient będzie o to pytał na pierwszym spotkaniu. Oszczędność:
prawnik zadaje pytanie po ludzku, zamiast układać zapytanie z operatorów.

**Z czego.** Kolekcje Qdranta `lex_przepisy_trzy` (90 043 punkty, trzy wektory: akt, numer,
tytuł), `lex_przepisy_rozczl` (90 043, wektory: numer, treść 110, treść 150),
`lex_akty` (155 039), `lex_tezy_v3` (147 003), indeks GIN ze słownikiem polskim,
złożenie torów przez RRF, które już jest zbudowane w `uslugi/zapytania/rrf.py`,
oraz reranker lokalny.

**Czego brakuje.** Modelu generującego odpowiedź. Nie mamy GPU, więc duży model językowy
działa u nas wyłącznie przez API zewnętrzne. To jest koszt zmienny rosnący z ruchem
i trzeba to policzyć przed obietnicą cenową, a nie po. Brakuje też pokrycia wektorowego:
kolekcje przepisów mają 90 043 punkty przy 1 966 570 jednostkach w bazie, więc zwektoryzowana
jest niecała jedna dwudziesta zasobu. To jest luka, którą trzeba domknąć, zanim się ten
produkt ogłosi, bo inaczej odpowiedzi będą pewne siebie i niepełne, co jest najgorszą
możliwą kombinacją.

**Jak zbudować.** Warstwa danych: dokończenie wektoryzacji jednostek redakcyjnych aktów
w mocy — to jest bieg na procesorze, wielodniowy, i należy go zaplanować jako taki;
doświadczenie z liczenia wektorów `lex_przepisy_v2` na dziesięciu podach RunPod (opis
skasowany 18.09) mówi, że przy większej skali opłaca się wynająć pody. Warstwa logiki: pobranie kandydatów dwoma torami, złożenie przez RRF,
przestawienie rerankerem lokalnie, zbudowanie okna kontekstu i jedno wywołanie modelu przez
API z twardym poleceniem, że każde zdanie odpowiedzi ma nieść odsyłacz do źródła, a brak
podstawy w materiale ma skutkować odpowiedzią „nie znalazłem". Nad tym bramka sprawdzająca
maszynowo, czy każdy cytat w odpowiedzi faktycznie występuje w przywołanym dokumencie —
mamy już taki mechanizm przy autotezach, bramka pokrycia cytatem, i to jest dokładnie to
samo zadanie. Warstwa interfejsu: pole pytania, odpowiedź z odsyłaczami w tekście,
pod spodem lista dokumentów, z których powstała, i przycisk „pokaż samo wyszukiwanie"
dla tych, którzy modelowi nie ufają — a jest ich wśród prawników więcej, niż się sądzi.

**Pierwsze wydanie.** Odpowiedź na pytanie o treść przepisu i o jego wykładnię, oparta
na przepisach w mocy i tezach, z obowiązkowymi odsyłaczami i bramką cytatu.
**Na później:** pytania o stan faktyczny, rozmowa wieloturowa, odpowiedzi opierające się
na orzecznictwie pierwszej instancji, zapamiętywanie kontekstu sprawy.

**Wykonalność.** Pobieranie i przestawianie — u nas, lokalnie, na procesorze, i to działa.
Generowanie — wyłącznie przez API, z kosztem rosnącym z ruchem. To jest jedyny produkt
w tym dokumencie, którego marża zależy od cudzego cennika, i trzeba to wiedzieć.

**Pracochłonność.** Sześć–osiem tygodni, z czego połowa to dokończenie wektoryzacji.

**Bramka odbioru.** Zestaw dwustu pytań ułożonych przez prawnika, z odpowiedziami wzorcowymi.
Odbieramy, gdy **90 procent odpowiedzi jest merytorycznie poprawnych**, gdy **100 procent
cytatów przechodzi bramkę pokrycia** (cytat musi dosłownie występować w źródle) i gdy
na dwudziestu pytaniach celowo wykraczających poza zasób system odpowiada „nie znalazłem"
w co najmniej osiemnastu przypadkach. Ten ostatni próg jest ważniejszy od pierwszego.

---

### 4.10. Danaco Wersje

**Czym jest.** Przepis w czasie: jak brzmiał w danym dniu, co go zmieniło, i które
orzeczenia zapadły pod którym brzmieniem.

**Dla kogo i po co.** Dla każdego, kto prowadzi sprawę o zdarzenie sprzed lat — a więc
praktycznie dla każdego procesualisty, dla doradców podatkowych rozliczających lata ubiegłe,
dla obrońców w sprawach karnych, gdzie ustawa względniejsza rozstrzyga. Problem: prawnik
znajduje wyrok z 2015 roku, cytuje go, i nie zauważa, że artykuł zmieniono w 2018.
To jest błąd kosztowny i powszechny. Oszczędność: eliminacja całej klasy pomyłek plus
kwadrans na każdym sprawdzeniu stanu prawnego na datę.

**Z czego.** `akty.brzmienie` (2 265 658 wierszy z flagą `obowiazuje`, źródłem, pewnością
i kolumną `akt_zmieniajacy`), `akty.jednostka` (1 966 570), `akty.powiazanie_aktu`
(75 073 relacje „zmienia"), `orzecznictwo.orzeczenie.data_orzeczenia`,
`orzecznictwo.powolanie`.

**Czego brakuje.** Dat granicznych obowiązywania brzmienia. Tabela ma flagę `obowiazuje`,
a nie parę dat „od–do". Bez tych dat nie da się odpowiedzieć na pytanie „jak brzmiał ten
artykuł 3 marca 2017". Trzeba je wyprowadzić: dla każdego brzmienia znamy akt zmieniający,
a dla aktu zmieniającego znamy `wejscie_w_zycie` — więc datę początkową da się wyliczyć
złączeniem, a datę końcową jako datę początkową brzmienia następnego. To jest wykonalne
i to jest, moim zdaniem, najbardziej niedoszacowany zasób w całej bazie.
**Uwaga ostrzegawcza:** dopisanie kolumn dat do tabeli brzmień to jest dokładnie ten rodzaj
zmiany, przed którym ostrzega `CLAUDE.md` i wpis w pamięci o `ALTER TABLE ... GENERATED` —
na tabeli o 5,5 GB przepisanie zamknie usługę na kilkadziesiąt minut. Robi się to w schemacie
budowy albo tabelą poboczną, nigdy przepisaniem żywej tabeli.

**Jak zbudować.** Warstwa danych: tabela poboczna `akty.brzmienie_okres` z identyfikatorem
brzmienia i parą dat, budowana biegiem, plus indeks po jednostce i dacie. Warstwa logiki:
funkcja „tekst jednostki na dzień" i funkcja odwrotna „które brzmienie obowiązywało w dniu
orzeczenia" — ta druga, złączona z tabelą powołań, daje najciekawszy wynik: przypisanie
każdego z 12,66 miliona powołań do konkretnego brzmienia przepisu, a stąd ostrzeżenie
„to orzeczenie zapadło pod poprzednim brzmieniem". Tego nie ma nikt.
Warstwa interfejsu: suwak daty przy tekście przepisu, podświetlenie zmienionych fragmentów
między brzmieniami i znacznik przy każdym orzeczeniu na liście.

**Pierwsze wydanie.** Tekst jednostki na wskazany dzień, lista brzmień z datami,
różnica między dwoma brzmieniami. **Na później:** przypisanie powołań do brzmień,
ostrzeżenie o nieaktualności orzeczenia, widok „co się zmieniło w tym akcie przez dwadzieścia lat".

**Wykonalność.** Wyłącznie SQL, przy zachowaniu ostrożności opisanej wyżej. Zero modeli.

**Pracochłonność.** Trzy tygodnie na wyliczenie dat i funkcje podstawowe. Dwa tygodnie
na przypisanie powołań do brzmień.

**Bramka odbioru.** Dwieście losowych par jednostka–data, sprawdzenie ręczne wobec
Internetowego Systemu Aktów Prawnych — **próg 99 procent**, bo to jest funkcja, w której
błąd jest błędem w poradzie prawnej. Dodatkowo test spójności maszynowej: dla żadnej
jednostki okresy obowiązywania brzmień nie mogą się nakładać ani zostawiać dziury.

---

### 4.11. Danaco Biblioteka

**Czym jest.** Repozytorium dokumentów klienta — umów, regulaminów, decyzji, wzorów pism —
zakotwiczone w naszych przepisach, z automatycznym powiadomieniem, gdy powołany w dokumencie
przepis się zmienia.

**Dla kogo i po co.** Dla działów prawnych i kancelarii z dużym portfelem wzorów.
Problem: firma ma trzysta umów wzorcowych, każda powołuje kilkanaście przepisów, i nikt
nie wie, które z nich zdezaktualizowała ostatnia nowelizacja. Dzisiaj odpowiedź brzmi
„przejrzyjmy to raz na rok" i kosztuje tygodnie pracy. Produkt zamienia to w listę
dwudziestu dokumentów do poprawy.

**Z czego.** `akty.brzmienie`, `akty.jednostka`, `wspolne.indeks` (adresy trwałe),
mechanizm rozpoznawania adresów przepisu z `uslugi/zapytania/rozbior.py` i `skroty.py`,
oraz — i to jest przewaga nad konkurentem — `orzecznictwo.powolanie`, dzięki której
dokument klienta dostaje nie tylko ostrzeżenie o zmianie, ale też podpowiedź, jak sądy
ten przepis stosują.

**Czego brakuje.** Całej warstwy przechowywania dokumentów klienta: kont, uprawnień,
szyfrowania, kopii, rozdzielenia danych między klientami. To nie jest praca na bazie
prawa, to jest budowa aplikacji wielodostępnej i trzeba to policzyć uczciwie.
Brakuje też odczytu formatów — ale tu mamy Tikę i LibreOffice na serwerze, więc wyciągnięcie
tekstu z dokumentu Worda albo PDF-u jest rozwiązane.

**Jak zbudować.** Warstwa danych: osobny schemat na dokumenty klientów z rozdzieleniem
po identyfikatorze klienta, plus tabela zakotwiczeń dokument–jednostka.
Warstwa logiki: przy wgraniu dokumentu wyciągamy tekst Tiką, przepuszczamy przez rozbiór
adresów przepisu, zapisujemy zakotwiczenia; przy każdym obiegu aktualizacji sprawdzamy,
czy któreś zakotwiczenie wskazuje na jednostkę o zmienionym brzmieniu.
To jest w istocie ten sam mechanizm, co w produkcie 4.5, tylko wejściem nie jest lista
obserwacji, a zbiór zakotwiczeń.
Warstwa interfejsu: wgrywanie, lista dokumentów ze znacznikiem aktualności, widok dokumentu
z podświetlonymi powołaniami i panelem przepisu obok.

**Pierwsze wydanie.** Wgrywanie dokumentów w formatach Worda i PDF, rozpoznawanie powołań,
znacznik aktualności, powiadomienie o zmianie. **Na później:** wersjonowanie dokumentów,
praca zespołowa, podpowiedź brzmienia zastępczego przy zmianie przepisu, wykrywanie
niezgodności między dokumentem a aktualnym orzecznictwem.

**Wykonalność.** Rozpoznawanie powołań mamy. Reszta to zwykła aplikacja. Bez modeli,
bez GPU. Największe ryzyko nie jest techniczne, tylko prawne: przechowywanie dokumentów
klienta oznacza przetwarzanie danych osobowych i wymaga umów powierzenia.

**Pracochłonność.** Sześć–osiem tygodni, głównie na warstwę wielodostępną.

**Bramka odbioru.** Sto dokumentów rzeczywistych (umowy, regulaminy, decyzje).
Rozpoznanie powołań: **czułość nie niższa niż 0,90** przy precyzji nie niższej niż 0,95.
Test rozdzielenia klientów: próba dostępu do dokumentu cudzego klienta musi zawieść
w stu przypadkach na sto — to jest bramka zero-jedynkowa i bez niej nie wolno tego wydać.

---

### 4.12. Danaco Prawo Międzynarodowe

**Czym jest.** Umowy międzynarodowe wiążące Polskę, pokazane jako jeden byt: tekst umowy,
ustawa ratyfikacyjna, oświadczenie rządowe, data wejścia w życie, zakres zastrzeżeń
i stan obowiązywania.

**Dla kogo i po co.** Dla prawników zajmujących się obrotem transgranicznym, dla doradców
podatkowych (umowy o unikaniu podwójnego opodatkowania), dla kancelarii rodzinnych
(konwencje o uprowadzeniu dziecka, alimenty), dla administracji, dla pełnomocników
w sprawach przed ETPCz. Problem jest realny i kosztowny: żeby dziś ustalić, czy i od kiedy
konkretna konwencja wiąże Polskę, trzeba znaleźć trzy albo cztery osobne pozycje w Dzienniku
Ustaw i samodzielnie je zestawić. Prawnik robi to w kwadrans i myli się częściej, niż
przyznaje. Produkt daje odpowiedź w jednym widoku.

**Z czego.** `akty.akt` — 1 778 pozycji typu „Umowa międzynarodowa", 656 konwencji,
266 protokołów, 82 traktaty oraz 6 534 oświadczenia rządowe; kolumny `data_aktu`,
`wejscie_w_zycie`, `w_mocy`, `tytul`. `akty.powiazanie_aktu` (87 330 relacji) jako
mechanizm wiązania. Dziedzina „Prawo międzynarodowe" obejmująca 15 698 aktów i gałąź
„Międzynarodowe i europejskie" z 27 596 orzeczeniami. Do tego 9 576 orzeczeń ETPCz
(8 679 z treścią) i sektor 2 CELEX-u — 10 309 umów międzynarodowych zawartych przez Unię,
które wiążą Polskę bez osobnej ratyfikacji i o których prawnicy zapominają najczęściej.

**Czego brakuje.** Samego związania. Trzy dokumenty składające się na jedną umowę leżą
w bazie obok siebie jako trzy niepowiązane akty — relacja ich nie łączy, bo
`akty.powiazanie_aktu` zna role „zmienia", „tekst-jednolity" i „wydany-na-podstawie",
a nie zna roli „ratyfikuje" ani „ogłasza wejście w życie". Brakuje też listy stron umowy
i zastrzeżeń zgłoszonych przez Polskę — tego w Dzienniku Ustaw nie ma w postaci nadającej
się do zliczania i trzeba by to brać z depozytariusza (Organizacja Narodów Zjednoczonych,
Rada Europy, Ministerstwo Spraw Zagranicznych). Na pierwsze wydanie bym tego nie brał
i powiedziałbym wprost, że produkt pokazuje stan ogłoszenia w Polsce, a nie stan
traktatowy u depozytariusza.

**Jak zbudować.** Warstwa danych: bieg wiążący, dopisujący do `akty.powiazanie_aktu` dwie
nowe role. Rozpoznanie jest regułowe i wyjątkowo wdzięczne, bo oświadczenia rządowe mają
sformalizowany tytuł w rodzaju „Oświadczenie rządowe z dnia [data] w sprawie mocy
obowiązującej [nazwa umowy] sporządzonej w [miejsce] dnia [data]" — z tego tytułu wyciąga
się nazwę i datę umowy, a potem dopasowuje do tytułu aktu umownego. Przy 6 534
oświadczeniach i 2 782 aktach umownych to jest zadanie na wyrażenia regularne plus kolejka
ręczna dla reszty; mechanizm kolejki ręcznej w bazie już działa. Wynik zapisujemy w schemacie
budowy i wchodzimy przemianowaniem, jak wszystko inne.
Warstwa logiki: widok zbiorczy umowy zwracający komplet dokumentów, datę wejścia w życie
wobec Polski, stan obowiązywania i powiązane orzecznictwo ETPCz oraz TSUE.
Warstwa interfejsu: jedna karta umowy zamiast trzech pozycji na liście wyników,
z rozwijanymi sekcjami na tekst, ratyfikację i ogłoszenie.

**Pierwsze wydanie.** Związanie umowy z oświadczeniem rządowym, karta umowy z datą wejścia
w życie, wykaz umów wedle dziedziny, wyszukiwanie pełnotekstowe po tekstach umów.
**Na później:** ustawy ratyfikacyjne jako trzeci element wiązki, umowy międzynarodowe Unii
z sektora 2 CELEX-u jako osobna warstwa, wypowiedzenia i zmiany umów, strony i zastrzeżenia
z danych depozytariusza.

**Wykonalność.** Reguły i SQL. Zero modeli, zero GPU, zero nowych źródeł. To jest,
po Właściwości, drugi najtańszy produkt w tym dokumencie — i jedyny, który powstaje
wyłącznie z uporządkowania tego, co już leży w bazie.

**Pracochłonność.** Dwa–trzy tygodnie, z czego znaczna część to rozstrzyganie ręczne
przypadków, w których tytuł oświadczenia nie daje się dopasować.

**Bramka odbioru.** Bierzemy sto umów międzynarodowych ogłoszonych w latach 1990–2026
i sprawdzamy ręcznie, czy system wiąże je z właściwym oświadczeniem rządowym i podaje
właściwą datę wejścia w życie wobec Polski — **próg 98 procent**, przy czym wiązanie błędne
(umowa związana z cudzym oświadczeniem) liczy się podwójnie i jego udział nie może
przekroczyć jednego procenta. Nierozstrzygnięte wolno zostawić jako nierozstrzygnięte
i trzeba je pokazywać jako takie.

---

### 4.13. Danaco Transpozycja

**Czym jest.** Mapa w obie strony między dyrektywami unijnymi a polskimi przepisami, które
je wdrażają — zbudowana nie z opracowań redakcyjnych, tylko z urzędowego rejestru krajowych
środków wykonawczych, który Unia prowadzi jako sektor 7 nomenklatury CELEX.

**Dla kogo i po co.** Dla wszystkich, którzy pracują na prawie zharmonizowanym, czyli
dla większości prawa gospodarczego, i dla trzech grup, które zapłacą za to najwięcej:
dla działów compliance w firmach regulowanych, dla legislatorów w ministerstwach
i dla pełnomocników prowadzących spory, w których podnosi się zarzut niezgodności prawa
krajowego z dyrektywą albo bezpośredniego skutku dyrektywy. Problem: żeby dziś ustalić,
którą dyrektywę wdraża konkretny artykuł polskiej ustawy i czy Trybunał Sprawiedliwości
już się do tej dyrektywy wypowiadał, trzeba przejść przez odnośnik do ustawy, potem
przez EUR-Lex, potem przez wyszukiwarkę orzecznictwa. To jest pół godziny na jedno pytanie.
Produkt zamienia to w jedno kliknięcie i, co ważniejsze, w kierunku odwrotnym — od wyroku
TSUE do listy polskich przepisów, które ten wyrok dotyka — czego dziś nie da się zrobić
w żadnym systemie na polskim rynku.

**Z czego.** `prawo_ue_budowa.odeslanie_polskie` (42 936 wierszy wiążących identyfikator ELI
polskiego aktu z numerem CELEX dyrektywy, wraz z jej datą i tytułem — to jest rdzeń produktu
i on już jest wczytany), wykaz sektora 7 w źródłach (`zrodla_biblioteka/akty-prawne/eurlex-wykazy`,
**16 966 pozycji** krajowych środków wykonawczych), `prawo_ue_budowa.akt_ue` (3 465 dyrektyw),
`akty.akt` (80 031 aktów w mocy z identyfikatorem ELI), `akty.jednostka` (1 966 570),
18 019 wyroków TSUE z treścią, `orzecznictwo.powolanie` (12 661 002) do wyprowadzenia
tego, jak polskie sądy stosują przepis wdrażający.

**Czego brakuje.** Trzech rzeczy i każda jest innego kalibru. Po pierwsze, sektor 7 jest
w wykazach na dysku, ale **nie jest wczytany do bazy** — tabela `akt_ue` nie zawiera ani
jednej pozycji tego sektora. To jest wczytanie pliku TSV, czyli praca na dni.
Po drugie, rejestr unijny wiąże dyrektywę z **całym polskim aktem**, a prawnik chce wiedzieć,
**który artykuł** wdraża który przepis dyrektywy. Zejście na poziom jednostki redakcyjnej
wymaga osobnej roboty i opisuję ją niżej.
Po trzecie, rejestr sektora 7 jest notoryjnie niepełny i spóźniony, bo zasilają go
zgłoszenia państw członkowskich — trzeba to powiedzieć użytkownikowi wprost przy każdym
wyniku, a nie udawać kompletności, której źródło nie ma.

**Jak zbudować.** Warstwa danych: wczytanie sektora 7 z wykazów do
`prawo_ue_budowa.srodek_wykonawczy` z polami CELEX dyrektywy, identyfikator krajowy,
państwo i data zgłoszenia; dla Polski dowiązanie identyfikatora krajowego do `akty.akt`
po ELI — a jeśli ELI się nie zgadza, to po adresie publikacyjnym, który mamy w kolumnie
`adres_publikacyjny`. Złożenie tego z istniejącymi 42 936 odesłaniami polskimi
i uzupełnienie regułowe z odnośników ustawowych: polskie ustawy wdrażające niosą w odnośniku
formułę „Niniejsza ustawa wdraża dyrektywę [numer]", która jest wzorcem regularnym
i którą da się wyciągnąć z tekstów aktów bez modelu.
Zejście na poziom artykułu: tu potrzebny jest model przez API, ale wsadowo i na małym
zbiorze. Dla każdej pary dyrektywa–ustawa bierzemy artykuły dyrektywy (mamy je
w `jednostka_ue`) i artykuły ustawy (w `akty.jednostka` z brzmieniami) i liczymy podobieństwo
osadzeniami BGE-M3 lokalnie — teksty wdrażające są często niemal dosłownym przekładem,
więc samo podobieństwo wektorowe załatwi większość dopasowań. Model przez API rozstrzyga
tylko przypadki niejednoznaczne i sprawdza próbkę kontrolną. To jest ten sam schemat,
który sprawdził się przy autotezach, i tutaj pasuje jeszcze lepiej, bo zadanie jest
w istocie porównawcze, a nie twórcze.
Warstwa logiki: dwa punkty usługi — „co wdraża ten polski przepis" i „co w Polsce wdraża
tę dyrektywę" — oraz punkt trzeci, najciekawszy handlowo: „które polskie przepisy dotyka
ten wyrok TSUE", liczony jako złożenie wyrok → dyrektywa → środki wykonawcze → jednostki.
Warstwa interfejsu: przy polskim artykule pasek „wdraża art. X dyrektywy Y" z odsyłaczem
i ze znacznikiem pewności dopasowania; przy dyrektywie tabela wdrożeń krajowych z Polską
wyróżnioną; przy wyroku TSUE lista dotkniętych polskich przepisów z ostrzeżeniem, że jest
to wynik wyliczony, a nie ocena prawna.

**Pierwsze wydanie.** Mapa na poziomie aktu w obie strony, oparta na 42 936 odesłaniach
i na wczytanym sektorze 7; przejście od wyroku TSUE do polskich aktów; jawne oznaczenie
źródła i kompletności każdego wiązania.
**Na później:** zejście na poziom artykułu, wykrywanie dyrektyw wdrożonych z opóźnieniem
albo niewdrożonych (rejestr zgłoszeń to umożliwia i jest to informacja o dużej wartości
dla legislatora), powiązanie z postępowaniami o naruszenie prowadzonymi przez Komisję —
tych danych nie mamy i trzeba by je brać osobno.

**Wykonalność.** Rdzeń — wczytanie wykazu, złączenia i reguły — bez modelu i bez GPU.
Poziom artykułu — osadzenia BGE-M3 lokalnie na procesorze, co przy 3 465 dyrektywach
i ich jednostkach jest zbiorem małym w naszej skali, plus model przez API na rozstrzygnięcia.
Nic tu nie przekracza naszych ograniczeń.

**Pracochłonność.** Trzy tygodnie na mapę na poziomie aktu. Sześć–osiem tygodni na zejście
na poziom artykułu, przy czym to drugie jest wydaniem osobnym i nie blokuje pierwszego.

**Bramka odbioru.** Dla pięćdziesięciu polskich ustaw, o których wiadomo z odnośnika,
że wdrażają dyrektywy, system musi wskazać właściwą dyrektywę — **próg 90 procent**.
Dla stu wyroków TSUE musi wskazać co najmniej jeden trafny polski przepis, przy czym
trafność ocenia prawnik — **próg 80 procent**, niższy świadomie, bo to jest wynik
wnioskowany przez trzy ogniwa i lepiej postawić uczciwy próg niż zawyżony.
Dla poziomu artykułu: dwieście par ocenionych ręcznie, **precyzja nie niższa niż 0,90**
przy czułości nie niższej niż 0,70 — w tym produkcie fałszywe wskazanie szkodzi bardziej
niż przeoczenie, bo prawnik na nim zbuduje argument.

---

## 5. Rozczłonkowanie handlowe: jak pokroić to na półki

### 5.1. Reguła, która odróżnia półkę od filtru

Wolters sprzedaje trzydzieści siedem półek, z których część jest pusta. My możemy zrobić
to samo, ale proponuję regułę, która nas przed pustką obroni: **półka to filtr treści plus
własne punkty startowe plus co najmniej jedno narzędzie skrojone pod tego odbiorcę.**
Jeśli półka ma tylko filtr, nie sprzedajemy jej osobno, tylko dokładamy do zestawu
podstawowego. To jest różnica, którą klient wyczuwa i która po dwóch latach przekłada się
na odnowienia.

Przez „punkty startowe" rozumiem coś konkretnego: gotowe widoki wejściowe zamiast pustego
pola wyszukiwania. Urzędnik nie zaczyna pracy od pytania, tylko od sprawy, którą ma na biurku.

### 5.2. Osiem półek i to, co je naprawdę odróżnia

**Danaco dla Kancelarii.** Filtr: wszystko. Punkty startowe: gałęzie prawa, kodeksy.
Własne narzędzia: Właściwość, Cytowania, Wersje, Biblioteka. To jest zestaw najbogatszy
i najdroższy. Realna wartość ponad filtr: kancelaria dostaje tu komplet funkcji procesowych,
których nie ma w żadnej innej półce.

**Danaco dla Sądu.** Filtr: orzecznictwo i akty, z naciskiem na własną apelację.
Punkty startowe: wydział użytkownika, repertoria. Własne narzędzia: Statystyka z porównaniem
„mój wydział wobec kraju" i Cytowania. Realna wartość: sędzia jako jedyny dostaje przekrój
własnego sądu i możliwość zobaczenia, czy odstaje. Tego nikt mu dziś nie daje i podejrzewam,
że to jest półka, która sprzeda się najlepiej na słowo.

**Danaco dla Urzędu.** Filtr: prawo administracyjne, orzecznictwo sądów administracyjnych
(1 603 670 pozycji — to jest nasz najmocniejszy zbiór), prawo miejscowe, dzienniki resortowe.
Punkty startowe: rodzaje spraw administracyjnych. Własne narzędzia: Zmiany z obserwacją
po haśle przedmiotowym, Podstawa. Realna wartość: urzędnik pracuje na Kodeksie postępowania
administracyjnego, którego art. 7, 77, 107 i 138 są w pierwszej dziesiątce najczęściej
powoływanych przepisów w Polsce — i właśnie dla nich mamy najgęstsze dane.

**Danaco dla Gminy.** Filtr: prawo miejscowe, ustrój samorządu, orzecznictwo nadzorcze.
Punkty startowe: własna jednostka terytorialna. Własne narzędzia: Prawo Miejscowe z trybem
porównania między gminami. Realna wartość: to jest półka, której konkurencja praktycznie nie
obsługuje, a odbiorców jest 2 477 gmin i każda ma budżet na prawo.

**Danaco dla Księgowości.** Filtr: prawo podatkowe, rachunkowość, ubezpieczenia społeczne.
Punkty startowe: podatki wedle rodzaju, terminy. Własne narzędzia: Zmiany (najważniejsze
w tej grupie, bo prawo podatkowe zmienia się najczęściej), Wersje (bo rozliczenia dotyczą
lat ubiegłych — w tej półce Wersje to nie dodatek, tylko rdzeń).
Czego brakuje: interpretacji podatkowych. W katalogu `pozyskiwanie/interpretacje-2022/`
jest pobieracz Eureki, więc praca jest zaczęta, ale w bazie tego zbioru nie ma i bez niego
ta półka jest słabsza od konkurencyjnej. To trzeba dociągnąć, zanim się tę półkę ogłosi.

**Danaco dla Zamówień Publicznych.** Filtr: prawo zamówień, orzecznictwo Krajowej Izby
Odwoławczej (47 669 pozycji z pełną treścią — mamy komplet). Punkty startowe: etapy
postępowania. Własne narzędzia: Statystyka w odmianie „jak KIO orzeka w tego typu odwołaniach".
Realna wartość: to jest wąska, zamożna i dobrze policzalna grupa odbiorców, a orzecznictwo
KIO jest zbiorem zamkniętym, w którym możemy mieć sto procent pokrycia — rzadka sytuacja,
w której da się obiecać kompletność i dotrzymać słowa.

**Danaco dla Uczelni.** Filtr: wszystko, bez ograniczeń. Punkty startowe: gałęzie, literatura.
Własne narzędzia: Dostęp w odmianie badawczej (zrzuty hurtowe do badań), Cytowania jako
narzędzie analizy. Realna wartość: badacz dostaje dane, nie tylko czytnik — i to jest coś,
czego żadna komercyjna baza w Polsce nie oferuje. Dodatkowo cena akademicka buduje pokolenie
prawników, które zna nasz system z aplikacji. Wolters wie o tym od trzydziestu lat,
stąd LEX Student i LEX Akademia.

**Danaco dla Compliance.** Filtr: prawo unijne, prawo zharmonizowane, ochrona danych,
przeciwdziałanie praniu pieniędzy, prawo bankowe i rynku kapitałowego. Punkty startowe:
obszary regulacyjne. Własne narzędzia: Transpozycja, Prawo Europejskie, Zmiany, Biblioteka.
Realna wartość: to jest jedyna półka, na której odpowiadamy wprost produktowi
LEX Prawo Europejskie, i odpowiadamy mu czymś, czego on nie ma — mapą transpozycji liczoną
z rejestru, a nie pisaną przez redaktora. Odbiorca jest zamożny, a jego alternatywą jest
dziś zatrudnienie prawnika od prawa unijnego na etacie.

**Danaco dla Ochrony Zdrowia.** Filtr: prawo medyczne, ochrona danych, orzecznictwo
o błędach medycznych. Punkty startowe: rodzaje podmiotów leczniczych.
Własne narzędzia: Zmiany, Biblioteka (bo szpitale mają setki regulaminów wewnętrznych).
Uczciwa uwaga: ta półka wymaga redakcji dziedzinowej, żeby konkurować z LEX Medica.
Bez redakcji będzie to filtr z narzędziem, i trzeba zdecydować, czy to wystarczy.

### 5.3. Ile z tego wychodzi pozycji handlowych

Trzynaście narzędzi, sześć zbiorów treści sprzedawanych osobno (Akty, Orzecznictwo,
Prawo Miejscowe, Prawo Europejskie, Prawo Międzynarodowe, Komentarze), dziewięć półek
i trzy warianty licencji (jednoosobowa, kancelaria, instytucja). To jest **trzydzieści jeden
pozycji w cenniku** przy trzynastu rzeczach, które faktycznie trzeba zbudować. Mnożnik
dwa i cztery dziesiąte — mniej więcej tyle, ile ma Wolters, tylko bez pustych półek.

---

## 6. Kolejność wdrożenia

### 6.1. Zasada porządkująca

Najpierw to, co zwiększa wartość bazy dla wszystkich produktów naraz; potem to, co jest
tanie i widoczne; na końcu to, co drogie. I żelazna reguła: **nic nie wchodzi na produkcję
inaczej niż przez schemat budowy i przestawienie wskaźnika**, wedle procedury z `CLAUDE.md`.
Przy dzisiejszym stanie zabezpieczeń — pamięć projektu odnotowuje, że Operator odmówił
migawki i że wpisy mają być wyłącznie addytywne — ta reguła nie jest formalnością.

### 6.2. Trzy rzeczy o najlepszym stosunku efektu do nakładu

**Pierwsza: Danaco Właściwość.** Dwa–trzy tygodnie pracy, zero modeli, zero nowych źródeł,
a efekt to produkt, którego nie ma konkurencja i który da się pokazać na każdym spotkaniu
handlowym w trzydzieści sekund. Dane leżą gotowe, brakuje jednego złączenia, którego nikt
nie zrobił. To jest najtańszy punkt w całym dokumencie.

**Druga: wejście prawa unijnego i prawa miejscowego z budowy na produkcję.**
Cztery–sześć tygodni, głównie przenoszenia i indeksowania. Efekt: dwie pozycje znikają
z listy „czego nie mamy" i pojawiają się dwie półki handlowe. Materiał — 108 209 aktów
unijnych z kompletem tekstów i rozbiorem na 583 394 jednostki oraz 1 680 172 akty miejscowe
— jest już przerobiony, a leży niewykorzystany. To jest kapitał, który dziś nie pracuje,
i w przypadku prawa unijnego pozwala wystawić produkt konkurencyjny wobec
LEX Prawo Europejskie bez czekania na dociąg z CELLAR-a.

**Trzecia: profil cytowania z produktu 4.4, bez znaku cytowania.**
Dwa tygodnie, czysty SQL plus jeden bieg PageRanku. Efekt: przy każdym orzeczeniu w całym
serwisie pojawia się informacja o jego wadze i żywotności. To jest funkcja, która natychmiast
odróżnia nasz serwis od wszystkiego, co jest na rynku, a kosztuje mniej niż jedna półka
segmentowa.

Tuż za podium stawiam dwie rzeczy, które kosztują tyle samo, a nie zmieściły się w trójce
tylko dlatego, że trafiają do węższej grupy odbiorców. **Danaco Prawo Międzynarodowe** —
dwa–trzy tygodnie pracy regułowej na materiale, który w całości leży już w bazie, bez
jednego nowego źródła. I **wczytanie sektora 7 CELEX-u**, czyli 16 966 pozycji rejestru
krajowych środków wykonawczych, które leżą w wykazach na dysku i których nikt jeszcze nie
ruszył — to jest praca na dni, a otwiera produkt 4.13, czyli jedyną rzecz w tym dokumencie,
którą można wprost przeciwstawić temu, co konkurent nazywa jedynym kompleksowym produktem
europejskim na rynku.

### 6.3. Kolejność pełna i zależności

**Kwartał pierwszy.** Danaco Właściwość (niezależny, zaczynamy od niego).
Profil cytowania (niezależny, równolegle). Wejście prawa unijnego na produkcję (niezależne),
a w ślad za nim wczytanie sektora 7 i Danaco Transpozycja na poziomie aktu.
Danaco Prawo Międzynarodowe (niezależny, praca regułowa).
Równolegle rusza dociąg treści aktów unijnych z CELLAR-a — to jest bieg wielotygodniowy
w tle, więc im wcześniej zacznie, tym lepiej.
Równolegle, w tle, bieg dokończenia wektoryzacji jednostek redakcyjnych — bo to jest
czas maszyny, nie człowieka, i blokuje później produkt 4.9.
Równolegle rozszerzenie rozpoznawania adresów przepisu — bo od tego zależą produkty
4.3, 4.10 i 4.11.

**Kwartał drugi.** Danaco Wersje (wymaga wyliczenia dat brzmień; od niego zależą Zmiany
i część Statystyki). Danaco Podstawa (wymaga rozszerzonego rozpoznawania adresów
z kwartału pierwszego). Wejście prawa miejscowego na produkcję. Danaco Dostęp
(wymaga rozstrzygnięcia licencyjnego, które trzeba zacząć już w pierwszym kwartale).

**Kwartał trzeci.** Danaco Zmiany (wymaga Wersji). Danaco Statystyka w zakresie sądownictwa
administracyjnego. Pierwsze trzy półki handlowe: dla Kancelarii, dla Sądu, dla Urzędu.

**Kwartał czwarty.** Danaco Odpowiedź (wymaga domkniętej wektoryzacji i rozstrzygnięcia
o koszcie modelu przez API). Danaco Biblioteka. Znak cytowania. Transpozycja na poziomie
artykułu (wymaga osadzeń dla jednostek unijnych). Pozostałe półki.

Danaco Pisma — czyli generator pism, o którym wspominało zlecenie jako o luce —
świadomie odkładam poza ten rok. Mamy 92 wzory z jednego zbioru karnego i to jest za mało,
żeby cokolwiek obiecać. Zbudowanie tego produktu oznacza albo zakup licencji na zbiór wzorów,
albo zatrudnienie redakcji, albo jedno i drugie; to jest decyzja o pieniądzach i o ludziach,
nie o kodzie, i nie powinna być podejmowana przy okazji planu technicznego.

---

## 7. Decyzje dla Operatora

Każde pytanie ma odpowiedź „tak" albo „nie".

**O kierunku.**
1. Czy zgadzasz się, że nie ścigamy się z Woltersem na treść redakcyjną (komentarze,
   monografie, czasopisma), tylko na liczbę, graf i geografię?
2. Czy budujemy portfolio rozczłonkowane handlowo na wzór Woltersa, przy regule, że półka
   bez własnego narzędzia nie jest sprzedawana osobno?
3. Czy nazwą rynkową serwisu ma być „Danaco Prawo", a „Danaco LEX" zostaje nazwą wewnętrzną
   systemu i bazy?
4. Czy przyjmujesz system nazw z rozdziału 3 (rzeczownik funkcji dla narzędzi, „dla kogoś"
   dla półek) jako obowiązujący dla całego portfolio?

**O kolejności.**
5. Czy zaczynamy od Danaco Właściwość jako pierwszego produktu?
6. Czy w kwartale pierwszym wchodzi na produkcję prawo unijne ze schematu
   `prawo_ue_budowa`?
7. Czy w kwartale drugim wchodzi na produkcję prawo miejscowe ze schematu
   `prawo_miejscowe_budowa` — po ustaleniu, dlaczego bieg był wstrzymany?
8. Czy dzienniki resortowe (28 409 pozycji w `dzienniki_resortowe_budowa`) też mają wejść
   w tym roku, czy czekają?
9. Czy odkładamy generator pism poza ten rok, zgodnie z uzasadnieniem w rozdziale 6.3?

**O danych i biegach.**
10. Czy zgadzasz się na rozszerzenie rozpoznawania adresów przepisu z obecnych 837 aktów
    do co najmniej 500 ustaw w mocy, jako bieg w schemacie budowy?
11. Czy uruchamiamy bieg dokończenia wektoryzacji jednostek redakcyjnych — dziś
    zwektoryzowane jest 90 043 z 1 966 570 jednostek?
12. Czy wektoryzację prowadzimy lokalnie na procesorze (taniej, dłużej), czy na wynajętych
    podach GPU (drożej, szybciej)?
13. Czy dociągamy interpretacje podatkowe z Eureki, skoro bez nich półka dla księgowości
    jest słabsza od konkurencyjnej?
14. Czy dociągamy rejestr ulic ULIC z GUS, bez którego Danaco Właściwość nie obsłuży miast
    dzielonych po ulicach?
15. Czy przed jakimkolwiek biegiem na tabeli `akty.brzmienie` (5,5 GB) wykonujemy kopię —
    wbrew wcześniejszej decyzji o pracy wyłącznie addytywnej?

**O modelach i kosztach.**
16. Czy zgadzasz się na stały koszt zewnętrzny modelu językowego przez API dla produktu
    Danaco Odpowiedź, wiedząc, że rośnie on z ruchem i że jest to jedyny produkt
    w portfolio o marży zależnej od cudzego cennika?
17. Czy znak cytowania (aprobata, dystans, przywołanie) budujemy schematem „drogi model
    oznacza próbkę, tani model lokalny robi resztę", tak jak przy autotezach?

**O warstwie unijnej i międzynarodowej.**
18. Czy uruchamiamy dociąg treści aktów unijnych z repozytorium CELLAR do katalogu
    `zrodla_biblioteka/prawo-ue-cellar`, który dziś jest pusty, wedle wykazu 421 255 pozycji CELEX?
19. Czy dociąg prowadzimy najpierw dla sektorów użytkowych (3, 0, 2, 1), a prace
    przygotowawcze i pytania parlamentarne (sektory 5 i 9, razem 125 487 pozycji)
    odkładamy na później?
20. Czy wczytujemy sektor 7 CELEX-u — 16 966 krajowych środków wykonawczych — do bazy,
    jako podstawę produktu Danaco Transpozycja?
21. Czy wystawiamy Danaco Prawo Europejskie na tym, co już mamy (108 209 aktów z tekstem),
    nie czekając na domknięcie dociągu?
22. Czy budujemy Danaco Prawo Międzynarodowe, czyli bieg wiążący umowę z oświadczeniem
    rządowym przez dwie nowe role w `akty.powiazanie_aktu`?
23. Czy zgadzasz się, że przy każdym wyniku Transpozycji pokazujemy wprost, iż rejestr
    sektora 7 bywa niepełny i spóźniony, zamiast sugerować kompletność?

**O produktach ryzykownych.**
24. Czy uruchamiamy Danaco Dostęp, czyli sprzedaż dostępu programowego, wiedząc,
    że wymaga to wcześniejszego przeglądu licencji na komentarze, tezy i piśmiennictwo?
25. Czy wchodzimy w Danaco Biblioteka, czyli przechowywanie dokumentów klientów,
    ze wszystkimi tego skutkami dla ochrony danych osobowych i umów powierzenia?
26. Czy zgadzasz się, że przewidywanie wyniku sprawy zostaje poza portfolio na tym etapie,
    mimo że jest to funkcja atrakcyjna handlowo?

---

## 8. Co trzeba sprawdzić, zanim ten dokument stanie się planem

Trzy rzeczy zostawiam jako niedomknięte, bo nie dało się ich rozstrzygnąć odczytem bazy.

Po pierwsze, **powód wstrzymania prawa miejscowego**. Jest osobny dokument
stanie biegów prawa miejscowego i zanim zaplanuje się wejście 1,68 miliona aktów
na produkcję, ktoś musi go przeczytać i powiedzieć, czy przeszkoda zniknęła.

Po drugie, **stan licencji na zasoby wtórne**. Kolumny `licencja` są w tabelach komentarzy
i linii orzeczniczych. Nie sprawdzałem ich zawartości, bo to rozstrzygnięcie prawne,
nie techniczne. Od niego zależy Danaco Dostęp i częściowo półki.

Po trzecie, **tempo, na jakie pozwala CELLAR**. Zanim obieca się termin dociągu 313 tysięcy
brakujących pozycji unijnych, trzeba zmierzyć, ile dokumentów na minutę wypuszcza serwer
Urzędu Publikacji przy naszym pobieraczu. Bez tego pomiaru każdy termin jest zgadywaniem.

Po czwarte, **rejestr ulic ULIC**. Zlecenie mówi o 309 192 ulicach z GUS, a w bazie ich nie
znalazłem. Albo leżą poza PostgreSQL, albo nie zostały wczytane. To jest pięć minut
sprawdzenia i przesądza o zakresie pierwszego wydania Danaco Właściwość.

---

Danaco Core CRS v1.1.0 / © Danaco Holding Group
