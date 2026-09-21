# Korekty składu i bazy — 19.09.2026 (wieczór)

Zlecenie Operatora: „wykonaj wszystkie korekty, naprawy itd.” — pięć pozycji z listy (linie, wzory, komentarze,
wykazy w `zrodla/`, sygnatury z doklejonym słowem) oraz wszystko, co przy tej pracy wyszło. Każda naprawa ma
narzędzie w `baza/naprawy/`, rejestr cofnięcia w schemacie `naprawy` (zapis w bazie) i kwarantannę starych plików
w `zrodla/kwarantanna/2026-09-19-*` (zapis w składzie). Nic nie zostało skasowane trwale.

## Akty prawne (`zrodla/akty`)

| Naprawa | Co było źle | Co zrobiono | Skala |
|---|---|---|---|
| 82 | Pod metryką wydania Dz.U./M.P. stał tekst ujednolicony Kancelarii Sejmu („©Kancelaria Sejmu”), część z innej pozycji (DzU_2007_583 niósł poz. 589, DzU_1969_296 — Kodeks postępowania cywilnego) | tekst wydania ogłoszonego z API ELI (pdftotext, skany sprzed 1998 r. — własne OCR) | 44 pliki; baza — naprawa 85 |
| 83 | Polskie litery w kodowaniu kroju wydawcy („si´”, „Paƒstwowej”) — Dz.U./M.P. 2000–2009 | zamiana słowo po słowie, tabela z częstości znaków (`dokumentacja/KODOWANIE-TEKSTU.md`) | 793 pliki; baza: 789 tekstów aktów, 25 560 brzmień, 4 159 tytułów jednostek, 1 734 teksty złożone |
| 84 | Pomyłka strony kodowej 1250/1252 w dziennikach wojewódzkich („Za³¹cznik”, „zadañ”) — bieg 24 zostawił wiersze bez znamienia pewnego | druga warstwa, słowo po słowie | 72 611 plików; baza: teksty aktów, jednostki, nadzór; wieczorem jeszcze 3 akty centralne z tą pomyłką (DzU 2001/71, MP 2002/741, MP 2015/538 — baza 85) i 17 aktów UE (pojedyncze wyrazy, np. „siê”, „uniemo¿liwiaj” — baza 103 `--pliki`) |
| 64, 66 | 260 pozycji dzienników z samym nagłówkiem („UCHWAŁA / Poświadczam zgodność z oryginałem”) — plik pozycji u wydawcy jest ucięty | cięcie z całego zeszytu (warstwa tekstowa, potem OCR); 64 rozpoznaje teraz nagłówek rozstrzelony („12 16”) i rodzaj aktu zwykłą pisownią | 245 wymienionych, 14 zostaje (`ewidencja/akty/KROTKIE-NIEDOMKNIETE-20260919.tsv`) |
| 66 | 5 długich skanów bez tekstu | OCR całości | 5 |
| 65 | Ponowne porównanie z wykazami wydawców (bez mazowieckiego — decyzja Operatora): 385 pozycji bez pliku | ponowna próba pobrania i OCR | 1 dociągnięta; 287 wydawca nie oddaje (404), 72 PDF wydawcy pusty, 24 PDF bez numeru pozycji — zamknięte (`ewidencja/akty/DzUrzWoj/BRAKI-WEDLE-WYDAWCY-20260919-wieczor.tsv`) |
| 95 | M.P. 1946: ta sama pozycja w dwóch numerach; wydawca oznacza ją `MP/1946/0480091`, a w składzie stały też pliki z samą pozycją i z obciętym zerem (`MP_1946_480091`) | nazwy wedle ELI; duplikaty do kwarantanny; 2 brakujące warianty pobrane | 4 zmienione nazwy, 20 do kwarantanny |
| 100 | 140 pozycji rejestru ELI bez pliku w składzie: M.P. 1945–1947 (tekst był w bazie i w kanale `lex-uzupelnienie`), Dz.U. 1932 poz. 38–42, Dz.U. 2026 poz. 1203–1209 | tekst z kanału albo z API ELI | 137 dodanych; 3 niedostępne u wydawcy (`ewidencja/akty/BRAKI-NIEDOSTEPNE-U-WYDAWCY-20260919.tsv`) |
| 101 | OCR starych Dz.U. (1918–1939) z żywymi paginami, sąsiednimi pozycjami i krzakami, choć w kanale `przepisane` leżał tekst tych wydań przepisany ze skanu z opisem poprawek | przepisanie w miejsce OCR (skład i baza); json z uwagami do `ewidencja/akty/przepisane/` | 435 |
| 109 | Dla starszych roczników wydawca oddaje pod każdą pozycją PDF całej strony, więc sąsiednie pozycje Dz.U./M.P. miały ten sam plik (8 031 grup, 20 052 pliki; DzU_1918_14 = DzU_1918_15) | pozycja wycięta wedle nagłówka „N.” i rodzaju aktu, tożsamość wedle tytułu z rejestru ELI (co najmniej 40 % słów); grupa tylko w całości | 1 708 grup, 3 983 pliki (baza — naprawa 85); strony dwuszpaltowe — drugi bieg z rozszpaltowaniem (niżej) |
| 109 `--rozszpaltuj` | Te same grupy na stronach dwuszpaltowych (pdftotext -layout składa w jednym wierszu lewą i prawą szpaltę, często dwóch aktów) | strona najpierw w kolejności czytania (rynna między szpaltami, wiersze przez całą szerokość na swoim miejscu), potem te same reguły cięcia i tożsamości | 1 057 grup, 2 418 plików (baza — 85); 1 901 grup zostaje (szpalty nierozpoznane, zwykle OCR) — `ewidencja/akty/WSPOLNE-STRONY-20260919-szpalty.tsv` |
| 109 `--popraw` | Kontrola po cięciu: tekst PDF bez układu stawia czasem tytuły pozycji na końcu strony, a treść na początku (M.P. 2002 poz. 136–137 — w pliku został sam tytuł); kolumny tabeli brane za szpalty | wycinek musi nieść treść (200 znaków i znamię treści albo 400 znaków), szpalta — prozę; grupy liczone od nowa z kwarantanny, gdy nie przechodzą — wraca plik wspólny | 328 plików przywróconych (260 + 68); pociętych zostaje 3 723 + 2 350; baza — 85 |
| 113 | Dzienniki wojewódzkie: ten sam plik pod nazwą kilku pozycji zeszytu — strona albo cały zeszyt (lubuskie 2011 nr 76: 412 tys. znaków pod każdą z 46 pozycji); 8 043 grupy, 28 862 pliki, głównie 1999–2011 | rozszpaltowanie jak wyżej, cięcie regułami naprawy 64 (nagłówek pozycji i rodzaj aktu, koniec przed następną pozycją); wycinek z dwiema szpaltami odrzucony | 15 166 plików (baza — naprawa 86: 15 154 teksty aktów, 499 tekstów nadzoru); reszta zostaje — `ewidencja/akty/DzUrzWoj/WSPOLNE-PLIKI-20260919.tsv` |
| 113 `--popraw` | Pierwszy bieg brał kolumny tabel budżetowych za szpalty (tabela szła kolumna po kolumnie) i zostawiał wycinki z samym tytułem | szpalta musi być prozą, wycinek — nieść treść; pliki pierwszego biegu liczone od nowa z kwarantanny | 991 przywróconych do pliku wspólnego, 208 wyciętych ponownie; pociętych zostaje 14 175 (baza — 86: 1 199) |
| 113 druga tura | Grupy, które zostały: nagłówek pozycji rozstrzelony („3    6   0” — podlaskie 2009) | rozstrzelony numer pozycji grupy ściśnięty przed cięciem; te same reguły | 1 074 pliki (`ewidencja/akty/DzUrzWoj/WSPOLNE-PLIKI-20260919-tura2.tsv`); razem pociętych 15 249 |
| 85 | Tekst aktu w bazie różny od pliku składu (białe znaki; treść o tej samej jakości wedle udziału słów słownikowych) | tekst z pliku — skład jest pierwowzorem | 2 464 + 748; w DU/2011/1254 odwrotnie — tekst bazy (właściwa kolejność szpalt) wszedł do składu |
| — | gałąź `DU/` (2 duplikaty DzU) | do kwarantanny | 2 |
| 86 | Tekst aktu miejscowego i nadzoru w bazie różny od pliku po dzisiejszych wymianach | tekst z pliku składu | 443 + 129 |
| 108 | Tekst aktów nadzoru w bazie brany ze stron wojewodów (krótszy, bez nagłówka dziennika, często z pomieszanymi szpaltami) różny od pliku składu tej samej pozycji — 85 % aktów | tekst z pliku składu, gdy to ten sam akt (co najmniej 60 % ośmioznakowych gontów tekstu bazy jest w pliku); plik wspólny kilku pozycji albo ponad trzykrotnie dłuższy — bez zmian, do wykazu | 47 599 + 29 wymian (drugi bieg `--z-wykazu`: ten sam znak sprawy organu, tekst bazy zepsuty); 9 025 zgodnych; do wykazu `ewidencja/akty/NADZOR-ROZNY-OD-SKLADU-20260919.tsv`: 80 różnych aktów, 234 pliki wspólne, 887 plików ponad trzykrotnie dłuższych |
| 105 | Umowy UE z 2004 r. w ISO-8859-2 odczytanym jako Latin-1 („odnosz±ce siê”) | 16 znaków polskich wedle ISO-8859-2, tylko przy pewnej pomyłce | 5 plików, 5 tekstów w bazie |
| 114 | Dzienniki wojewódzkie 2009–2011 (lubuskie, dolnośląskie, łódzkie i inne) z „ş” w miejscu „ż” („dzierşawa”, „takşe”, „niewaşność”) — krój PDF | wyraz z „ş” na „ż”, gdy wynik jest w słowniku z 200 tys. treści orzeczeń; przy co najmniej 3 potwierdzonych i połowie wyrazów — wszystkie wyrazy pliku; pliki z literami rumuńskimi albo tureckimi i z mojibake UTF-8 („Ĺş”) bez zmian (169) | 527 plików, 207 723 zamiany, zostało 48 wyrazów (baza — naprawa 86) |
| 116 | „ş” w miejscu znaku stopnia po liczbie („20şC”, „16ş42'”, „obrót o 360ş”) — Dz.U. 2015–2021, kilka dzienników wojewódzkich i akt UE | „°” zaraz po cyfrze; wyrazy rumuńskie bez zmian | 296 wystąpień w 74 plikach (baza — 85: 68, 86: 5, 103: 1) |
| 120 | „ŝ”/„Ŝ” w miejscu „ź”/„ż” — kroje dzienników wojewódzkich (lubuskie: „paŝdziernika”) i resortowych (kultura 2008–2012; małopolskie, świętokrzyskie, pomorskie i inne: „takŜe”, „budŜetu”) | odczyt słownikiem wyrazu (ź albo ż), mała litera poza wersalikami; nazwy własne — litera potwierdzona w tym samym pliku | 13 169 plików, 1 115 281 wyrazów (43 462 bez pewnego odczytu — zostają); druga i trzecia tura (zwykły tekst w plikach z szyfrem kroju, po 121 i 122): 76 + 59 plików; 216 plików z szyfrem kroju — naprawa 121; 137 z literami obcymi — bez zmian; baza: 12 890 aktów miejscowych, 294 nadzoru, 266 resortowych, 3 Dz.U./M.P., 1 UE |
| 121 | Tekst jako numery glifów kroju Calibri bez mapy znaków („Ɛŝħ” = „się”, „ϮϬϭϵ” = „2019”) — 216 plików, w tym Dz.U. 2024 i M.P. 2023–2025 (załączniki) | mapa szyfru wyznaczona z tekstu słownikiem, od wyrazów pewnych; wielkie litery — glify z zakresu ASCII na początku wyrazu (osobna nauka: „^”=S, „d”=T, „t”=W …); plik zapisany przy co najmniej 70 % wyrazów szyfru odczytanych, reszta wyrazów zostaje w szyfrze | 92 pliki, 208 615 wyrazów (po powtórce z 122; 86 % odczytanych wyrazów to słowa słownika); 50 plików poniżej progu — zostają |
| 122 | Krój przesunięty o 29 znaków („5HDOL]DFMD” = „Realizacja”, odstęp jako \x03, polskie litery jako Latin-1: „Ü”=ą, „ã”=ł, „ç”=ś) — ok. 6 tys. plików, głównie małopolskie i śląskie 2003–2011 | przesunięcie znaków szyfru (wyraz bez małych liter ASCII), litery Latin-1 wedle mapy ze słownika (liczy się wyraz, w którym stoi znak); wiersz odczytany tylko, gdy co najmniej połowa wyrazów to słowa słownika; plik zapisany przy 60 %; znaki niebędące literami (miękki dywiz, „µ”, ramki) poza mapą | 5 773 pliki, 6,27 mln wyrazów; mapa 16 znaków Latin-1 (`ewidencja/akty/SZYFR-PRZESUNIECIA-MAPA-20260919.tsv`); baza: 5 552 akty miejscowe, 7 nadzoru, 200 Dz.U./M.P., 4 UE, 16 resortowych; 292 pliki poniżej progu — zostają |
| 122 (powtórka) | Pierwszy bieg przyjmował wiersz na zbyt słabym dowodzie (np. lubelskie 2023: wiersze innego kroju z odstępem \x01 zamieniły się w inne śmieci „C7Q>A@H5”) | 5 773 pliki przywrócone z kwarantanny, kopie w kwarantannach 121 i 120 poprawione na stan sprzed 122; 122 z ostrzejszym progiem (2 słowa od 3 liter, 60 %, więcej niż przed odczytem, 70 % liter), potem 121 i 120 ponownie; baza wyrównana dla wszystkich dotkniętych plików; druga warstwa `--y-na-o`: w części krojów „ó” i „y” mają ten sam kod („kosztyw”) — wyraz spoza słownika dostaje „ó”, gdy jedyny wariant jest słowem | 3 559 plików, 2,79 mln wyrazów (po powtórce); baza dla wszystkich 5 800 dotkniętych plików (także przywróconych): 5 511 aktów miejscowych, 7 nadzoru, 199 Dz.U./M.P., 4 UE, 16 resortowych |
| 122 (korekta wierszy) | Po powtórce zostały jeszcze dwa błędy: (a) ciągi samych cyfr i znaków tabeli („267”, „99,9”, „-”) odczytywane jak szyfr, bo część kolumn dawała po przesunięciu przypadkowe słowa; (b) w wierszu z odstępem szyfru \x03 wyraz z małymi literami ASCII albo znakami \x00–\x02 (inny krój, „postanowie\x05”) dzielony na \x03 i przekręcany — psuło to tabele liczbowe i pojedyncze wiersze innego kroju wpięte w akt | `czy_szyfr`/`odczyt_wiersza` poprawione: liczba jawna zostaje liczbą (szyfrem tylko, gdy odczyt daje słownikowe słowo od 3 liter, np. „0236”→„MOPS”); wyraz z małą literą ASCII albo znakiem \x00–\x02 zostaje w całości. Skład przepisany z oryginału w kwarantannie 122 tą samą zapisaną mapą; pominięto 61 plików tkniętych potem naprawami 121/120 (żeby nie zdjąć późniejszej warstwy); pliki, które po poprawce nie sięgają 60 % słów, wróciły do oryginału | 2 549 plików przepisanych, 89 wróciło do oryginału (nieodczytywalne), 61 pominiętych; druga warstwa `--y-na-o` w nowej wersji (poza „y”→„ó” także litery Latin Extended-A: „Ğrodków”→„środków”, „budĪetu”→„budżetu”, „zadaĔ”→„zadań”; wielkość liter z sąsiedztwa; wyraz zastany obecny w słowniku ≥10 razy wymaga wariantu 100× częstszego): 2 056 plików, 150 744 wiersze; baza wyrównana dla całego śladu 122 (5 783 pliki) |
| 123 | Bloki znaków zastępczych U+FFFD w treści aktów (3,88 mln znaków w 498 plikach) — szum po grafikach, mapach i skanach, których pdftotext nie oddał tekstem, zaśmiecający tekst do indeksacji | blok ≥2 znaków „▒▒▒” oraz pojedynczy znak poza słowem → spacja; wiersz będący samym szumem znika; pojedynczy znak między literami (utracony glif) ZOSTAJE (nie zmyślamy litery); pliki, w których U+FFFD to ponad 40 % znaków (skonsolidowane akty UE z CELLAR — wyłącznie obraz), zostają bez zmian | 475 plików, usunięto 1,25 mln znaków szumu i 4 535 wierszy; pozostało 74,7 tys. pojedynczych „utrat” wewnątrz słów i 3 akty UE „przeważnie grafika”; kwarantanna `zrodla/kwarantanna/2026-09-19-znaki-zastepcze/`, wykaz `ewidencja/akty/ZNAKI-ZASTEPCZE-BLOKI-20260919.tsv`; baza wyrównana (85/86/103/104), rozjazd bez odstępstw |
| 67 | Pliki prawa UE, w których zamiast tekstu stały bajty obrazka (miliony krzaków), a nowy tekst odrzucała reguła liczby słów | reguła: krzaki > 10 % starego pliku — wystarczy czysty nowy tekst | 3 kolejne; 2 niedostępne w CELLAR |
| 67 (wieczór) | Skan znaków zastępczych w całym składzie (726 plików, 42 810 znaków U+FFFD): 8 aktów z dużym udziałem | ponowne pobranie od wydawcy | 1 wymieniony (UE 02009R1010-20110309: bajty obrazka → tekst CELLAR); 3 Dz.U. — PDF wydawcy ma ten sam krój bez mapowania; 4 skonsolidowane akty UE — CELLAR ich nie oddaje |
| 107 | Akty samorządów zawodowych: baza niosła surowy OCR z „$” zamiast „§”, plik składu był już poprawiony | tekst z pliku składu | 3 013 z 11 420 |
| 103, 104 | Baza niosła stary tekst aktów UE i dzienników resortowych wymienionych dziś w składzie (naprawy 66, 67) | tekst z pliku składu | 29 UE, 2 088 resortowych |

## Orzeczenia (`zrodla/orzeczenia`)

Wykazy numerów orzeczeń z każdej naprawy: `ewidencja/orzeczenia/WYKAZY-20260919.md`.

| Naprawa | Co było źle | Co zrobiono | Skala |
|---|---|---|---|
| 87 | Autotezy z doklejonym wyjściem generatora (sekcje za „=====”, „Wpisz tutaj swoją odpowiedź”, znaczniki `###TEZA###`) | ucięcie do tezy; 47 samych instrukcji — flaga `wyciek-generatora`, poza plikami | 5 287 uciętych |
| 106 | Autotezy z dryfem generatora, których reguły 87 nie złapały: „Wpisz tutaj …” w środku, bełkot w rodzaju „Trzymamy nerwy na wodzy! … Serio??” | polecenie i akapit z dryfem ucięte; tekst jednoakapitowy z dryfem — flaga `wyciek-generatora` (poza plikami) | 41 uciętych, 284 oznaczone, 238 plików do przebudowy |
| 88 | Cykle dubletów (A↔B) i łańcuchy — orzeczenia bez pliku; dublety z inną datą i inną treścią (osobne rozstrzygnięcia) | grupy uporządkowane, fałszywe dublety stają się orzeczeniami głównymi; druga tura po naprawie 98 spłaszczyła łańcuchy | 55 898 + 25 709 zmian `duplikat_do`, +53 tys. plików |
| 90 | ETPCz bez treści (teksty HUDOC nie weszły do bazy) | treść w języku Trybunału z kanału `etpcz-hudoc` | 8 200 |
| 93, 94 | Kod HTML w treści (XHTML z CELLAR — TSUE, strony pdftohtml — SN, resztki `<tr><td>` z Portalu) i w tezach | czysty tekst | 39 120 orzeczeń, 1 117 tez, 7 interpretacji (baza i pliki składu) |
| 96 | Sygnatura w bazie inna niż w wierszu metryki wydawcy: sygnatura pierwszej instancji zamiast własnej („IX Gc 566/12” zamiast „I ACz 1840/12”), śmieci („: I ACz 1545/ 13”), „Ld” zamiast „Łd” | sygnatura z wiersza metryki (tylko przy zgodnej dacie) | 77 663 |
| 98 | Po poprawie sygnatur: to samo orzeczenie wczytane dwa razy (stara baza i Portal MS) — dwa pliki | dublet do orzeczenia z pełniejszą treścią; druga i trzecia tura po naprawach 110 i 115 | 44 766 + 111 + 9 |
| 97 | Wada „treść jeszcze niepobrana” przy orzeczeniach z treścią (wszystkie TSUE) | wada zdjęta | 14 407 |
| 102 | Orzeczenia z Portalu z zepsutym krojem: „ł” jako „ 3 ”, „ą” jako „ 1 ” („domaga 3 siê”, „zas 1 dzenia”) i strona 1250 | strona 1250 (84), potem cyfry wedle słownika z 200 tys. poprawnych treści (cyfra zostaje, gdy nie powstaje słowo: „dnia 1 kwietnia”) | 76 orzeczeń, ok. 24 tys. scaleń; w bazie nie zostało żadne „siê” |
| 99 | Pozycje linii redakcyjnych wskazujące orzeczenie, które stało się dubletem | przepięcie na orzeczenie główne w bazie i w dopisku „— DanacoLex” pliku linii | 344 powiązania, 151 plików linii |
| 110 | Sprawy seryjne scalone jako dublety: to samo posiedzenie, inna sygnatura (np. I SA/Po 1349/07 i 1353/07), baza zastana oznaczyła je duplikatem, więc orzeczenie nie miało pliku | dublet z inną sygnaturą i własnym tekstem (sygnatura w nagłówku albo tekst inny niż głównego) staje się orzeczeniem głównym; sprawy połączone i sam inny zapis sygnatury zostają | 1 070 orzeczeń z własnym plikiem |
| 111 | 301 plików kanału `archiwum-rtf-danaco` poszło do kosza z pierwowzorem o innej sygnaturze (uwaga weryfikatora kanałów, runda 2) | orzeczenie o sygnaturze z kanału staje się głównym; 11 z nich miało w bazie tekst orzeczenia głównego — tekst własny z pliku kanału; wykaz kanałów wskazuje nowy plik | 301 orzeczeń, 11 treści |
| 68 | Pliki po naprawach 106, 110, 111 i drugiej turze 98 (111 nowych dubletów po rozdzieleniu) | przebudowa, stare pliki do `zrodla/kwarantanna/2026-09-19-przebudowa-orzeczen-6` i `-7` | 2 316 + 221 |
| 68 | Autotezy wstrzymane (`do_publikacji = false`: 446 z gałęzią prawa bez zakotwiczenia) wchodziły do plików (uwaga weryfikatora orzeczeń) | 68 bierze tylko autotezy do publikacji; pliki przebudowane, stare do `-8` | 444 |
| 115 | 12 sygnatur ze śmieciami („I Ns 1923/13:”, „XII Co 9146/13,: -”, „(...):ć zażalenie”, „KIO 2674/”) — w bazie sygnatura pierwszej instancji z dwukropkiem z opisu | sygnatura i data z wiersza metryki wydawcy, KIO — rok z daty; potem trzecia tura 98 (9 dubletów: to samo orzeczenie już było pod właściwą sygnaturą) i przebudowa plików (`-9`); 68 szuka odtąd starego pliku także w katalogach innych lat instancji (po zmianie daty zostawał stary plik — jeden taki przeniesiony ręcznie do `-9`) | 12 + 9 |
| 117 | Tezy z pomyłką strony kodowej 1250/1252 („u¿yte”, „okreœlenie”) — skan składu po naprawach 84 i 102 (treści czyste, zostały tezy SN 1997–2005 i 3 autotezy z zepsutego wejścia) | mapa naprawy 84; pliki przebudowane (`-10`) | 5 tez |
| 119 | Polskie litery zamienione w treści na U+FFFD („Samorz�dowe Kolegium Odwo�awcze”) — orzeczenia bez czystego dubletu | odczyt słownikowy wyrazu (jedyny albo wyraźnie najczęstszy układ liter ą–ż); bez pewnego odczytu — zostaje „�”; przy okazji 5 interpretacji z eureki z „�” w miejscu półpauzy | 101 orzeczeń (40 396 wyrazów odczytanych, 11 986 bez pewnego odczytu — zostają, np. „decyzj�”: ę albo ą), pliki przebudowane (`-11`); 5 interpretacji |
| 68 | — | `--przebuduj`: stary plik do kwarantanny (szukany po numerze DanacoLex), nowy z bazy; pliki dubletów schodzą | wszystkie powyższe |
| 123 | Reszta po 119: 248 wierszy (216 głównych, 32 dublety) wciąż z U+FFFD, którego 119 nie odczytała — jeden znak stoi za dwoma („oskar`��`onego”), za cyfrą/ukośnikiem w sygnaturze cytowanej („OSK 1134`�`4”, „V KKN 112`�`1”) albo za dwuznaczną samogłoską („decyzj`�`”: ę czy ą); pewnego odczytu nie ma | treść bez zmian (reguła Operatora „gdzie niemożliwe — kończymy na tym, co jest”), wada `znaki-zastepcze-w-tresci` dopisana, by indeksacja wiedziała o uszkodzeniu; pliki składu bez zmian (68 nie zapisuje wad); wykaz z liczbą znaków i kontekstem `ewidencja/orzeczenia/ZNAKI-ZASTEPCZE-RESZTA-20260919.tsv` | 248 oflagowanych |
| 123 | 2 orzeczenia główne bez treści (`170132511` SO II Ca 851/15, `170170261` powszechny XI K 278/18) bez żadnego powodu braku wśród wad (tylko flagi porządkowe) | wada `brak-tresci-u-zrodla` dopisana (jak reszta grupy sądów powszechnych bez treści u źródła); po tym **0** orzeczeń głównych bez treści i bez powodu | 2 |

## Interpretacje, piśmiennictwo

| Naprawa | Co | Skala |
|---|---|---|
| 89 | Interpretacje z eureki 1982–2016 leżały w `zrodla/orzeczenia/bez-pliku-zrodlowego` — przeniesione do `zrodla/interpretacje-podatkowe/<rok>/` (bez numeru DanacoLex — nie ma ich w bazie) | 114 532 |
| 91 | Surowiec autotez (`pismiennictwo/tezy/autotezy-gpu`, `autotezy`) z `.md` na `.txt` | 8 146 |
| 84 | Piśmiennictwo otwarte z PDF-ów z tą samą pomyłką strony kodowej („siê”, „mo¿e”) — tylko teksty z pewną pomyłką (obok są francuskie i skandynawskie litery) | 112 plików, 9 tekstów w bazie |
| 92 | (dawniej 80) kierunki Legalis na `.txt` — numer zmieniony, bo 80 zajęło narzędzie kanałów | — |
| 118 | Komentarze do ustawy o prokuraturze: kropki prowadzące spisu jako ciągi „����” (U+FFFD) — ciąg na „…” w bazie (`pismiennictwo.komentarz`) i w składzie | 140 |

## Kontrola i opis

- `kontrola/kontrola_skladu.py` — skład `zrodla/akty`, nazwy UE z CELEX, reguła „bez zer wiodących”
  (poza siedmiocyfrowym ELI wydawcy), gałąź spoza konwencji, wykaz krótkich w `ewidencja/akty/`.
- `kontrola/drzewo_zrodel.py` — nowe; pisze `ewidencja/DRZEWO.md` z dysku.
- `kontrola/pliki_orzeczen.py` — nowe; zgodność składu orzeczeń z bazą (jeden plik na orzeczenie główne, żadnego pliku
  dubletu, nazwa wedle bazy), wykaz `ewidencja/orzeczenia/PLIKI.tsv`. Po przebudowach (także -6 … -9): 2 529 894 zgodnych, 0 odstępstw.
  Powtórka po przebudowach `-10` (117) i `-11` (119), stan wieczorny 19.09.2026: **2 529 894 zgodnych, 0 odstępstw** (brak-pliku, plik-dubletu, plik-spoza-bazy, wiele-plikow, nazwa-niezgodna — wszystkie 0; plik błędów pusty). Klasa orzeczeń gotowa do indeksacji po stronie zgodności skład↔baza.
- `kontrola/rozjazd_sklad_baza.py`: tekst aktu centralnego w bazie = plik składu w 164 422 z 164 423 (jeden akt bez
  pliku — tekstu nie ma u wydawcy); po wieczornych naprawach (109, 116, 84) ponownie: 164 419 zgodnych bajtowo, 3 różne tylko dlatego, że poprawiano je w trakcie biegu (sprawdzone osobno — zgodne), 1 bez pliku. Próby: prawo miejscowe 1 500/1 500 zgodnych, UE 1 334/1 334.
- Wykaz kanałów po uwagach weryfikatora (runda 2), naprawa 112: 24 pliki kanału wskazywały cudze orzeczenie, choć
  orzeczenie o ich sygnaturze i dacie ma własny plik — pierwowzór poprawiony; 7 pustych plików M.P. 1946 wskazywało
  nazwy sprzed naprawy 95; wykaz identyfikatorów CELEX (`tsue-cellar/_celex.txt`) do `ewidencja/orzeczenia/tsue-cellar/`;
  118 plików z tekstem zniszczonym (ponad 20 % znaków U+FFFD; kopie aktów nadzoru i RIO, które są w składzie) do
  `zrodla/kwarantanna/2026-09-19-kanaly-uszkodzone/`. Drugi bieg 112 (`--pociete`, po naprawach 109, 113, 115 i przebudowach `-8`, `-9`): 88 pierwowzorów o nieaktualnej nazwie odświeżonych, 3 945 wierszy z pierwowzorem pociętym na pozycje dostało dopisek o miejscu oryginału. Stare wykazy: `PRZENIESIENIA-kanaly.tsv.przed-111`, `.przed-112`, `.przed-112-2`.
- Komentarze (próba 300) i linie redakcyjne (wszystkie 1 115): treść z bazy stoi w pliku składu.
- Odniesienia plików linii: wszystkie 6 725 dopisków „— DanacoLex N” prowadzą do istniejącego pliku orzeczenia.
- Dokumentacja: `REPOZYTORIUM-PRAWA.md`, `STRUKTURA-PROJEKTU.md`, `README.md`, `ZRODLA-POBIERANIE-PRAKTYKA.md`,
  `PRAWO-UE.md`, `ZASADA-ZRODEL.md`, `ZRODLA-KANALY.md`, `KODOWANIE-TEKSTU.md` — ścieżki i nazwy po przebudowie.

## Rejestry cofnięcia w bazie (schemat `naprawy`)

| Rejestr | Wierszy |
|---|---:|
| `akt_tekst_ze_skladu_20260919` | 9770 |
| `artefakty_worda_20260919` | 6912 |
| `autoteza_dryf_20260919` | 326 |
| `autoteza_wyciek_20260919` | 5334 |
| `dublety_orzeczen_20260919` | 81583 |
| `dublety_po_sygnaturze_20260919` | 44886 |
| `dublety_rozne_sygnatury_20260919` | 1372 |
| `etpcz_tresc_20260919` | 8200 |
| `html_w_tekstach_20260919` | 1124 |
| `html_w_tresci_20260919` | 39120 |
| `kodowanie_cp1250_20260919` | 85113 |
| `kodowanie_iso8859_2_20260919` | 5 |
| `kodowanie_kroju_20260919` | 789 |
| `kodowanie_kroju_reszta_20260919` | 31451 |
| `komentarze_znaki_zastepcze_20260919` | 140 |
| `linia_orzeczenie_dublety_20260919` | 344 |
| `linia_orzeczenie_nr_20260919` | 8878 |
| `linia_orzeczenie_stare_20260919` | 8878 |
| `litery_ze_znakow_zastepczych_20260919` | 101 |
| `nadzor_tekst_ze_skladu_20260919` | 55899 |
| `nazwy_skladu_aktow_20260919` | 1817440 |
| `orzeczenia_brak_tresci_flaga_20260919` | 2 |
| `orzeczenia_tresc_z_kanalu_20260919` | 11 |
| `orzeczenia_znaki_zastepcze_20260919` | 248 |
| `rozstrzelone_litery_20260919` | 76 |
| `sygnatura_doklejona_20260919` | 811 |
| `sygnatura_z_naglowka_20260919` | 77663 |
| `sygnatura_ze_smieciami_20260919` | 12 |
| `tekst_miejscowy_ze_skladu_20260919` | 33593 |
| `tekst_resortowy_ze_skladu_20260919` | 2368 |
| `tekst_samorzadow_ze_skladu_20260919` | 3013 |
| `tekst_ue_ze_skladu_20260919` | 53 |
| `tezy_cp1250_20260919` | 5 |
| `wada_niepobrana_20260919` | 14407 |
| `wzory_ze_skladu_20260919` | 95 |

Cofnięcie: wartość z kolumny „stara/stary/stare_*” wraca do tabeli po kluczu (dla `dublety_*` — `stary_duplikat_do`).

## Otwarte

- Wskaźniki plików w bazie (`akt_tekst.zrodlo_plik`, `akt_miejscowy.plik_zrodlowy`, `akt_ue.plik_zrodlowy` …) prowadzą
  do drzewa sprzed przebudowy — do odtworzenia przy wczytaniu z nowego składu.
- 895 pozycji dzienników wojewódzkich dociągniętych 19.09 nie ma wiersza w `prawo_miejscowe_budowa` (wczytanie).
- Jednostki redakcyjne (prawo miejscowe, UE, dzienniki resortowe, samorządy zawodowe) i brzmienia aktów centralnych
  liczone ze starego tekstu tam, gdzie tekst dziś wymieniono — do przeliczenia przy wczytaniu.
- `zrodla/poza-baza/` — teksty ujednolicone i półprodukty; nie są źródłem w rozumieniu składu (decyzja Operatora).
- Kanały z rekordami bez pierwowzoru (`archiwum-rtf-danaco`, `tsue-cellar`, `portal-ms-*`, `korpus`, tezy urzędowe
  Portalu) — strumień kanałów sprawdził je ponownie wobec stanu po przebudowach (narzędzie 80, wykaz
  `ewidencja/PRZENIESIENIA-kanaly.tsv`, rekordy bez pierwowzoru: `ewidencja/BEZ-PIERWOWZORU-kanaly.tsv`); paczki zostają,
  dopóki ich rekordy nie wejdą do składu. Uwagi weryfikatora (runda 2) obsłużyły naprawy 110–112.
- 2 019 powiązań linii redakcyjnych z orzeczeniami, których nie ma w bazie.
- Autotezy z maszyn GPU: teksty z najsilniejszymi znamionami dryfu (!!, ??, druga osoba, „Wpisz tutaj”) obsłużyła
  naprawa 106; zostają autotezy podejrzanie długie (ok. 1 470 dłuższych niż 2 500 znaków), w których bełkot nie ma
  wyraźnego znamienia — do oceny i wymiany przy nowym tezowaniu (ustalenie Operatora: nowe tezy zastępują stare).
- Pozycje dociągnięte do składu 19.09, których nie ma w bazie: 9 Dz.U. (1932 poz. 39–42, 2026 poz. 1203–1209),
  114 532 interpretacje z eureki, ok. 17 tys. tez urzędowych Portalu MS dla orzeczeń spoza bazy (wczytanie).
- 14 pozycji dzienników wojewódzkich z samym nagłówkiem i 3 pozycje rejestru ELI bez tekstu u wydawcy — zamknięte
  na tym, co jest (decyzja Operatora); 2 dzienniki resortowe (UPRP 2022/2, UTK 2017/5201) — serwer wydawcy nieosiągalny.
- 17 761 orzeczeń seryjnych (inna sygnatura niż orzeczenie główne, ten sam dzień) ma w bazie tekst orzeczenia
  głównego zamiast własnego — zostają dubletami, bo tekstu własnego nie ma ani w bazie, ani w kanałach
  (`ewidencja/orzeczenia/SERYJNE-TRESC-GLOWNEGO-20260919.tsv`); źródłem byłaby CBOSA, której pobieranie jest
  wstrzymane (robots.txt, decyzja Operatora z 18.09).
- Dzienniki wojewódzkie: 12 844 pozycje nadal dzielą plik z sąsiednią pozycją (naprawa 113 nie znalazła
  jednoznacznego nagłówka — głównie podlaskie 2009, opolskie 2001–2008); w części z nich pagina strony wymienia tylko
  inne pozycje (964), więc plik niesie cudzy akt (np. opolskie 2004 nr 36 poz. 1040 i 1041 = strona poz. 1042) —
  `ewidencja/akty/DzUrzWoj/WSPOLNE-PLIKI-20260919-pagina-innych-pozycji.tsv`; tekstu własnego trzeba szukać
  w zeszycie wydawcy. Dz.U./M.P.: ok. 2 tys. grup nadal dzieli plik (strony dwuszpaltowe z OCR bez rozpoznanej rynny,
  tytuły oderwane od treści) — `ewidencja/akty/WSPOLNE-STRONY-20260919*.tsv`.
- Znaki zastępcze U+FFFD w składzie: 726 plików, 42,8 tys. znaków — w większości pojedyncze (ligatura „ti”, symbol z czcionki bez mapowania). Z większym udziałem: 29 pozycji śląskie 2010 i pomorskie 2009 w zeszytach z krojem bez mapowania (wydawca oddaje tylko cały zeszyt, tekst ten sam — zostaje do OCR zeszytu), 3 Dz.U. z formularzami (PDF wydawcy ten sam), 4 skonsolidowane akty UE (CELLAR ich nie oddaje), 87 orzeczeń z polskimi literami zamienionymi na U+FFFD (bez czystego dubletu w bazie). Wykaz: `ewidencja/ZNAKI-ZASTEPCZE-20260919.txt` (plik: liczba znaków).
- Orzeczenia bez daty: 2 131 (głównie streszczenia wyroków TSUE bez daty w tekście i ETPCz bez treści).
- Kolumna `akty.brzmienie.tsv` i wyzwalacz `brzmienie_tsv_odswiez` istnieją, choć CLAUDE.md mówi, że je zdjęto.
