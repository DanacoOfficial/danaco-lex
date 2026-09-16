# Żywa pagina dziennika wklejona w treść aktu — wada wydobycia tekstu

Ustalone: 2026-09-16, na prawie miejscowym. **Dotyczy całej bazy, nie jednego obszaru.**
Ta sama wada wyszła tego dnia na aktach centralnych, gdzie OCR skanów dwułamowych
rozsypuje kolejność czytania i psuje numerację jednostek.

## Na czym polega

Skład PDF-a powtarza na każdej stronie żywą paginę dziennika urzędowego. Wydobycie
tekstu bierze ją za treść i wkleja w środek przepisu. OCR dodatkowo gubi w niej litery,
bo pagina jest drobna i stoi przy krawędzi strony:

```
…w Dzienniku Urzędowym Województwa Dolnośląskiego. Przewodnicząca Rady Miejskiej:
Bogusława Potocka Dz enn k U zędowy Wo ewódz wa Do noś ąsk ego – 30 – Poz 35 Za ączn k…
```

`Dziennik Urzędowy Województwa Dolnośląskiego` zamienia się w `Dz enn k U zędowy
Wo ewódz wa Do noś ąsk ego`, a `Załącznik` w `Za ączn k`.

## Dlaczego to boli

Nagłówek załącznika przestaje być rozpoznawalny, więc **granica części normatywnej
przepada**. Ostatni paragraf aktu wchłania cały załącznik — w prawie miejscowym dawało
to jednostki po 60–90 tysięcy znaków, brane potem za tabelę wziętą za treść przepisu.

Powód odkładany do kolejki mówił „jednostka dłuższa niż próg — tabela wzięta za treść",
co kierowało pracę na rozpoznawanie tabel. To był fałszywy trop: próg długości jest
objawem, przyczyną jest zgubiona granica załącznika.

## Pomiar

Próbka 1000 aktów prawa miejscowego odłożonych z tym powodem: żywa pagina w treści
w **100 %** przypadków. W 43 % segmentator nie znalazł ani jednej granicy załącznika.

## Co z tym zrobiono

`baza/segmentacja/lokalne_jednostki.py` odsiewa przed rozbiorem żywą paginę i stopkę
strony (`WZ_ZYWA_PAGINA`, `WZ_STOPKA_STRONY`) oraz rozpoznaje nagłówek załącznika
w postaci nadgryzionej przez OCR (`WZ_ZALACZNIK_OCR`). Zysk zmierzony na tej samej
próbce: **2,1 %** — za mało, żeby uznać sprawę za zamkniętą, ale reguła jest poprawna
i została w kodzie, bo pagina nigdy nie jest treścią przepisu.

## Gdzie naprawdę leży rozwiązanie

**Po stronie wydobycia tekstu, nie segmentatora.** Segmentator sprząta po wadzie, której
nie powinien dostać. Właściwe naprawy, w kolejności skuteczności:

1. Odcinać żywą paginę przy wydobyciu z PDF-a — pagina ma stałe położenie na stronie,
   więc obcięcie marginesu góra/dół załatwia ją bez zgadywania po treści.
2. Dla skanów dwułamowych wymusić kolejność czytania po łamach, zanim pójdą do OCR-u.
3. Dopiero na końcu reguły tekstowe takie jak te w segmentatorze.

Dopóki punkt 1 nie jest zrobiony, każdy kolejny obszar bazy dostanie tę samą wadę.

## Czego nie próbować od nowa

- **Rozpoznawania tabel po strukturze wiersza** — sprawdzone, to nie jest przyczyna.
- **Ucinania korpusu na podpisie organu** — sprawdzone na 1000 aktach, zysk 1,9 %
  wobec 2,1 % bez tej reguły, czyli żaden. Zmiana została wycofana.

## Ponowne wydobycie z obcięciem marginesu — sprawdzone i odrzucone

Rozważone 2026-09-16 jako „usunięcie przyczyny zamiast łatania skutku". **Nie wykonane.**
Trzy ustalenia, każde wystarczające samo w sobie:

1. **Źródłowych PDF-ów nie ma.** `pozyskiwanie/akty-lokalne/pobierz_tekst_vps.py` zapisuje
   w nagłówku: „PDF trafia do bufora, pdftotext robi z niego tekst, PDF znika". W składzie
   `zrodla/01-akty-prawne/lokalne` zostało 56 PDF-ów przy 1,63 mln plików tekstu. Ponowne
   wydobycie wymagałoby pobrania ok. 43 tys. PDF-ów z serwerów szesnastu wydawców.
2. **Równoległy bieg nad aktami centralnymi zmierzył tę samą drogę na skanach, które już
   ma na dysku**: cięcie strony na łamy przed OCR-em wyprostowało 1 akt na 24 (ok. 4 %),
   a świeży OCR bywał słabszy od tekstu już w bazie — w 12 z 24 aktów nie dał ani jednego
   znacznika `Art.` czy `§`. Przy takim zysku pobranie nie ma uzasadnienia.
3. **Lustrzana wada nie występuje.** Na aktach centralnych plik niósł całą stronę dziennika,
   więc przed własnym `Art. 1` stał ogon pozycji poprzedniej — zdjęcie głowy odzyskało tam
   9 410 aktów. W prawie miejscowym sprawdzono odwrotność (cudzy początek *po* akcie) na
   próbce losowej 600 aktów z grupy: **1,0 %**. W 85 % numeracja w ogóle nie wraca do
   jedynki, bo ogonem jest załącznik — tabela budżetowa bez znaczników paragrafu.

## Skład grupy „luka w numeracji" (53 235)

Próbka losowa 600 aktów z całości grupy:

| ustalenie | udział |
|---|---:|
| numery paragrafów rosną — kolejność czytania poprawna | 59,3 % |
| jedno cofnięcie (załącznik albo cytat) | 21,7 % |
| wiele cofnięć — podejrzenie czytania w poprzek łamów | 18,0 % |

Ponowne wydobycie mogłoby dotyczyć najwyżej tych 18 %, nie całej grupy.

## Rozplatanie dwóch łamów z samego tekstu — sprawdzone i odrzucone

Ustalone 2026-09-16, na prawie miejscowym. **Nie budować tego po raz drugi.**

Dziennik urzędowy województwa składa akty w dwóch łamach. `pdftotext -layout` zachowuje
geometrię strony, więc oba łamy stoją w TYM SAMYM wierszu, rozdzielone pasem spacji:

```
·······§·1.1.·Zasiłek·celowy·na·ekonomiczne·usamodzielnienie,
w·dalszej·treści·zwany·zasiłkiem,·może·być·przyznany·osobom··············§·2.·Decyzję·o·przyznaniu…
```

Segmentator czyta wiersz od lewej do prawej i przeplata dwa niezależne ciągi przepisów:
`§ 1, § 7, § 2, § 8…`. Stąd bierze się kształt `[1, 2, 7, 3, 8, 4, 9, 10]`, widoczny
w grupie „luka w numeracji".

**To NIE wymaga PDF-a** — pas widać w samym tekście z bazy, więc zarzut „źródeł nie ma"
tej drogi nie zamyka. Dlatego zbudowano ją i zmierzono.

### Co zbudowano

Moduł szukał pasa spacji w środkowym pasmie strony, wyznaczał, od którego wiersza strona
jest dwułamowa (blok tytułowy jest jednołamowy i pas przecina), po czym czytał łam lewy
całej strony, potem prawy. Twardy warunek: **za granicą łamów ani jeden wiersz nie może
nieść znaku w miejscu cięcia** — inaczej cięcie rozdziera wyraz.

Wariant z cięciem dobieranym osobno dla każdego wiersza (przerwa najbliższa pasowi)
zmierzono także: **0,4 %** wobec 3,4 % dla cięcia w stałej kolumnie. Odrzucony.

### Pomiar

Próbka losowa 800 aktów z otwartej grupy „luka w numeracji":

| ustalenie | wynik |
|---|---:|
| strony rozpoznane jako dwułamowe | 287 (35,9 %) |
| tokeny po rozplocie identyczne z oryginałem | **287 / 287** |
| akt przechodzi bramkę po rozplocie (kolejka → przyjęty) | **27 (3,4 %)** |
| akty tnące się czysto, które rozplot by zmienił | 110 / 800 (13,8 %) |

Rozplot nigdy nie gubi ani nie rozdziera wyrazu — warunek twardy działa. Zysk 3,4 %.

### Dlaczego odrzucone

**Precyzja liczona na materiale, który zmiana DOKŁADA** — przegląd ręczny 16 aktów
przyjętych dopiero po rozplocie: **10 poprawnych, 6 rozsypanych, czyli około 0,6**.
Próg projektu to 0,98.

Bramka ciągłości 1..k tego nie łapie, bo **tekst przeplatany bywa ciągły w numeracji**.
Przykład `978006`: numeracja §§ 1–7 nienaganna, a treść ustępu brzmi „Dotacja będzie
przekazywana do ostatniego dziecięcy na terenie Miasta Jelenia Góra mogą ubie- dnia
miesiąca" — dwa łamy wplecione w siebie wewnątrz jednej jednostki. Obok tego `1517944`
rozplótł się bez zarzutu. Bramka przepuszcza oba tak samo.

To ten sam kształt porażki, co „zdjęcie głowy" na aktach centralnych: warunek ciągłości
numerów jest spełniany przez materiał uszkodzony równie łatwo, jak przez poprawny.

Pozostałe grupy otwarte zmierzone tą samą drogą (próbki po 600): sprawdzian kolejności
0,2 %, jednostka dłuższa niż próg 0,7 %, gęsta od cyfr 1,2 %, pokrycie 1,5 %. Nigdzie
nie ma po co wracać.

**Warunek, przy którym warto wrócić:** sprawdzian treści, który odróżnia jednostkę
czytaną w poprzek łamów od poprawnej — nie sprawdzian numeracji. Dopóki go nie ma,
rozplot dokłada tyle samo szkody, co pożytku.

## Grupa „luka w numeracji" rozłożona na kształty

Bieg `ksztalt-luki-numeracji-2026-09-16`
(`baza/segmentacja/ksztalt_luki_numeracji.py`) opisał **51 415** otwartych pozycji.
Zapis addytywny w `szczegoly`: `ksztalt_luki`, `numery_paragrafow`, `numer_nieobecny`.

| kształt | pozycji | z tego numeru nie ma w korpusie |
|---|---:|---:|
| `jedno-cofniecie` | 15 074 | 317 |
| `start-nie-od-1` | 7 794 | 64 |
| `wiele-cofniec` | 7 857 | 168 |
| `jeden-brakujacy` | 11 129 | 5 049 |
| `wiele-dziur` | 4 392 | 113 |
| `brakujacy-zakres` | 3 871 | 649 |
| `ciag-pelny` | 3 072 | — |
| `brak-znacznikow` | 226 | — |

Co z tego wynika dla następnego biegu:

1. **Cofnięcia i start nie od jedynki (30 725 pozycji, 60 %) to kolejność czytania**,
   nie brak numeru — w 97 % brakujący numer STOI w korpusie. To materiał dwułamowy
   albo strona dziennika niosąca sąsiednie pozycje. Rozplot łamów tego nie domyka
   (wyżej), więc grupa czeka na sprawdzian treści.
2. **`jeden-brakujacy` z `numer_nieobecny` = prawda (5 049) to jedyna grupa, w której
   luka może być zgodna z prawem** — akt uchylający albo numerujący z przeskokiem.
   Tu bramka `WZ_ZNACZNIK_ZOSTAL` odrzuca materiał prawdopodobnie poprawny i to ona
   jest następnym miejscem do zmierzenia, nie kolejność czytania.
3. `ciag-pelny` (3 072) w ogóle nie ma luki — znacznik odrzucono z innego powodu
   i powód w kolejce jest dla nich po prostu nieprawdziwy.

## Przeskok w numeracji źródła — zmierzone i wdrożone

Ustalone 2026-09-16. Piąty dziś przypadek bramki odrzucającej poprawny materiał
i jedyny, w którym poprawka nie wymaga zgadywania: rozstrzyga sama treść aktu.

### Co się okazało

Grupa `jeden-brakujacy` z `numer_nieobecny` = prawda (5 049 pozycji) **nie jest grupą
aktów uchylających**. Brakującego numeru nie ma w pliku w żadnej postaci — ani przy
znaku `§`, ani w klauzuli uchylającej — więc sprawdzian „czy brakujący numer zgadza się
z numerem uchylanym" jest dla tej grupy z definicji pusty: gdyby numer stał w klauzuli,
`numer_nieobecny` byłoby fałszem i pozycji by tu nie było.

Prawdziwa przyczyna: **numeracja źródła jest dziurawa**. Uchwała przechodzi z § 3 na § 5,
bo redakcja pomyliła się przy składzie. Sprawdzone na surowym tekście: między § 6 a § 8
w akcie 692616, między § 16 a § 18 w 960193, między § 1 a § 3 w 578908 i 1112034 stoi
wyłącznie treść paragrafu poprzedniego — żadnego osieroconego nagłówka. Nic nie przepadło,
luka jest w numerach, nie w treści.

### Reguła

`_wolno_przeskoczyc` w `lokalne_jednostki.py`: wolno przyjąć numer paragrafu wyższy niż
następny w ciągu, **gdy żadnego z pominiętych numerów nie ma w korpusie jako znacznika**
i gdy przeskok nie przekracza `MAKS_PRZESKOK_NUMERU` (2). Gdy pominięty numer w korpusie
JEST, przeskok jest zabroniony — to wada kolejności czytania, a tego zgadywać nie wolno.

Do tego druga bramka, dołożona po pomiarze: **`pominięty numer stoi w korpusie jako wiersz
treści — paragraf bez znaku §`**. Wiersz `30. Dla terenów oznaczonych…` to paragraf,
któremu skład zjadł `§`; przeskok wchłonąłby go w treść paragrafu poprzedniego i cicho
zgubił przepis. Wiersz jest w porządku tylko wtedy, gdy rozbiór wziął go za jednostkę
o **tym numerze** — sam zbieżny początek treści nie wystarcza, bo w planie zagospodarowania
kilkanaście paragrafów zaczyna się tym samym zdaniem (akt 791996 przeszedł przez pierwszą,
luźniejszą wersję tej bramki właśnie na zbieżności pierwszych czterdziestu znaków).

### Pomiar

Próbka losowa 800 pozycji z grupy, precyzja liczona **na materiale, który zmiana dokłada**:

| wersja | przyjętych | podejrzenie połkniętego paragrafu | precyzja |
|---|---:|---:|---:|
| sama reguła przeskoku | 793 (99,1 %) | 20 | **0,975** |
| + bramka „paragraf bez znaku §" (po prefiksie treści) | 740 (92,5 %) | 2 | 0,997 |
| + bramka po numerze jednostki — **wdrożone** | **748 (93,5 %)** | **0** | **1,000** |

Wpływ na całość bazy, próbka losowa 1 500 aktów, porównanie wprost ze stanem sprzed zmiany:
**0 aktów zabranych, 0 jednostek zmienionych, 12 dołożonych (0,8 %)**. Zmiana jest
wyłącznie addytywna.

### Bieg

`przeskok-numeracji-2026-09-16` (+ `-b`): **4 881 + 368 aktów pociętych, 205 041 jednostek**.
Cofnięcie: `DELETE FROM prawo_miejscowe_budowa.jednostka_redakcyjna WHERE bieg LIKE
'przeskok-numeracji-2026-09-16%'`.

## Sprostowanie powodu: grupa `ciag-pelny`

3 072 pozycje miały numerację 1..k bez dziur i powód „luka w numeracji". **Powód był
nieprawdziwy.** `baza/segmentacja/powod_ciag_pelny.py`, bieg
`sprostowanie-ciag-pelny-2026-09-16`, nadał im powód zgodny z treścią:

| nowy powód | pozycji |
|---|---:|
| znacznik cudzej numeracji w akcie zmieniającym — numeracja własna pełna | 2 324 |
| znacznik paragrafu w treści przy pełnym ciągu numeracji — powód nieustalony | 559 |
| ponowiony po poprawce przeskoku numeracji (akt przeszedł) | 136 |
| inny powód odrzucenia, ustalony rozbiorem | 53 |

Akt zmieniający przytacza numerację aktu zmienianego; `WZ_JEDNOSTKA_ZMIENIAJACA` wyłącza
ją tylko wtedy, gdy zwrot zmieniający stoi w TEJ SAMEJ jednostce, co przytoczony znacznik.
Gdy stoi w jednostce wcześniejszej, znacznik przecieka. To następny cel, ale wymaga
własnego pomiaru — rozszerzenie zwrotu na cały akt grozi dokładnie tym połykaniem
paragrafów, które bramka „paragraf bez znaku §" właśnie zamyka.

## Czego ten dzień uczy o zarzutach zastanych

Dwa zarzuty zamykały dziś drogi, które zamknięte nie były:

1. **„Źródłowych PDF-ów nie ma"** — prawda, ale za szeroka. Pas spacji między łamami
   stoi w tekście, który jest w bazie, więc rozplot łamów dało się zbudować i zmierzyć
   bez jednego pobrania. (Zmierzony i odrzucony z innego powodu — wyżej.)
2. **„Luka w numeracji to wada"** — nieprawda dla 5 tysięcy aktów, w których numeracja
   źródła po prostu przeskakuje.

Wniosek ten sam, co w `SEGMENTACJA-AKTOW-CENTRALNYCH.md`: warunek zastany trzeba
zmierzyć, zanim się go zdejmie i zanim się go obroni.


## Przycięcie stron dziennika wojewódzkiego — wykonane 17.09.2026

Bieg `przyciecie-stron-prawa-miejscowego-2026-09-17`
(`baza/naprawy/33_przyciecie_stron_prawa_miejscowego.py`) wziął kolejkę „plik niesie całą
stronę dziennika z kilkoma pozycjami" (7 383 akty) narzędziem zbudowanym na gałęzi
centralnej (`ROZCIECIE-STRON-DZIENNIKA.md`). **Przycięto 618 aktów**, mediana tekstu po
przycięciu 0,64 objętości.

**Wada ma tu inny kształt niż w Dz.U. i M.P.** Pliki sąsiednich pozycji **nie są** bajtowo
identyczne — każdy niesie własne wydobycie, przelewające się na strony sąsiadów. Nie ma
więc jednej strony do podziału między pozycje; jest plik, z którego trzeba **odciąć całe
strony, których pagina nie wymienia własnej pozycji**.

**Cięcie idzie wyłącznie po granicy strony, więc nie dotyka układu dwułamowego.** Rozplatanie
łamów zostało zmierzone i odrzucone (precyzja 0,6, rozdział wyżej) i ten bieg go nie wskrzesza:
78 % plików kolejki jest dwułamowych, ale granica strony leży poza łamami.

**Pagina wojewódzka wymaga kotwicy nazwą publikatora.** Sam warunek kształtu wiersza
z gałęzi centralnej tutaj nie wystarcza: w treści aktu prawa miejscowego roi się od powołań
`poz. 1504`, a wiersz z nimi bywa krótki i bez nawiasu. Kotwicą jest `województwa`
dopasowane przybliżenie (bitap, do 3 błędów), co znosi paginę pozbawioną liter przez OCR —
`Wo ewódz wa Do noś ąsk ego`. Kotwicy szukamy w wierszu paginy i w poprzednim, bo pagina
bywa dwuwierszowa. Znaleziono ją w 97 % plików kolejki.

**Bramka własnego przedmiotu rozstrzygnęła o wejściu biegu.** Bez niej przycięcie ma
precyzję **0,8715** wobec przedmiotu z metryki i **0,8159** wobec daty podjęcia — w 93
przypadkach na 724 przedmiot aktu stał **wyłącznie w odciętej części**, czyli reguła
usuwała własny początek aktu. Z bramką („przedmiot z metryki zostaje w tekście zachowanym
i nie ma go w usuniętym", liczoną na każdym akcie) precyzja mierzona **datą podjęcia**,
której bramka nie używa, wynosi **0,9966** (294 z 295).

Sprawdziany po biegu, na całości 618 aktów: zero plików zmienionych poza biegiem, zero
rozjazdów skład–baza, zero stron bez własnej pozycji w paginie, zero aktów, w których
przedmiot nie ocalał.

**Powód w kolejce zostaje** — akt wciąż dzieli stronę brzegową z sąsiednią pozycją, a tego
bez rozplatania łamów odciąć się nie da. Bieg dopisuje drugi wpis z powodem zawężonym:
„strony obce odcięte; zostaje strona brzegowa dzielona z sąsiednią pozycją". Cofnięcie:
przywrócić pliki z `naprawy.sklad_pm_strony_przed_20260917`, przepisać z nich
`prawo_miejscowe_budowa.tekst_aktu`, skasować wpisy kolejki po biegu.

Co zostaje z 7 383: plik niesie już tylko własne strony 5 394 · strony pozycji nie stoją
ciągiem 660 · przedmiot nie zostaje po przycięciu 213 · brak paginy wojewódzkiej 197 ·
brak przedmiotu w metryce 177 · strona bez paginy 72 · przedmiot także w usuniętym 34 ·
żadna strona nie nazywa tej pozycji 18.


## Ponowne pobranie PDF-ów dla kolejki rozcięcia stron — zmierzone i odrzucone

Zatwierdzone 17.09.2026 dla jednej grupy: 7 383 akty kolejki „plik niesie całą stronę
dziennika z kilkoma pozycjami". Pobrano dwie próbki (287 losowa, 363 dobrana **po metryce**
— akty mające w metryce i przedmiot, i datę; rozkład wojewódzki jak w kolejce). Wynik
negatywny. **Ósme sprawdzone źródło granicy pozycji. Nie pobierać reszty.**

### Trzy ustalenia, które zostają niezależnie od wyniku

1. **Wydawca serwuje pozycję jako całe strony z sąsiadem.** PDF pojedynczej pozycji
   (`api/eli/acts/{kod}/{rok}/{poz}/text.pdf`) daje po `pdftotext -layout` tekst **co do
   bajtu równy temu, który mamy w składzie** (sprawdzone na śląskie-2005-2963: 11 433 znaki
   po obu stronach). Samo ponowne pobranie nie daje nic — wartość jest wyłącznie we
   **współrzędnych słów**. To zamyka pytanie „a może pobrać jeszcze raz".
2. **Granicę łamów mierzy się pokryciem x, nie pasem spacji.** Kubełkujemy zajętość osi x
   z prostokątów słów i szukamy najszerszego pasma w środku strony o zajętości poniżej progu
   (2 % słów — próg, nie zero, bo pas przecinają wiersze pełnej szerokości). Przerwę się
   mierzy, a nie zgaduje; to jest różnica wobec rozplatania z płaskiego tekstu, które padło
   na 0,6.
3. **Wiersz biegnący przez granicę bez przerwy zamyka blok dwułamowy** — tytuł,
   „Uzasadnienie", podpis. Wiersz z przerwą przy granicy rozpada się na łam lewy i prawy;
   wiersz bez przerwy domyka blok (najpierw łam lewy, potem prawy, potem ten wiersz).
   Prosta reguła, a rozstrzyga kształt strony.

Wydobycie po współrzędnych **działa**: tekst, który w składzie brzmiał „W dniu 7 czerwca
2005 r. na wniosek Koksow- U. z 2003 r. Nr 153, poz. 1504", czyta się po nim poprawnie
kolumnami, a żywa pagina i stopka nie wchodzą do korpusu (obcięcie marginesu 8,5 % góra,
5 % dół, pagina wychwytywana osobno).

### Dlaczego mimo to odrzucone

Próbka dobrana po metryce, 363 akty:

| | aktów |
|---|---:|
| brak własnego nagłówka pozycji w korpusie | 115 |
| brama: przedmiot aktu nie został w części | 130 |
| brama: przedmiot aktu także poza częścią | 15 |
| błąd wydobycia albo pusty korpus | 13 |
| nagłówek wielokrotny | 2 |
| **przez bramę własnego przedmiotu** | **87 (24,0 %)** |

Zysk jest wyraźny, ale **części nie są czyste**. Miara niezależna od bramy — **przedmiot
sąsiedniej pozycji** z metryki:

| | przypadków |
|---|---:|
| sąsiad rozstrzygalny (ma własny, inny przedmiot) | 110 |
| sąsiada nie było w składzie i nie ma w części | 89 |
| **sąsiad był w składzie i został usunięty — zysk** | **12** |
| **sąsiad był i został w części — błąd** | **9** |
| **czystość części** | **0,9182** |

Na 21 aktów, o których z metryki wiadomo, że plik składu niósł treść sąsiada, nowe cięcie
usuwa ją w 12. Co dziewiąta część nadal niesie cudzą pozycję. Próg 0,98 nie jest osiągnięty.

**I tu kończą się miary.** Datę podjęcia wyczerpano (0,9259 na 27 rozstrzygalnych — sąsiednia
strona niesie daty tak samo jak własna). Przedmiot własny zużywa brama. Przedmiot sąsiada
można by dołożyć jako drugą bramę — i wtedy czystość wyniesie 1,0 z konstrukcji, ale będzie
to pomiar własnej bramy, nie reguły. **Nie ma już czym mierzyć**, więc reguła nie wchodzi.
To ten sam wniosek, co przy cięciu tytułem z metryki w gałęzi centralnej.

### Cienka metryka prawa miejscowego — do osobnego zgłoszenia

Policzone na całej kolejce: **przedmiot ma 77,5 %, datę podjęcia 83,2 %, oba 75,5 %**.
Co czwartemu aktowi tej kolejki bramy własnego przedmiotu nie da się postawić **z zasady**,
niezależnie od jakości wydobycia. Dla porównania cała baza prawa miejscowego (1 647 246
aktów) ma braki znacznie mniejsze: bez przedmiotu 3,1 %, bez daty podjęcia 1,1 % — cienka
metryka jest właściwością tej grupy, nie zasobu.

## Tabela bez nagłówka wsunięta pod paragraf — zmierzone i wdrożone 16.09.2026

Bieg `tabela-bez-naglowka-2026-09-16`
(`baza/naprawy/41_tabela_bez_naglowka_prawo_miejscowe.py`) wziął dwie grupy kolejki
tekstowej prawa miejscowego: „jednostka dłuższa niż próg" (20 818) i „jednostka gęsta
od cyfr" (13 725), razem **34 543** pozycje.

### Granica załącznika w metryce wydawcy — droga zamknięta

Metryka wymienia załączniki w **90 z 34 543** aktów (**0,26 %**). Wykaz z platformy
Legislator (`api/eli/acts/{KOD}/{rok}`) nie ma w ogóle pola o załącznikach: niesie
`title`, `type`, `pos`, `announcementDate`, `status`, `eli` — nic więcej. Przedmiot
z metryki (`akt_miejscowy.przedmiot`) jest jedynym zapisem treściowym i granicy
materiału dołączonego nie wskazuje. **Wydawca tej granicy nie podaje.**

### Nagłówka załącznika nie ma w korpusie także w postaci nadgryzionej

Próbka losowa 1 200 aktów z całości obu grup, dopasowanie przybliżone (bitap, do
3 błędów, `baza/naprawy/dopasowanie_przyblizone.py`) wyrazu `załącznik` w wierszach
korpusu: **ani jednego nagłówka, którego dzisiejsze reguły by nie wzięły**. Wszystkie
581 trafień przybliżonych to powołania w zdaniu przepisu („zgodnie z załącznikiem
nr 1 do niniejszej uchwały"), nie nagłówki. Rozpoznawanie nagłówka nie ma tu czego
poprawiać — **nagłówka po prostu nie ma**, tekst przechodzi wprost w tabelę.

### Nazwa powodu w tej grupie jest prawdziwa

W **820 z 1 190** aktów próbki (68,9 %) jednostka przerośnięta **nie jest ostatnia**
w akcie — za nią stoją kolejne paragrafy. To nie jest przepis końcowy, który wchłonął
załącznik; to tabela wsunięta w środek aktu. Wniosek z rozdziału o żywej paginie
(„przyczyną nie jest tabela") **dla tych dwóch grup nie obowiązuje**.

### Trzy cechy kształtu, zmierzone osobno

Materiał: 1 187 aktów próbki, które rozbiór odrzuca. Blok wycinany jest z korpusu
i odkładany jako jednostka `zalacznik`, więc nic z tekstu nie ginie.

| cecha rozpoznająca wiersz tabeli | aktów przechodzi | zysk |
|---|---:|---:|
| gęstość cyfr powyżej 30 % | 99 | 8,3 % |
| co najmniej dwa odstępy kolumnowe (3 spacje) | 133 | 11,2 % |
| brak osobowej formy czasownika | 272 | 22,9 % |
| brak czasownika **i** (cyfry albo kolumny) | 181 | 15,2 % |

Sam brak czasownika daje najwięcej, ale przegląd ręczny 25 aktów dołożonych tą regułą
wykazał **3 wycięcia w środku zdania**: ciąg powołań („zmienioną zarządzeniami Nr
3014/3/10 z dnia 26 lutego 2010 r., …") i historię publikacyjną z podstawy prawnej
(„Nr 17, poz. 141, Nr 94, poz. 788…") są gęste od cyfr i bezczasownikowe, a przepisem
być nie przestają. Precyzja około **0,86**, poniżej progu.

**Wdrożono regułę węższą: brak czasownika ORAZ co najmniej dwa odstępy kolumnowe.**
Powołanie w zdaniu odstępów kolumnowych nie ma — składa się ciągiem. Przegląd ręczny
25 aktów dołożonych tą regułą: **25 tabel, zero wycięć w zdaniu**.

### Cztery warunki twarde, liczone na każdym akcie

1. **Blok nie niesie znacznika paragrafu** — ani na początku wiersza, ani w środku.
   Złapał 3 akty próbki, w tym takie, z których wycięcie zabrałoby §§ 8, 9 i 10.
2. **Suma długości części równa się długości korpusu** — nic nie ginie po drodze.
3. **Przedmiot aktu z metryki zostaje w części zachowanej** (dopasowanie przybliżone).
   Złapał 2 akty próbki, w których blok „tabelaryczny" był początkiem aktu.
4. **Rozbiór idzie drugi raz wyłącznie po odrzuceniu bramką tabelaryczną.** Akt, który
   przechodzi za pierwszym razem, drugiego przebiegu nie widzi.

Warunek 1 zadziałał tam, gdzie ocena precyzji by nie zdążyła: numery paragrafów po
wycięciu muszą być tym samym zbiorem, co znaczniki `§` w korpusie przed wycięciem.

### Addytywność zmierzona wprost

Próbka losowa 1 500 aktów z całego prawa miejscowego, rozbiór przed zmianą i po niej:
**0 aktów zabranych, 0 jednostek zmienionych, 2 akty dołożone (0,13 %)**.

### Bieg

`tabela-bez-naglowka-2026-09-16`: wejście **34 382** akty (bez 161 aktów ponad 40 MB
tekstu, które idą osobnym biegiem o małej równoległości), **3 989 aktów pociętych
(11,6 %)**, **236 787 jednostek**, z tego **49 149 jednostek `zalacznik`**;
41 129 bloków tabelarycznych, 18,1 mln znaków wyjętych z korpusu do załączników.
Cztery procesy, 9 minut.

Sprawdziany po biegu: żaden akt biegu nie ma jednostek z innego biegu (0), każdy akt
biegu ma co najmniej jeden paragraf (0 bez), wpisy kolejki tylko własne (3 989),
ślady poprzednich biegów nietknięte — 34 543 pozycje obu grup nadal otwarte.

Cofnięcie:

    DELETE FROM prawo_miejscowe_budowa.jednostka_redakcyjna WHERE bieg LIKE 'tabela-bez-naglowka-2026-09-16%';
    DELETE FROM prawo_miejscowe_budowa.kolejka_reczna       WHERE bieg LIKE 'tabela-bez-naglowka-2026-09-16%';

### Co zostaje w kolejce

Z 34 382 aktów wejścia dalej odrzuconych **30 444**: jednostka dłuższa niż próg 18 872,
gęsta od cyfr 10 975, pominięty numer bez znaku § 479, luka w numeracji 110, reszta 8.
Powód dla tych 29 847 zawęża się do: **tabela bez nagłówka, której wierszy nie
rozstawiono kolumnowo** — skład ciasny albo jednokolumnowy. Odstępu kolumnowego tam
nie ma, więc rozpoznanie wymaga innej cechy niż kształt wiersza i jest osobną robotą.
