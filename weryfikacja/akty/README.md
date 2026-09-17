# Weryfikacja zbioru aktów prawnych

Potok składa jeden wykaz aktów z sześciu korpusów ELI oraz z materiału starego
systemu Danaco. Niczego nie pobiera z sieci i niczego nie usuwa w `zrodla/` —
wykryte usterki są **oznaczane**, nie naprawiane.

## Uruchomienie

    ./uruchom-wszystko.sh

Kolejność kroków jest wiążąca: krok 3 czyta łańcuchy policzone w kroku 2, a
krok 4 czyta wykaz złożony w kroku 3. Cały przebieg trwa około dwóch minut na
24 rdzeniach.

## Kroki

| Plik | Co robi | Co zapisuje |
|---|---|---|
| `reguly.py` | progi i reguły wykrywania wad, wspólne dla wszystkich kroków | — |
| `01-indeks-plikow.py` | skan 97 400 plików treści: suma kontrolna, ekstrakcja tekstu, kontrola jakości | `wynik/indeks-plikow.jsonl` |
| `01b-indeks-starych.py` | materiał starego systemu: teksty przepisane, wyciągi tekstów jednolitych, jednostki redakcyjne | `wynik/indeks-starych.jsonl` |
| `02-duplikaty.py` | duplikaty bajtowe, łańcuchy tekstów jednolitych, część wspólna korpusów | `wynik/duplikaty.json`, `wynik/duplikaty-grupy.jsonl`, `wynik/lancuchy.json`, `wynik/lancuchy-usterki.json` |
| `03-wykaz.py` | złożenie wykazu: jeden wiersz na akt | `zrodla/01-akty-prawne/wykaz/akty-wykaz.jsonl` |
| `04-metryka.py` | metryka wykazu wraz z kontrolą wobec wcześniejszych pomiarów | `zrodla/01-akty-prawne/wykaz/METRYKA-akty-wykaz.json` |

Moduł wspólny nazywa się `reguly.py`, a nie `wspolne.py`, ponieważ katalog
nadrzędny `weryfikacja/` jest dzielony z weryfikacją orzeczeń, która ma tam
własny moduł o tej nazwie.

## Czym jest jeden akt

Obwieszczenie ogłaszające tekst jednolity to osobna pozycja Dziennika Ustaw,
ale nie osobny akt — jest kolejnym brzmieniem aktu macierzystego. Łańcuch
budujemy odsyłaczem `Tekst jednolity dla aktu`, bo tylko on jest w rejestrze
wypełniony konsekwentnie; odsyłacz odwrotny `Inf. o tekście jednolitym` służy
wyłącznie do kontroli zgodności.

## Wady wykrywane na poziomie pliku

| Kod | Kiedy | Dlaczego taki próg |
|---|---|---|
| `plik-pusty` | rozmiar zero | — |
| `zaslepka-html` | plik HTML poniżej 3 000 B | najkrótsza rzetelna strona ISAP z treścią aktu ma kilkanaście tysięcy bajtów |
| `strona-zapory` | w pierwszych 20 kB stoi „support ID", „Please enable JavaScript" albo „The requested URL was rejected" | zapora serwera oddawała stronę JavaScript z kodem HTTP 200 zamiast treści |
| `pdf-bez-warstwy-tekstowej` | `pdftotext` zwraca poniżej 200 znaków | zero znaków to za ostry próg: skan potrafi oddać kilkanaście znaków ze stopki albo numeru strony |
| `belkot-ocr` | ponad 12 % wyrazów zawiera znak spoza alfabetu polskiego | w poprawnym tekście prawnym udział takich wyrazów to ułamek procenta; przy 12 % tekst jest nieczytelny i bezużyteczny dla wyszukiwania |
| `zla-diakrytyka-univers-pl` | co najmniej 5 znaków z zestawu `∏àÊÍ˝´¸`, udział ponad 0,02 %, **i** obecność `∏` albo `Ê` | sam znak `à` to zwykła litera francuska, a Dziennik Ustaw drukuje umowy międzynarodowe dwujęzycznie — bez warunku rozstrzygającego ręcznie przepisane traktaty z lat dwudziestych dostawały fałszywą wadę |
| `format-niezgodny-z-nazwa:ole2` | plik o nazwie `.pdf` zaczyna się sygnaturą dokumentu Worda | to nie uszkodzenie, tylko niezgodność nazwy z treścią; nazwa „plik uszkodzony" skierowałaby naprawę w złą stronę |
| `tresc-nieoceniona-format-biurowy` | `.rtf`, `.doc`, `.docx` | nie ma tu narzędzia, które rozebrałoby te formaty wiarygodnie; zgadywanie dałoby fałszywe wady |
| `plik-bez-pozycji-w-rejestrze` | nie udało się przypisać pliku do pozycji ELI | — |

Ekstrakcja z PDF obejmuje pierwsze 30 stron. Do rozstrzygnięcia „czy jest
warstwa tekstowa i czy to nie bełkot" to wystarczy, a bez tego limitu skan
kilkuset najgrubszych tekstów jednolitych trwałby dłużej niż cały pozostały
korpus.

## Wady wykrywane na poziomie aktu

| Kod | Znaczenie |
|---|---|
| `brak-pliku-tresci` | żadna pozycja łańcucha nie ma pliku z treścią |
| `tekst-nieaktualny` | najlepszy tekst nie odpowiada stanowi bieżącemu |
| `najlepszy-tekst-wadliwy` | jedyny dostępny tekst ma wadę dyskwalifikującą; szczegół w kodach `najlepszy-tekst:*` |
| `brak-daty-aktu`, `brak-daty-wejscia-w-zycie` | brak daty w rejestrze; druga tylko przy typach normatywnych, bo komunikaty i listy dat wejścia w życie nie mają |
| `data-aktu-niezgodna-z-tytulem` | data z rejestru różni się od daty odczytanej z tytułu |
| `nowelizacje-bez-daty-wejscia-w-zycie` | rejestr zna nowelizacje, ale żadna nie ma daty, więc aktualności nie da się rozstrzygnąć |
| `status-niezgodny-z-korpusem-hf` | rejestr i korpus HuggingFace różnią się co do tego, czy akt obowiązuje |
| `plik-zmieniony-po-zaindeksowaniu` | rozmiar pliku zmienił się między skanem a złożeniem wykazu |
| `cykl-odsylaczy-tekstu-jednolitego`, `obwieszczenie-dla-wielu-aktow-macierzystych`, `niezgodny-odsylacz-zwrotny-tekstu-jednolitego` | niespójności odsyłaczy w rejestrze |

Data odczytana z tytułu liczy się tylko wtedy, gdy przed wyrażeniem „z dnia"
stoją same wyrazy pisane wielką literą (rodzaj aktu i nazwa organu). Jeżeli
pojawia się tam wyraz małą literą, data należy do aktu przywołanego —
„Dekret w sprawie zmiany **dekretu** z dnia 30 grudnia 1918 r.".

## Braki pokrycia to nie wady

Pole `braki_pokrycia` jest osobne od `wady`. Rejestr deklaruje przy 139 881
aktach postać `O` (tekst ogłoszony), której nie ma na dysku, bo pobrano tylko
jej część. To luka pobrania, nie uszkodzenie materiału, i naprawia się ją
inaczej. Trzymanie tego w `wady` przykryłoby wady rzeczywiste, których jest
o trzy rzędy wielkości mniej.

Typ `I` z `texts[]` pomijamy w obu polach: jest bajtowym duplikatem typu `O`
we wszystkich 164 294 przypadkach, więc liczony osobno podwajałby zarówno
pokrycie, jak i braki.

## Wybór najlepszego tekstu

Kandydatami są wszystkie pliki wszystkich pozycji łańcucha. Porządek:

1. **stopień bieżącości** — `3` dla postaci `U` (ELI utrzymuje ją na stan
   bieżący), `2` dla tekstu z najnowszej pozycji łańcucha bez nowelizacji po
   niej, `1` gdy nowelizacje po niej są, `0` dla tekstu ze starszej pozycji;
2. **miejsce w łańcuchu** — akt bywa objęty kilkunastoma tekstami jednolitymi,
   każdy z własnym plikiem ujednoliconym; przy równym stopniu bierzemy ten
   z najpóźniejszego obwieszczenia;
3. **brak wady dyskwalifikującej**;
4. **czytelność maszynowa** — przepisany ręcznie (5), Markdown i czysty tekst
   (4), HTML (3), PDF z warstwą tekstową (2), jednostki starej bazy (1),
   format biurowy (0);
5. długość tekstu.

Aktualność stawiamy przed czytelnością, bo tekst bieżący, choćby w gorszej
postaci, jest prawnie poprawny, a tekst sprzed nowelizacji nie jest — również
wtedy, gdy czyta się go wygodniej.

Nowelizacje z odroczonym terminem wejścia w życie nie czynią dzisiejszego
tekstu nieaktualnym. Rejestr zna zmiany wchodzące w życie za kilka lat
(Kodeks cywilny ma wpis z datą 2028-11-01) i liczenie ich do aktualności dałoby
setki fałszywych ostrzeżeń przy aktach, których tekst jest w tej chwili
poprawny. Datę takiej zmiany zapisujemy w polu
`najblizsza_nowelizacja_przyszla`.

## Kontrola zewnętrzna

Metryka zawiera blok `zgodnosc_z_wczesniejszymi_pomiarami`. Podzbiór
„Dziennik Ustaw, akt w mocy, typ ustawa / rozporządzenie / dekret" ma
niezależny wcześniejszy pomiar i to jedyna dostępna kontrola poprawności
scalania łańcuchów.

| Kategoria | Wcześniej | Teraz | Różnica |
|---|---|---|---|
| aktów w podzbiorze | 27 329 | 27 327 | −2 |
| ma tekst jednolity | 5 520 | 5 521 | +1 |
| tekst ogłoszony, nienowelizowany | 11 238 | 11 237 | −1 |
| tekst ogłoszony, nowelizowany | 1 793 | 2 445 | +652 |
| wyłącznie skan | 8 778 | 8 124 | −654 |

Suma i dwie pierwsze kategorie zgadzają się z dokładnością do jednego aktu, co
potwierdza, że scalanie łańcuchów i odczyt mocy obowiązującej są poprawne.
Rozbieżność siedzi w jednym miejscu: 653 akty nowelizowane, które wcześniejszy
pomiar zaliczył do „wyłącznie skan", a ten do „tekst ogłoszony, nowelizowany".
Sprawdzono trzy możliwe przyczyny — liczenie flagi `textHTML` zamiast typu `H`
w `texts[]`, wymaganie, by plik HTML istniał i nie był zaślepką, oraz liczenie
wyłącznie nowelizacji już obowiązujących — i żadna nie odtwarza tamtego
podziału. Granica przebiega więc w definicji „tekst ogłoszony dostępny" dla
aktów nowelizowanych i pozostaje nierozstrzygnięta.

## Pozycje nierozstrzygnięte

Każda ma jawny powód, żadna nie jest cichą pustką.

* **116 082 akty bez pliku treści** — `tekst_odpowiada_stanowi_biezacemu` ma
  wartość `nieustalone`, a `powod_oceny_stanu` mówi wprost, że nie ma żadnego
  pliku dla aktu ani dla jego łańcucha. To nie jest usterka materiału, tylko
  skutek pobrania części korpusu tekstów ogłoszonych.
* **1 akt z tekstem, ale bez rozstrzygnięcia** (`DU/2018/18`) — rejestr
  wykazuje nowelizacje, ale żadna nie ma daty wejścia w życie, więc nie da się
  powiedzieć, czy tekst jest bieżący.
* **138 plików jednostek ze starej bazy bez pozycji w rejestrze** — akty, które
  nie są aktami Dziennika Ustaw ani Monitora Polskiego: Europejska Konwencja
  Praw Człowieka, Karta Narodów Zjednoczonych, kodeksy etyki zawodowej.
  Pozostają w indeksie z jawnym powodem, nie zostały ukryte.
* **2 pliki w `przepisane/`** (`plan-wymiany-bazy.json`, `raport-bazy.json`) —
  dokumenty robocze projektu, nie teksty aktów.

## Czego potok nie dotyka

`stara-baza/` oraz katalogi pobierania (`eli-T`, `orzeczenia/portal-ms-*`,
`orzeczenia/tsue-cellar`, `orzeczenia/sn`) są otwierane wyłącznie do odczytu.
Zamiast zgadywać z czasu zapisu, czy plik był pobierany w trakcie skanu — cały
korpus `eli-T` pobrano tego samego dnia, więc czas nic nie rozstrzyga — krok 3
porównuje rozmiar każdego pliku z rozmiarem zapisanym w indeksie.
