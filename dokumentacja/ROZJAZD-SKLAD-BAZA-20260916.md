# Rozjazd skład–baza dla aktów centralnych — rozstrzygnięcie

Stan na **16.09.2026, godz. 23:20**. Zakres: `akty.akt_tekst`, `POCHODZENIE.tsv`
i ścieżki źródłowe aktów centralnych (Dziennik Ustaw, Monitor Polski).
Pomiar na **całości** 164 285 wierszy `akty.akt_tekst`, nie na próbce.

Zasób rusza się pod pomiarem: w ciągu trzech minut tego biegu skład urósł
z 1 945 800 do 1 945 893 plików. Każda liczba niżej ma godzinę.

## 1. Pochodzenie — odtworzone i nazwane

`POCHODZENIE.tsv` miał dwa kształty wiersza naraz: 129 576 czterokolumnowych
i 260 842 ośmiokolumnowe z prefiksem `DUW`. Kto czytał plik jednym wzorcem,
widział połowę zapisu.

Wynik ujednolicenia stoi w `zrodla/00-tekst-jednolity/POCHODZENIE-v2.tsv`
(`kontrola/pochodzenie_ujednolic.py`). Plik zastany zostaje nietknięty jako droga
odwrotu. Jeden kształt, osiem kolumn z nagłówkiem:

`plik · galaz · sciezka_skladu · zrodlo · narzedzie · czas · pewnosc · uwaga`

| co w wierszu | wierszy |
|---|---:|
| przeniesione z kształtu czterokolumnowego | 129 576 |
| przeniesione z kształtu ośmiokolumnowego (`DUW`) | 260 842 |
| odtworzone — źródło znalezione na dysku | 213 |
| odtworzone — **pochodzenie nieznane**, akty centralne | 34 621 |
| nazwana luka — DzUrzUE, DzUrzMin, DzUrzCentr, SamorzadZaw | 141 804 |
| **razem** | **567 056** |

Akty centralne mają teraz pokrycie **pełne**: 164 410 plików składu, 164 410
wierszy — z czego 129 576 z zapisem z chwili wytworzenia, 213 odtworzonych
i 34 621 z luką nazwaną wprost.

**Dlaczego tylko 213 odtworzono.** Zbudowano indeks 198 981 plików źródłowych
w `zrodla/01-akty-prawne` po kluczu (gałąź, rok, pozycja). Dla 34 621 plików
składu w tym indeksie nie ma żadnego kandydata — bufory pobierania dla tych
roczników skasowały wcześniejsze biegi. Zapis w bazie to potwierdza: dla 34 482
z nich `akty.akt_tekst.zrodlo_plik` wskazuje na sam plik składu, czyli ładowarka
czytała już tylko skład. Dla 6 262 z nich zachowało się `sposob_wydobycia` —
narzędzie znane, plik źródłowy nie.

Luka nazwana: gałąź, data pliku, rozmiar, a gdzie się dało — narzędzie.

`DzUrzWoj` zostawiono biegowi prawa miejscowego: 1 638 264 pliki, 260 842
z pochodzeniem (15,9 %). Dopisywanie tam luk z dwóch biegów naraz skończyłoby
się stanem pośrednim.

## 2. Rozjazd treści — która strona ma rację

Porównanie md5 tekstu w bazie z plikiem kanonicznym składu, na wszystkich
164 285 wierszach:

| | wierszy | udział |
|---|---:|---:|
| tekst zgodny bajtowo | 144 520 | 88,0 % |
| różnica wyłącznie w białych znakach | 6 920 | 4,2 % |
| **rozjazd rzeczywisty** | **12 845** | **7,8 %** |

Audyt mierzył 6,2 % i 7,8 % na próbkach 600 i 400 — pomiar na całości daje
7,8 %. Z tego jednak większość nie jest wadą:

| werdykt | wierszy | udział rozjazdów |
|---|---:|---:|
| rozbieżność poniżej 3 % — dwa przebiegi wydobycia tego samego dokumentu | 7 267 | 56,6 % |
| skład krótszy o 3–50 % — **wada wydobycia do składu** | 2 124 | 16,5 % |
| baza krótsza o 3–50 % — **wada wczytania** | 1 808 | 14,1 % |
| skład krótszy o ponad połowę — **wada wydobycia do składu** | 1 521 | 11,8 % |
| baza krótsza o ponad połowę — **wada wczytania** | 125 | 1,0 % |

**Reguła rozstrzygnięcia** (przyjęta za zaleceniem audytora): strona dłuższa ma
rację, gdy druga jest jej urwanym początkiem albo zapowiedzią; przy rozbieżności
poniżej 3 % obie strony niosą ten sam dokument w dwóch przebiegach wydobycia
i wybór jednej nie traci treści.

Do naprawy zostaje **5 578 aktów** (3,4 % zasobu), a nie 12 845. Kierunek jest
dwa do jednego na korzyść bazy: 3 645 razy wadliwy jest skład, 1 933 razy baza.

**Skąd rozjazd bierze się najczęściej.** Gałąź wskaźnika źródłowego rozstrzyga:
6 829 z 12 845 rozjazdów siedzi w `eli-T` i `eli-U` — gałęziach, z których
pobierano PDF-y tekstów jednolitych. Baza wczytała pełny tekst z PDF-u, a do
składu trafiła krótka postać HTML z API ELI. Obejrzany przykład **DU/2009/1674**:
baza 85 154 znaki (pełny wyrok Trybunału Konstytucyjnego), plik składu 1 603 znaki
(zapowiedź „Treść wyroku"). Tu wadliwy jest skład, nie baza.

Sprawdzone na materiale, którego werdykt dotyczy, nie na całej próbce: w klasie
„skład krótszy o ponad połowę" (1 521 aktów) **1 160 plików składu, czyli 76,3 %,
to sama zapowiedź ELI** — nagłówek aktu i słowa „Treść wyroku" zamiast treści.
Pozostałe 361 to teksty ucięte w środku (np. DU/2004/2135 — ustawa o świadczeniach
opieki zdrowotnej: baza 831 090 znaków, skład 358 397). W obie strony ta sama
konkluzja: pełny tekst stoi w bazie.

Drugie skupisko to `eli-O-ocr` (1 981 rozjazdów) — te są w całości w klasie
„poniżej 3 %": dwa przebiegi OCR-u tego samego skanu.

## 3. Duplikaty treści — przyczyna nazwana

26 638 aktów (16,2 %) w 10 732 grupach niesie tekst bajtowo identyczny z innym
aktem. Ta sama wada stoi w składzie niezależnie od bazy: 27 011 plików w 10 804
grupach. **Baza wiernie wczytała wadliwy plik — wada jest po stronie wydobycia,
nie ładowania.**

Rozbiór grup:

| | grup |
|---|---:|
| ten sam rocznik, rozpiętość pozycji nie większa niż 30 | 10 531 |
| różne roczniki albo publikatory | 192 |
| ten sam rocznik, rozpiętość większa | 9 |

Rozkład wedle dekad nie pozostawia wątpliwości, co to jest:

| dekada | aktów | w duplikacie | udział |
|---|---:|---:|---:|
| 1920 | 9 312 | 2 295 | 24,6 % |
| 1930 | 12 048 | 4 327 | 35,9 % |
| 1940 | 5 788 | 2 931 | 50,6 % |
| 1950 | 16 645 | 6 132 | 36,8 % |
| 1990 | 14 410 | 2 626 | 18,2 % |
| 2000 | 29 638 | 3 689 | 12,4 % |
| 2010 | 33 103 | 125 | 0,4 % |
| 2020 | 24 284 | 122 | 0,5 % |

**Przyczyna: pod pozycją leży tekst całej strony dziennika, nie tekst pozycji.**
Skan strony dziennika obejmuje kilka kolejnych pozycji; wydobycie zapisało cały
odczyt strony pod nazwą każdej z nich, bez rozbioru na pozycje. Dowodzi tego
żywa pagina wewnątrz tekstu: `Dziennik Ustaw Nr 26 … Poz. 236, 237 i 238`,
`Monitor Polski Nr 91 1418 Poz. 1181, 1182 i 1183`.

Obejrzany przykład **MP/2008/558, 565, 572**: plik źródłowy
`eli-O-tekst/MP/2008/M20080565.txt` zawiera znaczniki `Poz. 558` … `Poz. 567`.
Jeden odczyt strony, zapisany dziesięć razy pod dziesięcioma nazwami.

**Czy da się to rozciąć.** Zmierzone na 10 732 grupach: tylko 792 grupy (7,4 %)
mają w tekście wszystkie pozycje grupy jako czytelny znacznik `Poz. N`,
4 350 ma część, 2 434 żadnej, a 3 156 nie ma znaczników `Poz.` w ogóle. Granica
pozycji bywa samym numerem w osobnym wierszu (`109\nUCHWAŁA Nr 83 …`), co OCR
oddaje niepewnie. Rozbiór jest wykonalny, ale to osobna robota tej samej klasy,
co bieg rozbioru aktów centralnych — **nie wchodzi w ten bieg**, żeby dwie sesje
nie cięły tego samego materiału.

**Duplikaty poza tym wzorcem — 752 akty w 201 grupach** (różne roczniki albo
publikatory) mają inną przyczynę. Dla 270 z nich nagłówek wydawcy w samym tekście
(`Warszawa, dnia … Poz. N`) wskazuje jednoznacznie **jeden** akt z grupy: ten ma
swój tekst, a pozostałe **135 aktów niesie cudzy**. Są to obwieszczenia powtarzane
co roku — ładowarka przypięła nowsze wydanie pod starszą pozycją. Te 135 dostaje
wadę `tekst-cudzy-wedle-naglowka`; wykaz w
`kontrola/sklad-cudzy-tekst-20260916.tsv`. Dla 482 nagłówka nie da się odczytać
i rozstrzygnięcia nie ma.

Zamiast tego 25 886 aktów dostaje wprost nazwaną wadę
`tekst-strony-dziennika-nie-aktu`. Dopóki nie są rozcięte, **nie wolno uznawać
tego tekstu za treść aktu** — ani w wyszukiwaniu, ani w wektorach, ani w tezowaniu.

## 4. Ścieżki `zrodlo_plik` — ujednolicone

Zastane: 71 916 ścieżek względnych, 92 369 bezwzględnych, 9 504 wskazujące na plik,
którego nie ma.

Zarzut „92 263 nie prowadzą do gałęzi `DzU` ani `MP`" **nie potwierdził się**:
prowadzą do `zrodla/01-akty-prawne/eli-O-tekst/DU/…` i `…/MP/…` — gałąź nosi tam
nazwę `DU`, nie `DzU`. To rozjazd nazewnictwa u wydawcy, nie martwe wskazanie.

Rozstrzygnięcie 9 504 martwych wskaźników wymagało sprawdzenia, co niesie plik
kanoniczny składu:

| | wierszy | rozstrzygnięcie |
|---|---:|---|
| skład niesie **ten sam** tekst co baza | 954 | wskaźnik ma zostać przestawiony na plik składu |
| skład niesie **inny** tekst | 8 550 | wskaźnika nie ruszać — nazywa skasowany PDF, czyli **jest** zapisem pochodzenia; skład niesie tam inny, krótszy tekst (pkt 2) |

Te 8 550 to `eli-T` (6 694) i `eli-U` (1 855) — PDF-y tekstów jednolitych usunięte
w trakcie sprzątania PDF-ów. Przestawienie wskaźnika na plik składu byłoby
nieprawdą: skład niesie tam inny, krótszy tekst (pkt 2).

Konwencja docelowa: postać **względna** wobec korzenia projektu.

**Zapis ścieżek wykonany w całości.** Sprawdzone w bazie: ścieżek bezwzględnych
zostało **zero**, wszystkie 162 423 wiersze niosą postać względną. Rejestr
cofnięcia ma 93 324 wiersze — 83 820 notacji i 9 504 wskaźniki martwe, czyli
komplet. Dziennik biegu (`wspolne.dziennik_biegow`, id 318) melduje 88 322
przestawienia.

**Uwaga metodyczna wyniesiona z tego biegu.** Przez kwadrans odczytywałem stan
rejestru jako 5 000 wierszy i na tej podstawie uznałem bieg za niedokończony —
mylnie. Przepisanie wiersza w `akty.akt_tekst` idzie **19 wierszy na sekundę**
(wiersz niesie cały tekst aktu, a po tabeli pisze sześć biegów), więc partia
5 000 domyka się kilka minut i **między commitami licznik nie drgnie**. Płaski
licznik nie jest dowodem, że bieg stoi — tak samo jak cisza nie jest dowodem
powodzenia. Rozstrzyga dziennik biegu i pomiar stanu docelowego, nie obserwacja
rejestru w trakcie.

Dla porównania: te same 33 tys. znaczników wad w `akty.akt` — wiersze krótkie —
weszły w **8,6 sekundy**.

Każdy akt centralny ma plik kanoniczny w składzie: sprawdzone dla wszystkich
164 285 wierszy, zero braków.

## 5. Ubytek objętości wobec PDF-u wydawcy — załączniki

Osobna wada, zgłoszona przez bieg równoległy i zmierzona tutaj: plik składu bywa
wyraźnie mniejszy od materiału źródłowego, bo HTML wydawcy nie zawiera załączników.

Porównanie znaków niebiałych, bufor `eli-sejm-pdf/*/​*.tekst.txt` wobec pliku składu,
na 17 594 parach, dla których bufor się zachował:

| | aktów |
|---|---:|
| zgodne (90–110 %) | 11 184 |
| skład większy od źródła | 4 250 |
| skład 50–90 % źródła | 1 003 |
| **skład poniżej 50 % źródła** | **1 151** |

2 154 akty dostają wady `sklad-bez-zalacznikow` (poniżej 50 %) i
`sklad-mniejszy-od-pdf-wydawcy` (50–90 %). Wykaz par:
Wykazy par:
`kontrola/sklad-ubytek-objetosci-20260916.tsv`.

**Ostrzeżenie do przekazania dalej:** jedynym nośnikiem treści tych załączników
jest bufor pobierania w `zrodla/01-akty-prawne/eli-sejm-pdf` (696 MB).
**Nie wolno go skasować**, dopóki załączniki nie wejdą do składu.

Liczba dotyczy tylko 17 594 aktów, dla których bufor istnieje. Dla pozostałych
146 691 aktów centralnych porównania nie da się zrobić — bufory skasowano.
To luka nazwana, nie wynik.

## 6. Co zapisano, jak cofnąć

Bieg `zrodlo-plik-i-wady-skladu-2026-09-16`. Skrypty:
`baza/naprawy/30_zrodlo_plik_i_wady_skladu.py` (argument `wady` — domyślnie,
`martwe` albo `wszystko`) i `baza/naprawy/31_wada_tekst_cudzego_aktu.py`.
Zapisy addytywne, partie po 5 000 w osobnych transakcjach, bieg wznawialny.

Zapisano:

| co | wierszy |
|---|---:|
| `tekst-strony-dziennika-nie-aktu` | 25 885 |
| `sklad-krotszy-od-bazy` | 2 124 |
| `baza-krotsza-od-skladu` | 1 808 |
| `sklad-urwany-wobec-bazy` | 1 521 |
| `sklad-bez-zalacznikow` | 1 133 |
| `sklad-mniejszy-od-pdf-wydawcy` | 991 |
| `tekst-cudzy-wedle-naglowka` | 135 |
| `baza-urwana-wobec-skladu` | 125 |
| **znaczników wad razem** | **33 722** |
| przestawionych ścieżek | 4 613 |

Sprawdzian, nie cisza: dla każdego z ośmiu znaczników liczba wierszy w rejestrze
cofnięcia równa się liczbie aktów niosących ten znacznik w `akty.akt` — osiem
zgodności na osiem.

Rejestry cofnięcia:
- `naprawy.zrodlo_plik_przed_20260916` — wartość ścieżki przed i po, z powodem;
- `naprawy.wady_przed_20260916` — każdy znacznik wady dopisany przez ten bieg.

Cofnięcie w całości:

```sql
UPDATE akty.akt_tekst t SET zrodlo_plik = r.zrodlo_plik_przed
  FROM naprawy.zrodlo_plik_przed_20260916 r
 WHERE r.akt_id = t.akt_id AND r.bieg = 'zrodlo-plik-i-wady-skladu-2026-09-16';
UPDATE akty.akt a SET wady = array_remove(a.wady, r.wada)
  FROM naprawy.wady_przed_20260916 r
 WHERE r.akt_id = a.id AND r.bieg = 'zrodlo-plik-i-wady-skladu-2026-09-16';
```

`POCHODZENIE-v2.tsv` stoi obok pliku zastanego — cofnięcie to usunięcie jednego
pliku, którego nikt jeszcze nie czyta. Przełączenie czytelników na nowy kształt
zostaje decyzją Operatora.

W `zrodla/` nic nie skasowano.

## 7. Co zostaje i dlaczego

| pozycja | wielkość | dlaczego zostaje |
|---|---:|---|
| rozbiór stron dziennika na pozycje | 20 105 aktów | **rozcięte 17.09.2026: 5 780 aktów w 3 181 grupach, precyzja 0,9953** (`ROZCIECIE-STRON-DZIENNIKA.md`); sześć źródeł granicy sprawdzonych, obszar zamknięty |
| naprawa 3 645 aktów, gdzie skład jest urwany | 3 645 | tekst pełny stoi w bazie; przepisanie do składu to osobny bieg z pomiarem na materiale, który rusza |
| naprawa 1 933 aktów, gdzie baza jest urwana | 1 933 | tekst pełny stoi w składzie; wczytanie różnicy, nie całości |
| dołożenie załączników z bufora PDF | 2 154 | wymaga rozstrzygnięcia, czy doklejać pdftotext do czystego HTML-a, czy składać akt od nowa |
| pochodzenie 34 621 aktów centralnych | 34 621 | nieodtwarzalne — bufory skasowane; luka nazwana, nie milcząca |
| pochodzenie `DzUrzWoj` | 1 377 422 plików | działka biegu prawa miejscowego |

## 8. Co przekazać dalej

- **Nie kasować `zrodla/01-akty-prawne/eli-sejm-pdf`** (696 MB). To jedyny nośnik
  treści załączników 1 133 aktów. Bieg, który chciał wycofać ten bufor, wstrzymał
  się słusznie.
- **Wyszukiwanie, wektory i tezowanie mają pomijać akty ze znacznikiem
  `tekst-strony-dziennika-nie-aktu`.** Pod nimi nie leży ich treść; wektor z takiego
  tekstu opisuje cudzą pozycję. Po biegu `rozciecie-stron-dziennika-2026-09-17`
  znacznik niesie **20 105 aktów** zamiast 25 885 — 5 780 wróciło do użytku.
- **Bieg rozbioru aktów centralnych** dostał wykaz materiału do rozcięcia:
  `kontrola/sklad-strony-dziennika-20260916.tsv`, 25 886 aktów w 10 531 grupach.
  Wykonany 17.09.2026; co zostało i dlaczego —
  `kontrola/sklad-strony-dziennika-pozostaje-20260917.tsv`.
- **`POCHODZENIE-v2.tsv` stoi obok, nikt go jeszcze nie czyta.** Przełączenie
  czytelników na jeden kształt wiersza zostaje decyzją Operatora.

## 9. Stan na 17.09.2026, godz. 01:30 — co przejęły biegi równoległe

Ustalenia tego dokumentu zostały podjęte przez inne biegi jeszcze tej nocy.
Przeliczone na żywym materiale, nie przepisane z ich meldunków:

| pozycja | było | jest |
|---|---:|---:|
| akty z tekstem strony dziennika | 25 886 | 20 105 (rozcięto 5 781) |
| ubytek objętości — poniżej 50 % | 1 133 | 303 |
| ubytek objętości — 50–90 % | 991 | 254 |

Bieg `rozciecie-stron-dziennika` (`baza/naprawy/32_…`) rozcina wykaz z pkt 3.
Bieg `sklad-zrodlem-prawdy-2026-09-16` dołożył załączniki z bufora PDF wydawcy —
**58,3 mln znaków w 1 594 aktach** — i osobno poprawił dobór źródła regułą
„zapowiedź nie wygrywa z treścią", czyli dokładnie tak, jak rozstrzyga pkt 2.

**1 567 moich znaczników ubytku przestało opisywać stan faktyczny.** Zdjąłem je
biegiem `zdjecie-wad-ubytku-2026-09-17`
(`baza/naprawy/33_zdejmij_wady_ubytku_domkniete.py`) — ale wyłącznie tam, gdzie
**ponowny pomiar** pokazał plik składu na co najmniej 90 % objętości bufora
wydawcy; w 557 aktach ubytek nadal stoi i znacznik zostaje. Zdjęte znaczniki wraz
z obiema miarami leżą w `naprawy.wady_zdjete_20260917`; cofnięcie w metryce biegu.
Znacznik, który przestał być prawdziwy, jest gorszy niż brak znacznika.

`akty.akt_tekst` ma 162 423 wiersze wobec 164 285 z chwili pomiaru — 1 862 wiersze
wycofał bieg `sklad-zrodlem-prawdy` jako przepisania poza swoją działką
(`41_cofnij_teksty_jednolite.py`, własny dziennik odwrotu). Liczby w pkt 1–5 mają
godzinę 16.09 i do nich się odnoszą.

Sprawdzian po tych zmianach: osiem znaczników, osiem zgodności rejestr ↔ `akty.akt`.
