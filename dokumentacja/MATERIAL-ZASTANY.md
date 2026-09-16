# Materiał zastany w `zrodla/01-akty-prawne` — rozstrzygnięcie o wycofaniu

Stan: 16.09.2026. Dokument rozstrzyga, co z materiału zastanego wolno wycofać,
a co zostaje i pod jakim warunkiem będzie można je zdjąć.

**Wynik badania: nie wycofano niczego.** Żaden z trzydziestu trzech katalogów nie
przechodzi wszystkich trzech sprawdzianów. Powody są niżej, katalog po katalogu.

## Sprawdzian

Wycofaniu podlega wyłącznie katalog, dla którego wszystkie trzy odpowiedzi wypadają
pomyślnie:

1. treść jest w składzie `zrodla/00-tekst-jednolity`,
2. materiał jest odtwarzalny biegiem kodu z repozytorium,
3. żaden działający kod go nie czyta.

## Ustalenie pierwsze: `POCHODZENIE.tsv` nie nadaje się jeszcze na narzędzie rozstrzygające

Wykaz pochodzenia miał zapisywać, z jakiego pliku źródłowego powstał każdy plik
składu. W rzeczywistości opisuje **piątą część składu**, a dla pięciu z siedmiu
gałęzi jest pusty.

| Gałąź | Plików w składzie | Z zapisem pochodzenia | Pokrycie |
|---|---:|---:|---:|
| `DzU` | 97 805 | 63 098 | 64,5 % |
| `MP` | 66 605 | 66 478 | 99,8 % |
| `DzUrzWoj` | 1 638 264 | 260 842 | 15,9 % |
| `DzUrzUE` | 105 446 | 0 | 0 % |
| `DzUrzMin` | 19 441 | 0 | 0 % |
| `DzUrzCentr` | 8 968 | 0 | 0 % |
| `SamorzadZaw` | 7 949 | 0 | 0 % |
| **razem** | **1 944 481** | **390 418 wierszy** | **~20 %** |

Plik ma przy tym dwa różne kształty wiersza: 129 576 wierszy czterokolumnowych
(`nazwa pliku składu`, `źródło`, `sposób`, `data`) i 260 842 wiersze ośmiokolumnowe
zaczynające się od `DUW` (`DUW`, `cel`, `źródło tekstowe`, `źródło PDF`,
`województwo`, `rok`, `tryb`, `rozmiar`). Kto czyta ten plik jednym wzorcem, widzi
połowę zapisów.

**Wniosek:** brak wiersza w `POCHODZENIE.tsv` **nie jest** dowodem, że treści
katalogu nie ma w składzie — tak samo jak obecność wiersza nie jest dowodem, że
treść przeniesiono w całości (patrz ustalenie trzecie). Dopóki wykaz nie obejmie
składu, rozstrzygnięcie o wycofaniu 23 GB na jego podstawie byłoby zgadywaniem.

## Ustalenie drugie: zapisane ścieżki źródłowe w większości już nie istnieją

Wykaz wskazuje 640 449 różnych plików źródłowych. Sprawdzenie na dysku:

| Katalog w zapisach | Wierszy wskazuje | Plików nadal na dysku | Trafień |
|---|---:|---:|---:|
| `lokalne-tekst` | 260 842 | 13 034 | 0 |
| `lokalne` | 250 030 | 659 | 0 |
| `eli-sejm-pdf` | 5 399 | 40 243 | 0 |
| `eli-O-tekst` | 79 658 | 80 689 | 79 654 |
| `eli-sejm-html` | 38 225 | 39 109 | 38 225 |

Materiał, z którego zbudowano prawo miejscowe, **został już usunięty wcześniejszymi
biegami sprzątania**. To, co dziś leży w `lokalne` i `lokalne-tekst`, jest materiałem
nowym, jeszcze nieprzerobionym — i jest w tej chwili dopisywane przez biegi równoległe.

## Ustalenie trzecie: obecność w składzie nie znaczy, że treść przeniesiono w całości

Sprawdzono wszystkie 17 594 pliki `*.tekst.txt` z `eli-sejm-pdf`. Każdy ma
odpowiednik w składzie — ale **1 147 odpowiedników jest mniejszych niż połowa
źródła**, a w skrajnych przypadkach ma 5 % jego objętości.

Przykład rozstrzygający — `DzU 2022 poz. 208` (rozporządzenie Ministra Zdrowia
o substancjach czynnych):

| Postać | Objętość | Co zawiera |
|---|---:|---|
| `eli-sejm-pdf/bufor-5/DU_2022_208.tekst.txt` | 91 592 B | pełny tekst wraz z trzema załącznikami |
| `eli-sejm-html/DU/2022/208.html` | 19 906 B | tekst rozporządzenia, załączniki tylko w spisie treści |
| `00-tekst-jednolity/DzU/2022/DzU_2022_208.txt` | 4 647 B | to samo co HTML |

Skład zapisał wierną postać HTML-a — a HTML wydawcy **nie zawiera treści
załączników**. Jedynym egzemplarzem treści załączników jest bufor PDF-owy.
Katalog nazwany „buforem" okazał się jedynym nośnikiem treści 1 147 aktów.

To jest zarazem osobna, otwarta wada składu — nie przedmiot tego zlecenia, ale
pozycja do rejestru luk.

## Rozstrzygnięcie katalog po katalogu

Kolumna **W składzie** podaje, ile plików katalogu figuruje w `POCHODZENIE.tsv`
jako źródło pliku składu.

### Zostają, bo treści nie ma w składzie (sprawdzian 1)

| Katalog | Rozmiar | Plików | W składzie | Warunek zdjęcia |
|---|---:|---:|---:|---|
| `eli-html-wydania` | 3,9 GB | 7 776 | 0 | wczytanie przez `baza/ladowanie/wydania_obwieszczen.py` i zapis pochodzenia dla powstałych plików składu |
| `nalegalu-cc0` | 1,4 GB | 60 680 | 0 | dopasowanie 81 015 pozycji archiwum do składu; sam `nalegalu.zip` (227 MB) nie jest kopią katalogu `rozpakowane/` — zawiera 20 336 pozycji więcej |
| `eli-uzupelnienia-2026-09-16` | 1,4 GB | 19 813 | 0 | przerobienie materiału do składu; katalog założony dziś o 12:20 przez bieg w toku |
| `eli-sejm-pdf` | 696 MB | 40 243 | 0 | uzupełnienie składu o treść załączników dla 1 147 aktów (patrz ustalenie trzecie) |
| `eli-rejestr` | 276 MB | 2 234 | 0 | wykaz wydawcy — poza zakresem wycofania |
| `eli-W` | 228 MB | 829 | 5 | rozstrzygnięcie pozostałych 824 pozycji |
| `eurlex-metadane` | 181 MB | 76 | 0 | metryka aktów UE, potrzebna przy każdym wczytaniu |
| `wersje-tekstow` | 101 MB | 2 145 | 0 | materiał nieodtwarzalny — wydawca nie wydaje go ponownie |
| `eli-O-ocr-strony` | 85 MB | 18 786 | 0 | domknięcie scalania stron w całe akty |
| `rtf-import-20260914` | 84 MB | 371 | 0 | materiał nieodtwarzalny |
| `przepisane` | 33 MB | 1 129 | 0 | materiał nieodtwarzalny — teksty przepisane ręcznie |
| `archiwum-rtf` | 13 MB | 1 | 0 | materiał nieodtwarzalny (`arch_akty.tgz`) |
| `eurlex-wykazy` | 9,9 MB | 84 | 0 | wykaz wydawcy |
| `eli-U` | 476 KB | 6 | 0 | teksty ujednolicone nie wchodzą do składu — kasowanie zabrałoby jedyny egzemplarz |
| `eli-T-stara-konwencja` | 48 KB | 1 | 0 | rozstrzygnięcie pozycji |
| `odzysk-20260916` | 792 KB | 12 | 0 | domknięcie biegu odzysku |

### Zostają, bo są skanami bez tekstu w składzie

| Katalog | Rozmiar | Plików | Uwaga |
|---|---:|---:|---|
| `eli-O-przed2002` | 406 MB | 4 | `D20070189.pdf` (413 MB) nie ma odpowiednika `DzU_2007_189.txt` w składzie |
| `eli-O-skany` | 396 MB | 3 | `DU_2007_189.pdf` jest **bajtowo tożsamy** z powyższym (md5 `0e9805c2…`) |
| `hf-poland-laws` | 284 MB | 2 | dwa pliki `.parquet`, materiał obcy, odtwarzalny z HuggingFace, ale nieprzerobiony |
| `dzienniki-resortowe-skany` | 68 KB | 0 | katalog pusty, cel skryptu sprzątania |
| `eli-pdf-wydania` | 20 KB | 0 | katalog pusty, cel skryptu sprzątania |

**Do zrobienia osobno:** 413 MB zajmuje ta sama treść w dwóch miejscach.
Zdjęcie jednego z dwóch egzemplarzy to najtańsze 413 MB w całym katalogu, ale oba
katalogi były dziś dopisywane (12:33 i 15:05) i oba stoją w wykazie
`kontrola/sprzatanie_pdf_aktow.py`. Wymaga uzgodnienia z biegiem OCR-u.

### Zostają, bo czyta je działający kod (sprawdzian 3)

| Katalog | Rozmiar | Plików | W składzie | Kto czyta |
|---|---:|---:|---:|---|
| `eli-sejm-html` | 7,1 GB | 39 109 | 38 225 (97,7 %) | `baza/ladowanie/akty_wspolne.py` (stała `ELI_SEJM_HTML`), `baza/ladowanie/akty_tekst.py` (postać `H`), siedem skryptów `weryfikacja/` |
| `eli-O-tekst` | 1,2 GB | 80 689 | 79 654 (98,7 %) | `baza/segmentacja/segmentuj_przepisy.py` i `…_pelny.py`, `baza/ladowanie/akty_wspolne.py`, `akty_tekst.py` |
| `eli-O-ocr` | 21 MB | 2 245 | 2 244 (99,9 %) | jak wyżej, plus piętnaście skryptów `katalogowanie/ocr-akty/` |
| `eli-T` | 20 MB | 179 | 10 | dwadzieścia skryptów, m.in. `baza/ladowanie/teksty_ze_skladu.py` |
| `eli-uzupelnienia-2026-09-14` | 39 MB | 3 643 | 621 | `kontrola/sprzatanie_pdf_aktow.py` |
| `eli-brakujace-wydania-20260916` | 403 MB | 544 | 0 | `pozyskiwanie/eli-sejm/dociag_wydan_lancucha.py` |
| `eli-umowy-ocr-20260916` | 884 KB | 99 | 99 (100 %) | `pozyskiwanie/eli-sejm/umowy_ocr_skanow.py` |

`eli-sejm-html` i `eli-O-tekst` to jedyne duże katalogi, których treść naprawdę
stoi w składzie i które da się odtworzyć z API ELI. Zatrzymuje je wyłącznie
sprawdzian trzeci.

**Warunek zdjęcia obu:** przestawienie `baza/ladowanie/akty_tekst.py` i
`baza/segmentacja/segmentuj_przepisy_pelny.py` na skład (wzorem gotowego już
`baza/ladowanie/teksty_ze_skladu.py`, który czyta `00-tekst-jednolity` i używa
`POCHODZENIE.tsv` wyłącznie do rozstrzygnięcia postaci urzędowej, nie do sięgania
po pliki), a następnie przestawienie indeksów w `weryfikacja/akty/` i
`weryfikacja/akty-tresc/`. Wtedy oba katalogi zwalniają **8,3 GB** i są odtwarzalne
biegiem `pozyskiwanie/eli-sejm/pobierz.sh`.

### Zostają, bo są dopisywane w tej chwili

| Katalog | Rozmiar | Plików | Ostatni zapis | Bieg |
|---|---:|---:|---|---|
| `lokalne-tekst` | 1,4 GB | 13 034 | 16.09 21:04 | `maz_tekst.js` (pid 724440) |
| `lokalne` | 2,1 GB | 659 | 16.09 20:57 | pętla prawa miejscowego, `24_kodowanie_prawo_miejscowe.py` (pid 1510182) |

Do tego `kontrola/potok_sprzatania.py` (pid 728471) biegnie od siedmiu godzin i sam
kasuje PDF-y, dla których tekst już stoi w składzie. Wchodzenie mu w drogę własnym
kasowaniem tych samych katalogów groziłoby stanem pośrednim.

### Nie podlegają wycofaniu z założenia

`wykaz` (553 MB), `eli-rejestr-2026` (606 MB), `dzienniki-resortowe-wykazy` (9,0 MB)
— wykazy wydawcy, z których ładowarki biorą metrykę aktów przy każdym wczytaniu.
`wykaz` jest czytany przez ponad dwieście plików kodu.

## Co trzeba zrobić, żeby to zlecenie dało się w ogóle wykonać

1. **Domknąć `POCHODZENIE.tsv` do pełnego pokrycia składu** — dziś opisuje 20 %
   i milczy o czterech gałęziach w całości. Bez tego sprawdzian pierwszy nie działa.
2. **Ujednolicić kształt wiersza** albo opisać oba kształty w nagłówku pliku.
3. **Dopisać do wykazu porównanie objętości** źródła i pliku składu. Sprawdzian
   „plik istnieje" przepuścił 1 147 aktów, którym w składzie brakuje załączników.
4. **Przestawić ładowarki i segmentację na skład** — to odblokowuje 8,3 GB
   w `eli-sejm-html` i `eli-O-tekst`.

Dopiero po punktach 1–4 wycofanie materiału zastanego będzie rozstrzygnięciem
z liczb, a nie zakładem.

## Stan składu przy tym badaniu

Sprawdzony przed i po (nic nie usuwano):

| Pomiar | Plików |
|---|---:|
| przed badaniem | 1 943 926 |
| po badaniu | 1 944 481 |

Skład urósł o 555 plików w gałęzi `DzUrzWoj` — to zapisy biegu równoległego.
`kontrola/kontrola_skladu.py` zgłasza 261 naruszeń (260 plików poniżej 200 B oraz
`DzUrzWoj/mazowieckie/2017/_puste.txt` o nazwie niezgodnej z konwencją) — stan
zastany, niezwiązany z tym badaniem.
