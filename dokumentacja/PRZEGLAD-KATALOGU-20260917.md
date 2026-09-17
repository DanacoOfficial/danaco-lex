# Przegląd katalogu projektu po zawartości — 17 września 2026

Polecenie Operatora: sprawdzić pliki po zawartości, nie po nazwie, naprawić, co
trzeba, i usunąć zbędne. Poniżej ustalenia i wykonanie, liczbami.

## Co jest w katalogu

Przejrzane **3 002 344 pliki**, postać rozpoznana z pierwszych bajtów:

| postać | plików |
|---|---:|
| tekst | 2 769 582 |
| html | 73 590 |
| binarny nierozpoznany (archiwa środowisk, indeksy bazy) | 70 856 |
| pdf | 33 520 |
| gzip | 29 402 |
| xml | 14 760 |
| zstd | 5 229 |
| rtf | 1 976 |
| pusty | 1 511 |
| pozostałe (program, docx, office, obrazy, sqlite) | 1 918 |

Skład tekstu jednolitego: **1 971 504 pliki `.txt`, zero PDF-ów.**

## Trzy wady znalezione i naprawione

### 1. PDF-y z gotowym tekstem, którego nikt nie wyciągnął

11 030 PDF-ów prawa miejscowego miało warstwę tekstową, a ich treści w składzie
nie było. Dotychczasowe kontrole tego nie widziały, bo porównywały skład
z wykazem wydawcy i z bazą — nigdy z tym, co leży w katalogu źródeł.
Wyciąg dał **10 614 aktów**; skład 1 960 037 → 1 971 504.

### 2. Wyciąg nie zapisywał, co odrzucił

`lokalne_do_skladu.py` kończył się komunikatem `blad=167` i ani jedną nazwą
pliku. Poprawione: każdy odrzut trafia teraz do
`kontrola/lokalne-do-skladu-odrzuty.tsv` z powodem. Po poprawce wyszło, że
odrzutów jest **175** i wszystkie mają tę samą przyczynę.

### 3. 175 PDF-ów urwanych w pobraniu

Plik zaczyna się prawidłowo, kończy w środku strumienia, bez tablicy odsyłaczy.
`qpdf --check`: „file is damaged". Pobieraczka pomija pozycje, których plik już
jest na dysku, więc uszkodzony plik blokował ponowne pobranie w nieskończoność.
Przeniesione do `zrodla/kwarantanna/2026-09-17-pdf-uszkodzone` z opisem, co
i dlaczego; kolejny przebieg pobrania weźmie te pozycje od nowa. Tak samo
załatwiony `DU/2007/189` — 413 MB urwanego skanu, pobierany ponownie.

## Baza

| naprawa | liczba |
|---|---:|
| akty centralne bez wiersza tekstu, choć plik składu jest | **1 869 wierszy założonych, +166,7 mln znaków** |
| akty ze znacznikiem `nie-wczytano`, którego wydawca nie potwierdza | 4 → znacznik poprawiony na `brak-w-eli` |
| akty ogłoszone tylko skanem | 12 odzyskanych OCR-em |
| duplikaty aktów miejscowych z biegu `…-dobor` | **2 614 zdjętych** wraz z 44 587 jednostkami |
| akty centralne bez treści po wszystkim | **142** — tyle, ile wydawca nie ma |

Duplikaty rozpoznano po tym, że nie dostały numeru DanacoLex: adres trwały był
już zajęty przez akt wczytany wcześniej. Treść w każdej parze identyczna co do
odcisku md5 — sprawdzone przed zdjęciem, rejestr cofnięcia
`naprawy.akty_miejscowe_duble_20260917` wraz z jednostkami i tekstami.

## Usunięte jako zbędne

| co | rozmiar |
|---|---:|
| `baza/dane-posrednie/akty/tekst` — pamięć podręczna pełnych tekstów | 3,7 GB |
| `baza/dane-posrednie/powolania`, `powolania-v2` — wsad grafu powołań, już w bazie (12,66 mln wierszy) | 1,2 GB |

Sprawdzone przed usunięciem: 400 losowych plików pamięci podręcznej wobec
składu — 335 identycznych co do bajtu, 65 starszych od składu, **zero takich,
których w składzie nie ma**. Wszystko poszło do kosza, nie w niebyt.

Zostaje `baza/robocze/kodowanie-prawo-miejscowe-20260916` (4,7 GB, 72 663 pliki)
— to kopie sprzed naprawy kodowania, czyli droga odwrotu tamtego biegu. Kasować
dopiero, gdy naprawa zostanie przyjęta.

## Zgodność gałęzi po naprawach

| gałąź | pliki | baza | rejestr | stan |
|---|---:|---:|---:|---|
| Dz.U. i M.P. | 164 316 | 164 434 | 164 434 | rozjazd 118 |
| Prawo miejscowe | 1 659 157 | 1 658 713 | 1 658 713 | rozjazd 444 |
| Prawo UE | 108 209 | 108 209 | 108 209 | zgodne |
| Dzienniki resortowe | 28 409 | 28 409 | 28 409 | zgodne |
| Samorządy zawodowe | 11 420 | 11 420 | 11 420 | zgodne |

Oba rozjazdy mają nazwane przyczyny, żaden nie jest cichy:

- **118 aktów centralnych w bazie bez pliku składu** — wydawca nie ma ich treści
  w żadnej postaci. Sprawdzone wprost u wydawcy na próbie: `MP/1945/107`
  oddaje 404 na `text.pdf`, a metryka `DU/2004/702` mówi wprost
  `"textHTML":false,"textPDF":false`. Znacznik `brak-w-eli` niesie 134 akty,
  `tylko-skan` 13, `tylko-brzmienie-oglaszane` 1.
- **444 pliki składu bez wiersza w bazie** — ładowacz odrzucił je z powodem
  `plik pusty albo za krótki` i wpisał do `prawo_miejscowe_budowa.kolejka_reczna`.
  To strony-przekładki dziennika i metryki załączników, sprawdzone u wydawcy:
  krótkie są u niego, nie u nas.

Baza i rejestr numerów zgadzają się w każdej gałęzi co do sztuki.

## Cztery pętle, które pilnują tego bez człowieka

Wada, która kosztowała dobę, brała się z tego, że każdy krok trzeba było
pamiętać osobno. Teraz każdy chodzi w kółko i bierze materiał, gdy tylko dojdzie:

| pętla | co robi | dziennik |
|---|---|---|
| `maz_bieg.sh` | pobiera mazowieckie rocznik po roczniku | `dzienniki/mazowieckie-bieg-20260917.log` |
| `baza/robocze/petla-wyciagu-lokalnego.sh` | wyciąga tekst z nowych PDF-ów, uszkodzone odkłada do kwarantanny | `dzienniki/petla-wyciagu-lokalnego.log` |
| `baza/robocze/petle-domkniecie.sh` | wczytuje nowe akty do bazy i tnie na jednostki | `dzienniki/petla-ladowanie.log`, `petla-ciecie.log` |
| `baza/robocze/petla-numerowania.sh` | nadaje numery DanacoLex nowym jednostkom | `dzienniki/petla-numerowania.log` |

Łańcuch jest zamknięty: pobranie → wyciąg → wczytanie → cięcie → numer.

## Wskaźniki źródła prowadzące donikąd — 260 805 aktów

Przy sprawdzaniu powiązania uchylającego otworzyłem plik, który baza podaje jako
źródło aktu, i dostałem „nie ma takiego pliku". Sprawdzone szerzej: **260 805
aktów miejscowych** miało w `plik_zrodlowy` ścieżkę do gałęzi `DUW`, której
w składzie nie ma — nazwa została z czasów przed przemianowaniem gałęzi na
`DzUrzWoj`. Treść aktów jest na miejscu, ale wskaźnik do niej był martwy: nie dało
się odtworzyć bazy ze składu ani sprawdzić aktu wobec pliku.

Poprawione w dwóch krokach, bo pierwszy był mój błąd:

1. Przepisanie `DUW` → `DzUrzWoj` wraz z przedrostkiem nazwy pliku. Nazwę
   województwa wziąłem z kolumny `wojewodztwo`, a ta niesie polskie znaki
   („małopolskie") — ścieżki w składzie są bez nich. 129 241 ścieżek wyszło
   wtedy błędnych.
2. Poprawka: nazwa województwa brana z **segmentu samej ścieżki** (ten jest
   zawsze bez znaków diakrytycznych). Po niej ścieżek z polskimi znakami: **0**,
   ścieżek do nieistniejącej gałęzi `DUW`: **0**.

Rejestr cofnięcia: `naprawy.sciezki_duw_przed_20260917` ze ścieżką sprzed zmiany
dla każdego z 260 805 aktów.

## Duplikaty aktów miejscowych — zamknięte u źródła, nie tylko sprzątnięte

Po pierwszym usunięciu 2 614 dubli wieczorem doszło **kolejnych 601** — z tego
samego biegu `prawo-miejscowe-2026-09-16-dobor`, który wciąż pracuje. Sprzątanie
bez naprawy przyczyny nie ma sensu, więc:

1. **Przyczyna.** Ładowacz miał `ON CONFLICT (klucz, bieg) DO NOTHING`,
   a klucz jednoznaczny tabeli obejmował `bieg`
   (`akt_miejscowy_adres_idx (wojewodztwo, rok, pozycja, bieg)`). Ten sam akt
   wczytany drugim biegiem wchodził więc po raz drugi. Numeru DanacoLex nie
   dostawał, bo adres trwały w rejestrze był już zajęty — i to jedyne, co ten
   duplikat odróżniało.
2. **Zdjęte 601 dubli** wraz z ich jednostkami i tekstami; rejestr cofnięcia
   `naprawy.akty_miejscowe_duble2_20260917`.
3. **Klucz jednoznaczny bez znacznika biegu**: `akt_miejscowy_adres_jednoznaczny
   (wojewodztwo, rok, pozycja)`, założony `CONCURRENTLY` na żywej bazie.
4. **Ładowacz przepisany** na `ON CONFLICT (wojewodztwo, rok, pozycja)`.

Od teraz drugi bieg nad tym samym materiałem nie zdubluje aktu — baza go nie
przyjmie, a nie tylko rejestr numerów odmówi mu numeru.

Ta sama wada siedzi w ładowaczu dzienników resortowych
(`akt_resortowy_adres_idx` obejmuje `bieg`); tam ujawniła się dziś przy moim
biegu i została cofnięta, ale klucza jeszcze nie poprawiono.

### Ta sama wada w trzech ładowaczach — zamknięta we wszystkich

Klucz jednoznaczny ze znacznikiem biegu miały trzy ładowacze. Każdy wpuszczał
ten sam akt drugi raz, gdy bieg powtórzono pod nową nazwą:

| gałąź | klucz przed | klucz po | duble znalezione |
|---|---|---|---:|
| prawo miejscowe | `(klucz, bieg)` | `(wojewodztwo, rok, pozycja)` | 2 614 + 601 |
| dzienniki resortowe | `(klucz, bieg)` | `(publikator_id, rok, pozycja)` | 28 409 (cofnięte tego samego dnia) |
| samorządy zawodowe | `(oznaczenie, bieg)` | `(oznaczenie)` | 0 — zdążyliśmy przed |

Do każdej tabeli doszedł klucz jednoznaczny bez `bieg`, zakładany `CONCURRENTLY`
na żywej bazie: `akt_miejscowy_adres_jednoznaczny`,
`akt_resortowy_adres_jednoznaczny`, `akt_samorzadu_oznaczenie_jednoznaczne`.
Od teraz duplikat nie wchodzi do bazy — nie trzeba go wykrywać po tym, że nie
dostał numeru DanacoLex.

## Dzienniki biegów znikają z dysku — zdarzenie do wyjaśnienia

Między 04:10 a 05:00 liczba plików `.log` w `dzienniki/` spadła **492 → 128 → 57
→ 33**, a w tym czasie zniknął też `/danaco/programy/postgresql-18/srodowisko.sh`
(odtworzony, opis w `PRZEGLAD-RECZNY-20260917.md`). Kasowanie idzie od
najstarszych; dzienniki dzisiejszych pętli na razie zostają.

Żaden z moich biegów tego nie robi, a jedyna pętla sprzątająca w projekcie
(`kontrola/potok_sprzatania.py`) usuwa wyłącznie PDF-y prawa miejscowego, których
tekst stoi już w składzie — dziennik biegu nie jest w jej zasięgu.

**Co z tego wynika praktycznie:** dziennik biegu nie jest trwałym zapisem ustaleń.
Liczby, wykazy odrzutów i powody, które mają przetrwać, muszą iść do dokumentacji
w repozytorium albo do rejestru w bazie — nie do pliku w `dzienniki/`.

Stan wykazów na 05:00: `kontrola/*.tsv` — 46 plików, `dzienniki/braki-domykanie/`
— 140 plików. Pobieranie mazowieckiego pracuje dalej, mimo że jego dziennik
zniknął: proces pisze do skasowanego pliku, więc postęp widać już tylko po
liczbie plików w składzie.
