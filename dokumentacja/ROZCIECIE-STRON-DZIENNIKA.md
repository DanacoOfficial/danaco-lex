---
name: ROZCIECIE-STRON-DZIENNIKA
description: Rozbiór stron Dziennika Ustaw i Monitora Polskiego na pozycje — znacznik wydawcy jako jedyne źródło granicy, zmierzony zasięg i co zostaje
product: Danaco LEX
version: 3.0.0
date: 17.09.2026
mark: opracowanie wykonawcze
---

# Rozcięcie stron dziennika na pozycje

Pod 25 885 aktami centralnymi leżał tekst całej strony dziennika, a nie treść
pozycji — wada `tekst-strony-dziennika-nie-aktu` nazwana biegiem
`zrodlo-plik-i-wady-skladu-2026-09-16` i opisana w
biegu `sklad-zrodlem-prawdy-2026-09-16` (opisy obu biegów skasowano 18.09 jako
tematy zamknięte). Ten dokument opisuje bieg
`rozciecie-stron-dziennika-2026-09-17`, który rozciął z nich **5 780 aktów**
w **3 181 grupach** — trzema przejściami.

**Zasada, którą ten bieg potwierdził trzy razy i która dotyczy wszystkich biegów:
sprawdzian, który da się policzyć na każdym akcie, bije próbkę z prawdą.** Bramka
własnego znacznika wychwyciła wadliwą warstwę szybciej niż pomiar precyzji, bo
działa na całości, nie na kilkudziesięciu aktach z prawdą. A regułę, której
własnej miary brakuje, najlepiej mierzyć **regułą już dowiedzioną** — tak odpadło
szóste źródło granicy.

Pięć wcześniej sprawdzonych dróg odczytania granicy pozycji opisuje
`SEGMENTACJA-AKTOW-CENTRALNYCH.md`. Wszystkie odczytywały granicę z tego samego
zanieczyszczonego skanu i wszystkie odpadły pomiarem: numeracja jednostek
(0,42–0,75), tekst pozycji sąsiedniej (0,54), własny tytuł aktu (0,36), ponowny
OCR z cięciem łamów (1 akt na 24), kształt znacznika (264 akty).

## Reguła: dwa elementy składu wydawcy muszą powiedzieć to samo

Granicę bierzemy wyłącznie z tego, co wydawca **wydrukował**:

| Element | Co mówi |
|---|---|
| pagina strony — `Monitor Polski Nr 64 — 2606 — Poz. 558, 559 i 560` | które pozycje stoją na tej stronie i w jakiej kolejności |
| samodzielny numer pozycji w osobnym wierszu — `228` przed `OBWIESZCZENIE MINISTRA GOSPODARKI` | w którym miejscu strony pozycja się zaczyna |

Żaden z nich sam nie wystarcza: pagina nie mówi, gdzie na stronie przebiega
granica, a goły numer w wierszu wygląda tak samo jak pozycja wyliczenia w treści.
Cięcie wchodzi **tylko wtedy, gdy oba mówią to samo** — kolejność nagłówków
znalezionych na stronie zgadza się co do joty z wykazem z paginy, z pozycją
przeniesioną z poprzedniej strony na pierwszym miejscu.

Podział pokrywa cały plik bez reszty: suma długości części równa się długości
strony. To nie jest próbka, tylko sprawdzian na każdym rozciętym pliku.

### Czego nie wolno zapisać

Pozycja **przeniesiona** z poprzedniej strony (brak własnego nagłówka w pliku)
i pozycja **ostatnia** w pliku (biegnie dalej na stronę, której plik nie
obejmuje) są urwane — ich części nie zapisujemy. Warunek zdejmuje między innymi
te przypadki, w których część otwierająca plik niesie spis treści numeru albo
ogon pozycji poprzedniej.

### Warstwa dokładana: pagina wymienia pozycję, której nagłówek zżarł OCR

Gdy nagłówki są **podciągiem** wykazu z paginy, pozycja bez nagłówka zostaje
zlana z poprzedniczką. Zapisujemy wtedy wyłącznie te pozycje, których początek
i koniec są dowiedzione nagłówkiem własnym i nagłówkiem następniczki z paginy —
reszta byłaby zanieczyszczona tekstem pozycji, której nagłówka nie widać.

## Zmierzony kształt znacznika

Losowa próbka 400 grup z całości wykazu (ziarno `20260916`, nie początek
porządku identyfikatorów):

| Znaczniki `Poz.` w pliku | Grup |
|---|---:|
| dla wszystkich członków grupy | 224 |
| dla części członków | 49 |
| są, ale żaden nie dotyczy członka grupy | 14 |
| brak znacznika `Poz.` w ogóle | 113 |

Warianty zapisu w kolejności częstości: `Poz. N.`, `Poz. N, N`, `Poz. N`,
`Poz. N i N`, `Poz. N, N, N`. Poza tym warianty przekręcone przez OCR — `Poi.`,
`PO,z.`, `Póz.`, `poz.` w paginie bocznej — oraz zapis zakresem
`Nr A-93/poz. 1169 - 1174`. Wysuw strony (`\f`) stoi w 276 z 400 plików
i daje granicę strony wprost; w pozostałych granicą jest sam wiersz paginy.

## Zysk każdej warstwy — mierzony osobno

| Warstwa | Aktów | Przyrost | Precyzja ostrożna |
|---|---:|---:|---:|
| pagina i nagłówek zgodne | 2 979 | — | 0,9954 |
| pagina wymienia pozycję bez nagłówka | +1 408 | +47,3 % | 0,9950 |
| krawędź pliku — brak nagłówka tylko na początku | +766 | +17,4 % | 1,0000 |
| pagina sąsiedniej strony (dwa kształty) | +381 | +7,4 % | 0,9841 |
| pagina złożona małymi literami (`poz. 1498`, `p0z. 517`) | +246 | +4,4 % | 1,0000 |
| warianty OCR znacznika `Poz.` (`Poi.`, `PO,z.`, `Póz.`) | +18 | **+0,41 %** | — |
| pagina sąsiedniej strony na krawędzi pliku | +22 | +0,4 % | **cofnięta** |

**Warstwa wariantów OCR nie weszła.** Przyrost 0,41 % przy rozszerzeniu
wyrażenia o kształty, które łapią też słowa z treści, jest złą wymianą.

**Warstwa „pagina sąsiedniej strony na krawędzi pliku" weszła i została
cofnięta.** Dwa rozluźnienia naraz — pagina brana z sąsiedniej strony i początek
pozycji brany z początku pliku — dały 22 akty, z czego **5 nie zaczynało się od
własnego znacznika**: część otwierająca niosła winietę gazety. Cofnięte w całości
wraz z jednym aktem warstwy krawędziowej, który wpadł w tę samą pułapkę
(23 akty, wpis w `wspolne.dziennik_biegow`).

## Niezgodność nagłówków z paginą — drugie przejście

Największą grupą odrzutu po pierwszym przejściu było 6 983 akty, w których oba
elementy druku są obecne, tylko się nie zgadzają. Rozkład niezgodności na
3 114 grupach:

| Kształt niezgodności | Grup | Aktów |
|---|---:|---:|
| brakuje wielu nagłówków | 1 003 | 2 457 |
| brakuje dwóch nagłówków | 566 | 1 370 |
| brakuje jednego nagłówka | 453 | 936 |
| inna kolejność niż w paginie | 319 | 776 |
| brak nagłówka + nagłówek spoza paginy | 549 | 1 319 |
| pozostałe kształty (pomieszane) | 224 | 1 025 |

**Przyjęty został jeden kształt: brak nagłówka wyłącznie na początku wykazu.**
Pagina jest wtedy stroną rozstrzygającą — początek pierwszej pozycji jest
początkiem pliku, koniec ostatniej końcem pliku, więc **liczba części zgadza się
z liczbą pozycji wymienionych w paginie** i podział pokrywa plik bez reszty.
To czwarty sprawdzian, wprost w regule, a nie po fakcie.

Brak nagłówka w środku wykazu **zlałby dwie pozycje w jedną** — odrzucony
(4 300 aktów). Inna kolejność niż w paginie oznacza, że OCR pomieszał kolejność
czytania, więc przesunięcia nagłówków nie są wiarygodne — odrzucona (1 051).

### Strona bez paginy — pagina sąsiadki

Wydawca drukuje paginę naprzemiennie, a OCR gubi ją na pojedynczej stronie.
Strona bez paginy zostaje dołączona do sąsiadki, która ją ma (pierwsza — do
następczyni). Warstwa dokłada **381 aktów** przy precyzji ostrożnej 0,9841
(ścisłej 1,0000). Po niej `strona-bez-paginy` spada z 1 811 na 1 123 akty.

## Tytuł aktu jako trzecie źródło granicy — zmierzone i odrzucone

Grupa `brak-znacznika-poz` nie ma ani paginy, ani samodzielnego numeru. Zostaje
trzeci element od wydawcy, niezależny od naszego skanu: **tytuł z metryki
rejestru** (`akty.akt.tytul`). Granicą pozycji jest wtedy początek tytułu
następnej pozycji tej samej strony.

Regułę zbudowano: normalizacja bez znaków nieliterowych, dopasowanie
przybliżone (bitap Wu–Manbera, do 12 % błędów, żeby znieść przekręcenia OCR
i przenoszenie wiersza), warunek jednokrotności tytułu w pliku, warunek
kolejności zgodnej z numeracją pozycji, warunek początku wiersza (bez niego
dopasowanie brało powołanie tytułu w treści sąsiada za nagłówek — zmierzone na
MP/1962/293), krótka głowa przed pierwszym tytułem oraz **bramka własnego
tytułu** zamiast bramki własnego znacznika.

Zasięg: **1 125 aktów w 517 grupach** z 8 782 — 12,8 %. Miara po dacie aktu
(`data_aktu` wypisana słownie) daje precyzję ścisłą 0,9947. **I ta miara jest
zwodnicza**: data nie rozróżnia pozycji z jednej strony, bo akty cytują swoje
daty nawzajem, a OCR psuje ją równie chętnie co tytuł.

**Rozstrzygnął sprawdzian regułą już dowiedzioną.** Na 225 stronach, które
rozcięła reguła znacznikowa (precyzja 0,995+), puszczono regułę tytułową
i porównano granice:

| | grup |
|---|---:|
| granice zgodne (odchylenie do 80 znaków — o wiersz nagłówka numeru) | 183 |
| odchylenie 80–200 znaków | 5 |
| **odchylenie ponad 200 znaków — inny podział** | **37** |
| **zgodność z regułą dowiedzioną** | **0,8133** |

Jedna grupa na pięć dostaje inny podział niż ten, o którym wiadomo, że jest
dobry. To o dwa rzędy za daleko od progu 0,98. **Reguła nie weszła.**

Wniosek metodyczny wart więcej niż sama reguła: **regułę, dla której nie ma
dobrej miary własnej, mierzy się regułą już dowiedzioną na materiale, gdzie obie
działają.** Miara po dacie pokazywała 0,9947 i przepuściłaby zmianę, która myli
co piąty podział.

Sześć źródeł granicy pozycji jest tym samym sprawdzonych: numeracja jednostek
(0,42–0,75), tekst sąsiada (0,54), własny tytuł jako kotwica (0,36), ponowny OCR
(1 akt na 24), kształt znacznika (264 akty) i tytuł z metryki jako granica
(0,81). **Obszar zamknięty.**

## Precyzja — na materiale, który zmiana rusza

Miarą niezależną od cięcia jest `akty.akt.tytul` — tytuł od wydawcy, nie z naszego
skanu. Akt jest policzony jako poprawny, gdy jego własny tytuł stoi w jego części
i nie stoi w żadnej innej. Pary aktów o tym samym brzmieniu tytułu
(`Postanowienie … w sprawie odwołania Ambasadora`) są z pomiaru wyłączone, bo
klucz ich nie rozróżnia.

| | Aktów |
|---|---:|
| poprawne | 2 111 |
| tytuł własny stoi też u sąsiada (cytat albo spis treści) | 10 |
| **precyzja ostrożna** | **0,9953** |
| przypadków, w których tytuł stoi **wyłącznie** u sąsiada | **0** |

Rozbicie na warstwy: warstwa podstawowa 1 516 poprawnych i 7 współwystąpień
(0,9954), warstwa dokładana 595 poprawnych i 3 współwystąpienia (0,9950).

Miara ostrożna liczy każde współwystąpienie tytułu jako błąd. Ani jeden akt nie
dostał cudzej treści zamiast własnej: wszystkie dziesięć przypadków ma własny
tytuł we własnej części.

**Międzywojenny Monitor Polski został wyłączony pomiarem.** Precyzja na nim
wynosi **0,9196** wobec 0,9954 na reszcie — pierwsza strona numeru niesie
winietę gazety i spis treści całego numeru, które wpadają do pozycji
otwierającej plik. Próg 1946 jest granicą zmierzoną, nie przyjętą z góry.

## Sprawdziany po biegu

Trzy, każdy na całości rozciętego materiału, nie na próbce:

| Sprawdzian | Wynik |
|---|---|
| suma długości części równa długości strony | 5 780 z 5 780 |
| liczba części równa liczbie pozycji z paginy | warunek reguły, nie pomiar po fakcie |
| część zaczyna się od znacznika własnej pozycji | 5 780 z 5 780, zero bez znacznika |
| akt rozcięty przestaje być bajtowo identyczny z sąsiadem z grupy | 5 780 z 5 780, zero pozostałych |
| tekst w `akty.akt_tekst` zgodny bajtowo z plikiem składu | 5 766 z 5 780 |

Czternaście rozjazdów skład–baza **nie pochodzi z tego biegu**: pliki składu
nadpisał po nim równoległy bieg naprawy rozjazdu skład–baza (md5 pliku nie
zgadza się z `md5_po` w rejestrze cofnięcia). Wykaz przez porównanie
`naprawy.sklad_strony_przed_20260917.md5_po` z plikiem.

Sprawdzian „część zaczyna się od własnego znacznika" jest od drugiego przejścia
**bramką w skrypcie** (`niesie_wlasny_znacznik`), a nie pomiarem po fakcie:
część bez własnego znacznika nie zostaje zapisana, niezależnie od tego, która
warstwa ją wyliczyła.

## Co zostaje i dlaczego

**20 105 aktów** zachowuje znacznik `tekst-strony-dziennika-nie-aktu`. Powód
zawężony, wykaz w `kontrola/sklad-strony-dziennika-pozostaje-20260917.tsv`:

| Powód | Aktów |
|---|---:|
| brak znacznika `Poz.` w tekście — granicy nie podaje wydawca | 8 546 |
| nagłówki numerów nie zgadzają się z wykazem z paginy | 6 518 |
| międzywojenny Monitor Polski — precyzja 0,9196 | 2 361 |
| pozycja urwana na krawędzi pliku (przeniesiona albo ostatnia) | 1 398 |
| strona bez paginy, także po scaleniu z sąsiadką i przy zapisie małymi literami | 1 123 |
| żadna pozycja pliku nie ma dowiedzionego początku i końca | 159 |
| ten sam numer stoi w pliku dwa razy jako nagłówek | 11 |

Dwie pierwsze pozycje to trzy czwarte reszty i obie mówią to samo: **na tym
skanie granicy pozycji nie widać**. Nie ma jej po czym odczytać ani u wydawcy
(rejestr ELI nie ma dla tych aktów innej postaci — pomiar w
`SEGMENTACJA-AKTOW-CENTRALNYCH.md`), ani w samym tekście.

## Co zapisano, jak cofnąć

Bieg `rozciecie-stron-dziennika-2026-09-17`, skrypt
`baza/naprawy/32_rozciecie_stron_dziennika.py`, reguła cięcia w module
`baza/naprawy/rozbior_stron_dziennika.py`. Zapisy addytywne, partie po 250
w osobnych transakcjach, bieg wznawialny po rejestrze. Plik składu przepisywany
dopiero po domknięciu transakcji — przy wycofaniu partii skład zostaje nietknięty,
a nie wyprzedza bazy.

| Co | Ile |
|---|---:|
| plików składu przepisanych | 5 780 |
| wierszy `akty.akt_tekst` przepisanych z pliku | 5 780 |
| znaczników `tekst-strony-dziennika-nie-aktu` zdjętych | 5 780 |
| kopii poprzedniego brzmienia w `baza/robocze/rozciecie-stron-dziennika-2026-09-17` | 5 803 |
| aktów cofniętych po bramce własnego znacznika | 23 |

Rejestr cofnięcia: `naprawy.sklad_strony_przed_20260917` — dla każdego aktu
ścieżka pliku, ścieżka kopii, md5 i długość przed i po, warstwa.

Cofnięcie: przywrócić pliki z `kopia` na `plik` wedle rejestru, przepisać z nich
`akty.akt_tekst`, a znacznik wady dopisać z powrotem:

```sql
UPDATE akty.akt a SET wady = array_append(a.wady, 'tekst-strony-dziennika-nie-aktu')
  FROM naprawy.sklad_strony_przed_20260917 r
 WHERE r.akt_id = a.id AND r.bieg = 'rozciecie-stron-dziennika-2026-09-17';
```

W `zrodla/akty-prawne` nic nie skasowano i nic nie zmieniono — bieg rusza
wyłącznie skład kanoniczny w `zrodla/teksty`.

## Co przekazać dalej

- **5 780 aktów wraca do wyszukiwania, wektorów i tezowania.** Pod nimi leży
  już ich własna treść. Pozostałe 20 105 nadal trzeba pomijać.
- **Każde 1 000 rozciętych aktów to około 330 pociętych na przepisy** — pomiar
  biegu segmentacji, który na tym materiale przepuszcza 791 aktów zamiast 18.
- **Uzgodnienie zakresu z biegiem naprawy rozjazdu skład–baza.** Ten bieg nadpisał
  14 plików składu już rozciętych. Rejestr `naprawy.sklad_strony_przed_20260917`
  trzyma `md5_po`, więc kolizję widać wprost; przed dalszą pracą na tych plikach
  trzeba rozstrzygnąć, która treść zostaje.
- Nazwy plików się nie zmieniły — oznaczenie publikacyjne wydawcy zostaje.
- Bieg nie wchodził w `akty.jednostka`. Akty rozcięte są teraz **nowym materiałem
  dla toru tekstowego segmentacji**: odrzut `pierwszy-znacznik-nie-jest-1` brał
  się właśnie z cudzego ogona na skanie, a te 5 780 aktów cudzego ogona już nie
  niosą.
- **Wniosek na przyszłość: dwa rozluźnienia naraz to jedno za dużo.** Obie warstwy
  krawędziowe osobno trzymają próg; złożone ze sobą dały część otwierającą się
  winietą gazety. Bramka twardego sprawdzianu w skrypcie wychwyciła to szybciej
  niż pomiar precyzji, bo działa na każdym akcie, nie na próbce z prawdą.

## Warstwa, której brakuje: spis treści zeszytu (projekt, 17.09.2026)

Ogon 20 105 aktów odpada na bramkach istniejących warstw, bo każda z nich pyta
o to samo: czy strona ma paginę i samodzielny nagłówek pozycji. Powody odrzutu,
zmierzone biegiem na sucho 17 września:

| powód | aktów |
|---|---:|
| `brak-znacznika-poz` | 8 546 |
| `naglowki-nie-zgadzaja-sie-z-pagina` | 6 518 |
| `monitor-miedzywojenny` (wyłączony świadomie) | 2 361 |
| `czesc-nie-jest-domknieta` | 1 387 |
| `strona-bez-paginy` | 1 123 |
| `zadna-czesc-nie-jest-domknieta` | 159 |
| `dwa-naglowki-tej-samej-pozycji` | 11 |

Istnieje trzeci element składu drukowany przez wydawcę, którego dotąd nie
używamy: **spis treści zeszytu**. Stoi na pierwszej stronie i podaje dla każdej
pozycji numer, organ, datę i **stronę początkową**. Dowód z materiału —
`DzUrzWoj-podlaskie_2010_21-00400.txt`, 646 806 bajtów — pod adresem jednej
pozycji leży cały zeszyt Nr 21 z 2010 r., a jego pierwsza strona to spis treści:

```
394 – nr XXXVII/218/09 Rady Miasta Grajewo z dnia 22 września 2009 r. w sprawie
      zmian w budżecie miasta Grajewo na 2009 r. …………………………… 1752
…
400 – nr XXXV/189/09 Rady Miejskiej w Surażu z dnia 24 września 2009 r. ……… 1793
```

### Reguła warstwy

1. **Rozpoznanie spisu**: ciąg wierszy postaci
   `<numer pozycji> <myślnik> <opis> <wielokropek> <numer strony>`, rosnący po
   numerze pozycji i niemalejący po numerze strony, dłuższy niż dwie pozycje.
2. **Granica**: początek pozycji N to pierwsze wystąpienie paginy o numerze
   strony równym stronie ze spisu; koniec — znak przed początkiem pozycji N+1.
3. **Sprawdzian całości** (ten sam co w `rozetnij`): suma długości części równa
   się długości pliku co do znaku.
4. **Sprawdzian zgodności**: nagłówek pozycji odczytany z treści musi zgadzać się
   z organem i datą ze spisu treści. Rozbieżność → cała grupa do kolejki.
5. **Domknięcie**: pozycja ostatnia w pliku zostaje urwana i nie wchodzi, tak jak
   dziś w `domkniete`.

### Czego ta warstwa nie rusza

Międzywojennego Monitora Polskiego (2 361 aktów) — tam pierwsza strona niesie
winietę gazety, nie spis treści, i grupa ma zostać wyłączona jak dotąd.

### Miara przed wdrożeniem

Zbiór z prawdą buduje się sam: dla każdej pozycji ze spisu treści znany jest
organ i data, więc po rozcięciu można sprawdzić maszynowo, czy nagłówek części
niesie ten organ i tę datę. Precyzję liczymy jako udział części, które ten
sprawdzian przechodzą — bez ręcznego przeglądu.

## Siódme źródło granicy — sam nagłówek numeru, bez paginy (17.09.2026)

Grupa `brak-znacznika-poz` (8 546 aktów) ma pliki, które **zaczynają się
samodzielnym numerem pozycji** (`242`, `730.`), więc nasuwa się warstwa oparta
wyłącznie na nagłówkach, bez świadka w postaci paginy. Zbudowana i zmierzona na
całym wykazie, z bramkami twardszymi niż paginowe: brak jakiegokolwiek `Poz.`
w pliku, wykaz nagłówków równy co do joty składowi grupy, nagłówki rosnące,
pierwszy otwierający plik, pozycja ostatnia niezapisywana.

| | grup |
|---|---:|
| **rozciętych** | **1** |
| poprawnych z tej jednej (miara tytułem) | 0 |
| odrzut `plik-ma-pagine` | 6 727 |
| odrzut `mniej-niz-dwa-naglowki` | 845 |
| odrzut `przed-pierwszym-naglowkiem-stoi-tresc` | 249 |
| odrzut `naglowki-nie-rownaja-sie-grupie` | 239 |
| odrzut `naglowki-nie-rosna` | 145 |

Powód zerowego zasięgu jest strukturalny, nie do obejścia luzowaniem bramek:
w tekście pozycji stoją wiersze wyliczeń (`1.`, `2.`) nieodróżnialne od nagłówka
numeru, więc warunek równości wykazu nagłówków ze składem grupy odpada prawie
zawsze, a bez niego goły numer nie ma świadka. **Warstwa nie weszła; kod
wycofany.** Siódme źródło granicy tym samym sprawdzone — obszar pozostaje
zamknięty.
