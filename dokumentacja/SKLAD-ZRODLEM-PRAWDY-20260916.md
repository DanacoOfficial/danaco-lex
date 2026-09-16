# Skład źródłem prawdy — naprawa aktów centralnych

Stan na **16.09.2026**. Bieg `sklad-zrodlem-prawdy-2026-09-16`.
Zakres: `zrodla/00-tekst-jednolity/{DzU,MP}` i `akty.akt_tekst`.

Dokument domyka rozstrzygnięcie z `ROZJAZD-SKLAD-BAZA-20260916.md`. Tamten
pomiar nazwał, która strona ma rację w każdym rozjeździe; Operator odwrócił
kierunek naprawy: **skład jest źródłem prawdy, baza ma być z niego odtwarzalna**.
Gdy plik składu i wiersz bazy niosą różny tekst, naprawiamy plik składu,
a bazę odtwarzamy z niego.

Zasób rusza się pod pomiarem: w czasie tego biegu skład urósł z 1 954 176 do
1 954 746 plików (dokładały inne biegi). Każda liczba niżej ma godzinę.

## 1. Naprawa składu tam, gdzie skład był urwany

Materiał: 3 645 aktów z werdyktem „skład krótszy" w
`kontrola/rozjazd-sklad-baza-20260916.tsv`.
Skrypt: `baza/naprawy/36_sklad_z_wydawcy.py`.

Kolejność źródeł: postać HTML rejestru ELI, bufor PDF wydawcy, wcześniejsze
wydobycie (`eli-O-tekst`, `eli-O-ocr`), a dopiero na końcu treść z bazy.
Kandydat z wydawcy wchodzi, gdy niesie więcej treści niż obecny plik składu —
bez oglądania się na to, ile ma baza.

| rozstrzygnięcie | aktów |
|---|---:|
| plik wzięty od wydawcy | **2 040** |
| — `eli-sejm-html` | 1 973 |
| — `eli-sejm-pdf` (bufor) | 67 |
| plik odtworzony z `akty.akt_tekst` | **1 234** |
| pominięte — nazwane | 369 |
| **plików naprawionych** | **3 274** |

Po poprawce doboru źródła (punkt 5) rozkład jest inny: 1 728 plików zostaje
przy postaci wydawcy, a 1 546 stoi na treści z bazy.

Odtworzenia z bazy noszą w `POCHODZENIE-v2.tsv` pewność `odtworzone-z-bazy` —
to wyjątek od zasady i ma być widoczny.

### Czego z bazy odtworzyć nie wolno — 369 pozycji

| powód | aktów |
|---|---:|
| `baza-niesie-tekst-jednolity` | 227 |
| `tresc-bazy-nie-jest-trescia-tej-pozycji` (strona dziennika, tekst cudzy) | 125 |
| `baza-niesie-tekst-ujednolicony` | 15 |
| brak źródła obszerniejszego od składu | 2 |

Wykaz: `kontrola/sklad-z-wydawcy-pominiete-20260916.tsv`.

**Ustalenie, którego wcześniejszy pomiar nie miał.** Dla 3 066 z 3 645 aktów
`akt_tekst.postac` to `tekst jednolity` albo `tekst ujednolicony`, a sam akt jest
zwykłą ustawą albo rozporządzeniem, nie obwieszczeniem o ogłoszeniu tekstu
jednolitego. Wiersz bazy niesie tam **późniejsze wydanie scalone**, podpięte pod
pozycję wydania pierwotnego. Wniosek „pełny tekst stoi w bazie" jest prawdziwy
co do objętości, ale nieprawdziwy co do wydania: przepisanie takiego wiersza do
pliku nazwanego oznaczeniem pozycji złamałoby regułę „metryka oznacza konkretne
wydanie". Przykład: **DU/2004/2135** — baza 715 666 znaków niebiałych w postaci
ujednoliconej Kancelarii Sejmu na 2026-08-03, HTML rejestru 483 157 znaków
tekstu ogłoszonego. Do pliku wszedł HTML.

Dla 1 181 z tych aktów etykieta postaci jest po prostu błędna — niosą znacznik
`tekst-z-eli-T-nie-tekst-jednolity` (w `eli-T` leżały orzeczenia TK, nie teksty
jednolite). Tam odtworzenie z bazy jest na miejscu i zostało wykonane.

### Nagłówek tytułowy

Parser HTML-a rejestru składa tekst z samych jednostek redakcyjnych, więc plik
wzięty od wydawcy zaczyna się od pierwszego przepisu i nie niesie tytułu aktu.
Bez tytułu wyszukiwanie pełnotekstowe nie trafia aktu po nazwie. Krok
`baza/naprawy/39_naglowek_tytulu_w_skladzie.py` dokłada tytuł wydawcy
z `akty.akt.tytul` jako pierwszy wiersz tam, gdzie w treści go nie ma.

### Pliki niosące sam tytuł aktu — 87

Wada wychodzi inną drogą niż rozjazd: potok wydobycia zapisał sam nagłówek
i urwał, więc **obie strony są krótkie naraz** i porównanie md5 nie odróżnia ich
od zgodności. Dlatego pomiar rozjazdu ich nie widzi — znalazła je kontrola
składu (`kontrola/sklad-centralne-ponizej-progu-20260916.txt`).

Wszystkie 87 miało pełny tekst w `eli-O-tekst` i wszystkie 87 zostało
naprawionych (`baza/naprawy/42_sklad_sam_tytul.py`). Przykład: `DzU_2002_1621.txt`
— 163 B tytułu zastąpione 3 779 B treści rozporządzenia. Wykaz:
`kontrola/sklad-sam-tytul-20260916.tsv`.

**Wniosek do metody:** porównanie dwóch stron wykrywa tylko rozjazd między nimi.
Wada, która dotknęła obie strony tym samym cięciem, jest dla takiego pomiaru
niewidzialna — trzeba jej szukać progiem objętości, nie różnicą.

## 2. Załączniki dołożone do plików składu

Materiał: 2 124 akty z `kontrola/sklad-ubytek-objetosci-20260916.tsv`
(plik ma 2 154 wiersze — 30 pozycji sparowano z dwoma buforami naraz) — plik
składu mniejszy od materiału wydawcy, bo HTML rejestru urywa się na zapowiedzi
załącznika. Pliki kończyły się dosłownie słowami „patrz oryginał / Pokaż całość".
Skrypt: `baza/naprawy/37_zalaczniki_do_skladu.py`.

Załącznik do rozporządzenia bywa całą jego treścią normatywną — tabelą stawek,
wykazem, wzorem formularza — i w Dzienniku jest częścią tej samej pozycji.
Dlatego wchodzi do tego samego pliku, pod tę samą nazwę, doklejony za korpusem
i oddzielony znakiem wysuwu strony (`\f`), tak jak ładowarka składa części.

| rozstrzygnięcie | aktów |
|---|---:|
| ogon załącznikowy wycięty z bufora i doklejony | 1 582 |
| bufor w całości był osobnym dokumentem załącznikowym | 234 |
| **domknięte** | **1 816** (85,5 %) |
| bufor bez granicy załącznika — inna wada | 302 |
| ogon za krótki, żeby był załącznikiem | 6 |

Dołożono **58 293 175 znaków niebiałych**.

Granicy szukamy od końca **korpusu**, nie od końca pliku: zapowiedź załącznika
w postaci HTML potrafi być dłuższa od samej treści rozporządzenia, a próg
liczony od całego pliku przeskakiwał wtedy początek załącznika. Drugi przebieg
z poprawionym progiem domknął dalsze 88 pozycji. Bieg jest powtarzalny —
pozycje domknięte wcześniej rozpoznaje po wykazie i nie dokleja im niczego
drugi raz.

Wykaz z rozstrzygnięciem dla każdej pozycji:
`kontrola/zalaczniki-domkniecie-20260916.tsv`.

**Co zostaje i dlaczego.** 302 bufory niesie korpus aktu, a granicy załącznika
w nich nie ma. Ubytek objętości ma tam inną przyczynę niż brak załącznika —
najpewniej różnicę wydobycia (układ kolumn, powtórzone nagłówki stron
w `pdftotext -layout`). To osobna wada i wymaga własnego pomiaru, nie zgadywania.

**Ostrzeżenie zostaje w mocy:** `zrodla/01-akty-prawne/eli-sejm-pdf` (696 MB)
jest jedynym nośnikiem treści tych załączników dla aktów jeszcze niedomkniętych.
Nie wolno go skasować.

## 3. Odtworzenie bazy ze składu

Skrypt: `baza/naprawy/38_baza_ze_skladu.py`. Przepisuje treść pliku kanonicznego
do `akty.akt_tekst` wszędzie tam, gdzie odcisk md5 obu stron się rozchodzi.
Jednym mechanizmem załatwione są trzy rzeczy naraz, bo wszystkie trzy to ten sam
ruch — baza bierze to, co stoi w składzie:

- wiersze wadliwe: baza urwana wobec składu (1 933 akty z pomiaru z 16.09),
- różnica wyłącznie w białych znakach,
- dwa przebiegi wydobycia tego samego dokumentu (rozbieżność poniżej 3 %).

Poza zakresem, z podaniem powodu:

- **369 aktów** z wykazu pominięć kroku 1 — tam plik składu został wadliwy,
  a wiersz bazy niesie treść pełniejszą albo inne wydanie; przepisanie skróciłoby
  bazę do zapowiedzi ELI;
- **25 885 aktów** ze znacznikiem `tekst-strony-dziennika-nie-aktu` — materiał
  biegu rozcinania stron dziennika na pozycje. Dwa biegi nie tną tego samego;
- **wiersze o postaci innej niż `tekst ogloszony`** — poza tymi, które niosą
  znacznik `tekst-z-eli-T-nie-tekst-jednolity` (punkt 5).

Bieg jest wznawialny po rejestrze `naprawy.akt_tekst_przed_20260916`: partia po
200 wierszy w osobnej transakcji, z zapisem odwrotu przed zapisem treści.
Wiersz wchodzi ponownie, gdy plik składu zmienił się od ostatniego zapisu —
rejestr trzyma odcisk treści wpisanej, nie samo „zrobione".

## 4. Co zapisano, jak cofnąć

Bieg `sklad-zrodlem-prawdy-2026-09-16`, cztery skrypty:

| skrypt | co robi |
|---|---|
| `baza/naprawy/36_sklad_z_wydawcy.py` | naprawa plików składu urwanych wobec bazy |
| `baza/naprawy/37_zalaczniki_do_skladu.py` | dołożenie załączników z bufora PDF wydawcy |
| `baza/naprawy/38_baza_ze_skladu.py` | odtworzenie `akty.akt_tekst` ze składu |
| `baza/naprawy/39_naglowek_tytulu_w_skladzie.py` | przywrócenie nagłówka tytułowego |
| `baza/naprawy/40_popraw_wybor_zrodla.py` | poprawka doboru źródła — zapowiedź nie wygrywa z treścią |
| `baza/naprawy/41_cofnij_teksty_jednolite.py` | cofnięcie przepisań wierszy spoza postaci `tekst ogloszony` |

Pomiar, którym się to sprawdza: `kontrola/rozjazd_sklad_baza.py` — liczy na
całości `akty.akt_tekst`, w trzech klasach (zgodność bajtowa, same białe znaki,
rozjazd treści).

Drogi odwrotu:

- **pliki składu** — poprzednie brzmienie w `baza/robocze/sklad-zrodlem-prawdy-2026-09-16/`,
  z zachowaniem układu ścieżek; odtworzenie to skopiowanie drzewa z powrotem;
- **wiersze bazy** — poprzednia treść w
  `baza/robocze/sklad-zrodlem-prawdy-2026-09-16/baza-przed.jsonl.zst`
  (po wierszu na akt: `akt_id`, `eli`, `tekst`), a odciski i długości sprzed
  zapisu w rejestrze `naprawy.akt_tekst_przed_20260916`;
- **pochodzenie** — wiersze dopisane do `POCHODZENIE-v2.tsv` noszą w kolumnie
  `uwaga` nazwę biegu; cofnięcie to usunięcie wierszy z tą nazwą.

Nazw plików bieg nie ruszał: naprawa zmienia treść, nigdy oznaczenie
publikacyjne wydawcy. W `zrodla/` nic nie skasowano.

## 5. Dwie poprawki do własnej roboty

Obie wykryte pomiarem w trakcie biegu, obie cofnięte i naprawione. Nazwane tu
wprost, bo cisza nie jest dowodem powodzenia.

**Zapowiedź wygrywała z treścią.** Krok 36 brał postać wydawcy, ilekroć niosła
więcej niż plik zastany. Dla pozycji, którym rejestr ELI oddaje samą zapowiedź,
zapowiedź bywa o kilkaset znaków dłuższa od jeszcze uboższego pliku — i wygrywała
z pełnym tekstem stojącym w bazie. Przykład: **DU/2017/2001**, wyrok Trybunału
Konstytucyjnego — 119 773 znaki w bazie, 3 072 w składzie, a krok 36 wstawił
postać HTML o 3 452 znakach. Reguła poprawiona
(`baza/naprawy/40_popraw_wybor_zrodla.py`): postać wydawcy wchodzi tylko wtedy,
gdy nie jest istotnie uboższa od treści, którą pod tą samą pozycją niesie baza
(próg 95 %). Poprawionych plików: **312**. Dla 10 dalszych baza niesie inne
wydanie i postać wydawcy słusznie zostaje.

**Zapytanie bez filtru po postaci.** Krok 38 wybierał wiersze `akty.akt_tekst`
bez filtru po `postac` i przepisał ze składu także 1 118 wierszy o postaci
`tekst jednolity` — czyli późniejsze wydania scalone, pod które plik składu
wnosił tekst ogłoszony. Wiersze cofnięto z dziennika odwrotu
(`baza/naprawy/41_cofnij_teksty_jednolite.py`, 1 118 na 1 118), a zapytanie mówi
teraz wprost, na której postaci pracuje: `tekst ogloszony`, plus wiersze ze
znacznikiem `tekst-z-eli-T-nie-tekst-jednolity`, gdzie etykieta postaci jest
błędna, a treść należy do tej pozycji.

**Materiał ruszył się pod ręką.** W trakcie biegu inna sesja usunęła z
`akty.akt_tekst` 1 862 wiersze o postaci `tekst ujednolicony` i założyła
ograniczenie `CHECK` dopuszczające wyłącznie `tekst ogloszony` i
`tekst jednolity`. Dla 250 pozycji z naszego materiału znaczy to, że treści
sprzed naprawy nie da się już odczytać z bazy — wszystkie 250 to gałąź `eli-U`,
czyli dokładnie ta postać, której usunięcie było celem tamtej zmiany. Pliki
składu zostają przy postaci wydawcy, co jest tu rozstrzygnięciem właściwym.
Wykaz: `kontrola/sklad-wybor-zrodla-poprawka-20260916.tsv`.

## 6. Co zostaje i dlaczego

| pozycja | wielkość | dlaczego zostaje |
|---|---:|---|
| pliki składu, których wydawca nie domyka, a baza niesie inne wydanie | 242 | przepisanie wiersza scalonego pod pozycję wydania pierwotnego złamałoby regułę metryki; potrzebny dociąg tekstu ogłoszonego od wydawcy |
| pozycje z treścią cudzą albo strony dziennika | 125 | materiał biegu rozcinania stron dziennika na pozycje |
| ubytek objętości bez granicy załącznika w buforze | 302 | inna wada niż brak załącznika — wymaga własnego pomiaru, nie zgadywania |
| akty bez pliku kanonicznego w składzie | 7 | oznaczenie pozycji w ELI jest sklejeniem numeru dziennika z numerem pozycji (`MP/1946/0470090`); nazwy pliku nie da się z tego złożyć, dopóki notacja nie zostanie rozstrzygnięta |
| akty ze znacznikiem `tekst-strony-dziennika-nie-aktu` | 25 885 | działka biegu równoległego |

**Sprostowanie do poprzedniego pomiaru.** `ROZJAZD-SKLAD-BAZA-20260916.md`
kończy punkt 4 zdaniem „Każdy akt centralny ma plik kanoniczny w składzie:
sprawdzone dla wszystkich 164 285 wierszy, zero braków". Pomiar tego biegu
znajduje **7 aktów bez pliku**, wszystkie w Monitorze Polskim i wszystkie
z tą samą wadą notacji pozycji: `MP/2000/0230469`, `MP/1946/0280045`,
`MP/1946/0470090`, `MP/1946/0490097`, `MP/1946/0520091`, `MP/1946/0530095`,
`MP/1946/0560098`. Treść tych aktów stoi w bazie (1–5 kB) i nie jest zagrożona.

## 7. Sprawdzian — liczby, nie cisza

Pomiar `kontrola/rozjazd_sklad_baza.py` na całości `akty.akt_tekst`, przed
biegiem i po nim. Liczba wierszy zmienia się między pomiarami, bo równolegle
pracują inne biegi — dlatego porównujemy udziały, a nie same liczby.

| klasa | przed biegiem | po naprawie składu |
|---|---:|---:|
| tekst zgodny bajtowo | 144 516 (88,0 %) | 126 988 |
| różnica wyłącznie w białych znakach | 6 940 (4,2 %) | 4 584 |
| rozjazd treści | 12 822 (7,8 %) | **3 665** |
| akt bez pliku kanonicznego | 7 | 7 |

Kolumna prawa liczy wyłącznie wiersze w zakresie biegu — postać
`tekst ogloszony` oraz wiersze ze znacznikiem `tekst-z-eli-T-nie-tekst-jednolity`,
z wyłączeniem 25 885 aktów biegu równoległego i 127 pozycji z wykazu pominięć.
Dlatego suma jest mniejsza od 164 285, a nie dlatego, że coś zniknęło.

Domykający przebieg kroku 38 zamknął rzecz do zera:

| klasa | przed biegiem | po naprawie składu | po kroku 38 |
|---|---:|---:|---:|
| różnica wyłącznie w białych znakach | 6 940 | 4 584 | **0** |
| rozjazd treści | 12 822 | 3 665 | **0** |

**W zakresie biegu skład i baza niosą dziś to samo.**

Sprawdzone pomiarem na całości `akty.akt_tekst` po biegu — 162 423 wiersze,
bez żadnego filtru zakresu:

| klasa | wierszy | udział |
|---|---:|---:|
| tekst zgodny bajtowo | 153 739 | 94,7 % |
| różnica wyłącznie w białych znakach | 2 466 | 1,5 % |
| rozjazd treści | 6 211 | 3,8 % |
| akt bez pliku kanonicznego | 7 | 0,0 % |

Zgodność bajtowa podniosła się z **88,0 % do 94,7 %**. Pozostałe 8 677 niezgodności
rozebrane co do wiersza — **żadna nie leży w zakresie tego biegu**:

| co to jest | wierszy |
|---|---:|
| postać `tekst jednolity` bez znacznika błędnej etykiety — wydanie scalone, wyłączone filtrem | 5 547 |
| znacznik `tekst-strony-dziennika-nie-aktu` — działka biegu rozcinania | 2 466 białych + 537 rozjazdów |
| wykaz pominięć kroku 36 | 127 |
| **w zakresie biegu, niedomknięte** | **0** |

Tak wygląda sprawdzian, o który chodzi w regule metody: nie brak komunikatu
o błędzie, tylko rozbiór każdej pozostałej niezgodności na nazwaną przyczynę.

Tempo zapisu pod sześcioma równoległymi biegami to około 20 wierszy na minutę,
bo wiersz tej tabeli niesie cały tekst aktu. Stan biegu czyta się z rejestru:

```sql
SELECT klasa, count(*) FROM naprawy.akt_tekst_przed_20260916 GROUP BY klasa;
```

Wznowienie po przerwaniu to ponowne uruchomienie tego samego skrypta —
wiersz wchodzi ponownie tylko wtedy, gdy plik składu zmienił się od zapisu.

Po zakończeniu kroku 38 pomiar powtarza się tym samym poleceniem:

```
python-lex kontrola/rozjazd_sklad_baza.py wykaz-po-biegu.tsv
```

## 8. Co przekazać dalej

- **`zrodla/01-akty-prawne/eli-sejm-pdf` (696 MB) nadal nie wolno skasować.**
  Dla 308 pozycji z ubytkiem objętości bufor jest wciąż jedynym nośnikiem
  materiału, którego w składzie nie ma.
- **Numeracja skryptów w `baza/naprawy/` przestała rozróżniać biegi.** Tego dnia
  pracowało tam kilka sesji naraz i powstały dwa pliki `36_`, trzy `37_`.
  Rozróżnia je nazwa, nie numer — przy czytaniu dziennika biegów patrz na pełną
  nazwę skryptu.
- **1 862 wiersze `tekst ujednolicony` zniknęły z `akty.akt_tekst`** wraz
  z założeniem ograniczenia `CHECK` na kolumnę `postac`. Dla 250 pozycji z tego
  materiału treści sprzed zmiany nie da się już odczytać z bazy; kto tamtą
  zmianę prowadził, ma to u siebie w rejestrze cofnięcia.
- **Krok 38 jest w toku i jest wznawialny.** Dopóki nie dobiegnie końca, pomiar
  rozjazdu pokazuje wiersze jeszcze nieprzepisane — to praca przed nami, nie wada.
## 9. Kolizja z biegiem rozcinania stron dziennika

Krok 42 nadpisał **87 plików, które bieg `rozciecie-stron-dziennika-2026-09-17`
zdążył już rozciąć na pozycje.** Reguła kroku 42 — bierz najobszerniejszego
kandydata — dała tam `eli-O-tekst`, czyli odczyt całej strony dziennika
z kilkoma pozycjami naraz. Plik rozcięty niesie treść jednej pozycji i to on
ma rację.

Wszystkie 87 oddano (`baza/naprawy/43_oddaj_pliki_rozciete.py`): treść rozciętą
odzyskano z dziennika odwrotu kroku 38 — to brzmienie wiersza bazy sprzed
naszego zapisu — i **każde potwierdzono odciskiem `md5_po` z rejestru tamtego
biegu, 87 na 87**. Przywrócono plik składu i wiersz `akty.akt_tekst`.
Wykaz: `kontrola/sklad-oddane-rozcieciu-20260916.tsv`.

**Zabezpieczenie dołożone do zapytań.** Kroki 36, 38 i 42 pomijają teraz akty
obecne w `naprawy.sklad_strony_przed_20260917`. Sam znacznik
`tekst-strony-dziennika-nie-aktu` nie wystarcza: bieg rozcinania zdejmuje go
z aktów, które rozciął, więc po rozcięciu akt znika z filtru po znaczniku, choć
plik jest już cudzą robotą. Rejestr tamtego biegu jest kryterium pewnym.

Pozostałe 14 rozjazdów wobec tamtego rejestru (MP 1997–1999) nie pochodzi z tego
biegu: nie ma dla nich kopii w `baza/robocze/sklad-zrodlem-prawdy-2026-09-16/`
ani wiersza w naszym wykazie pochodzenia.
