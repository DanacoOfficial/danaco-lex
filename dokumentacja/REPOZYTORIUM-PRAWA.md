# Repozytorium prawa Danaco LEX

Dokument opisuje, co repozytorium zawiera, jak jest zbudowane i jakimi regułami
się rządzi. Stan liczbowy bazy: `python-lex kontrola/metryka_bazy.py` (wynik do katalogu
biegów), drzewo biblioteki: `dokumentacja/DRZEWO-BIBLIOTEKI.md`
(`python-lex kontrola/drzewo_zrodel.py`).

## Zakres: prawo obowiązujące w Rzeczypospolitej Polskiej

Katalog źródeł prawa wyznaczają art. 87 i 91 Konstytucji.

| Źródło prawa | Publikator | Gałąź składu | Schemat w bazie |
|---|---|---|---|
| Konstytucja, ustawy, rozporządzenia | Dziennik Ustaw | `dziennik-ustaw/` | `akty` |
| Akty prawa wewnętrznego, uchwały, obwieszczenia | Monitor Polski | `monitor-polski/` | `akty` |
| Ratyfikowane umowy międzynarodowe | Dziennik Ustaw | `dziennik-ustaw/` | `akty` |
| Prawo organizacji międzynarodowej | Dziennik Urzędowy UE | `dziennik-urzedowy-unii-europejskiej/` | — |
| Akty prawa miejscowego | dzienniki urzędowe województw | `dzienniki-urzedowe-wojewodztw/` | `prawo_miejscowe_budowa` |
| Akty resortowe | dzienniki urzędowe ministrów | `dzienniki-urzedowe-ministrow/` | — |
| Akty urzędów centralnych | dzienniki urzędowe urzędów | `dzienniki-urzedowe-urzedow-centralnych/` | — |
| Akty samorządów zawodowych | zbiory uchwał samorządów | `samorzady-zawodowe/` | — |
| Interpretacje podatkowe | Krajowa Informacja Skarbowa | — | `interpretacje_budowa` |

Obok prawodawstwa baza prowadzi orzecznictwo (`orzecznictwo`) oraz piśmiennictwo
prawnicze: tezy, autotezy, linie orzecznicze i komentarze (`pismiennictwo`).

## Skład tekstowy

Majątkiem źródłowym projektu jest `zrodla_biblioteka/` — wyłącznie pliki `.txt`, z których
da się odtworzyć bazę od zera (ustalenia Operatora z 19.09.2026):

| Katalog | Zawartość | Nazwa pliku |
|---|---|---|
| `zrodla_biblioteka/akty/<publikator>/<rok>/` | akty prawne, układ jak w repozytorium wydawcy | `<publikator>_<rok>_<pozycja>.txt`, bez zer wiodących; prawo UE z CELEX w miejscu pozycji |
| `zrodla_biblioteka/orzeczenia/<instancja>/<rok>/` | orzeczenia z uzasadnieniem, tezami i autotezami | `<sygnatura>_<data>_<DanacoLex>.txt` |
| `zrodla_biblioteka/komentarze/<akt>/` | komentarze do przepisów | `art-<nr>_<autor>_<DanacoLex>.txt` |
| `zrodla_biblioteka/linie-orzecznicze/<dziedzina>/` | linie orzecznicze redakcji | `<tytuł>_<DanacoLex>.txt` |
| `zrodla_biblioteka/interpretacje-podatkowe/<rok>/` | interpretacje podatkowe i pisma MF (1982–2016 z eureki, 2022–2026 z KIS) | `<sygnatura>_<data>_<DanacoLex>.txt`; eureka bez numeru DanacoLex — nadaje go wczytanie |
| `zrodla_biblioteka/wzory-pism/` | wzory pism | `<nr>_<tytuł>.txt` |
| `zrodla_biblioteka/pismiennictwo/` | pozostałe piśmiennictwo | — |

Wykazy, metryki i dzienniki pochodzenia (`.tsv`, `.jsonl`, `.md`) leżą poza składem,
poza projektem (`baza/miejsca.py`). Układ składu odwzorowuje wydawcę; układ wedle
dziedzin daje usługa.

Zasady, których pilnuje `kontrola/kontrola_skladu.py`:

1. **Jeden akt w jednym wydaniu = jeden plik w jednym miejscu.** Bez dowiązań,
   bez kopii w katalogach roboczych, bez drugiego składu obok.
2. **Wyłącznie pliki tekstowe.** PDF i HTML są postacią przejściową: po wyciągnięciu
   treści do `.txt` materiał pobrania schodzi poza projekt. W bibliotece od 21.09.2026
   nie ma ani jednego pliku innego niż `.txt` (`kontrola/umowa_biblioteki.py`).
3. **Nazwa pliku to oznaczenie publikacyjne nadane przez wydawcę.** Nigdy nasze
   oznaczenie, bez naszych przyrostków i bez zer wiodących (wyjątek: przy zbiegu nazw
   wchodzi odcisk treści, a gdy odcisk złożyłby się z samych cyfr — ze znacznikiem
   `odc-`, żeby nie udawał numeru DanacoLex):
   `DzU_1997_553.txt`, `DzUrzWoj-zachodniopomorskie_2025_1853.txt`,
   `DzUrzUE_2016_32016R0679.txt`.
4. **Metryka oznacza konkretne wydanie.** Pod daną metryką leży dokładnie to
   wydanie i nic innego — także nie tekst ujednolicony Kancelarii Sejmu
   (stopka „©Kancelaria Sejmu"), który jest opracowaniem, a nie wydaniem.
5. **Sposób wykonania nie ma znaczenia.** Tekst wyciągnięty z HTML-a, z PDF-a,
   z rozpoznania skanu czy złożony z kilku plików jest tekstem tego wydania
   i nosi jego metrykę.

## Wersjonowanie

Nie tworzymy własnych tekstów sumujących nowelizacje — takiego dokumentu nikt nie
ogłosił, więc nie ma on metryki. Wersjonowanie aktu to ciąg wydań ogłoszonych
przez wydawcę:

- akt macierzysty,
- każdy urzędowy tekst jednolity (osobna pozycja dziennika, osobny plik),
- każda ustawa zmieniająca (osobny akt, osobny plik).

Ciąg wydań trzyma `akty.akt.pozycje_lancucha`, a powiązania między aktami
`akty.powiazanie_aktu` (role `zmienia`, `tekst-jednolity`, `wydany-na-podstawie`).
Kodeks karny ma tak zapisany akt macierzysty z 1997 r. i dziewięć tekstów
jednolitych.

Osobno, na poziomie przepisu, `akty.brzmienie` prowadzi oś czasu: każde brzmienie
ma zakres dat obowiązywania, a więz bazy zabrania, żeby dwie wersje tego samego
przepisu obowiązywały w tym samym dniu. Stan prawny na dowolny dzień wynika
z bazy i składa się go na żądanie, a nie przechowuje jako plik.

## Klasyfikacja

Klasyfikacja pochodzi wyłącznie od wydawcy. Dla aktów centralnych są to hasła
przedmiotowe ze słownika Sejmu (`wspolne.haslo_przedmiotowe`, powiązania
`akty.akt_haslo`), dla prawa UE deskryptory EuroVoc. Zakaz zakładania własnych
dziedzin, kodów i reguł dopasowania po tytule opisuje
`dokumentacja/KLASYFIKACJA-AKTOW.md`.

## Indeks

Każdy byt treści ma własny numer Danaco LEX i wiersz w `wspolne.indeks`: akty,
jednostki redakcyjne, akty miejscowe, orzeczenia, tezy, autotezy, linie
orzecznicze, komentarze. Indeks jest obowiązujący i niezależny od oznaczeń
wydawców.

## Reguły pracy

- **Źródła prawa mieszkają wyłącznie w `zrodla_biblioteka/`** — katalog roboczy nigdy nie
  jest miejscem przechowania. Przed usunięciem czegokolwiek uruchamia się
  `kontrola/straznik_zrodel.py` (`dokumentacja/ZASADA-ZRODEL.md`).
- **Zapisy do bazy są addytywne** — uzupełnia się puste kolumny i dokłada wiersze;
  każdy bieg ma rejestr cofnięcia i wpis w `wspolne.dziennik_biegow`.
- **Przypisanie zapada tylko wtedy, gdy jest jednoznaczne.** Materiał wątpliwy
  idzie do kolejki, nie do bazy.
- **Kanały pozyskania** wraz z drogami zapasowymi opisuje
  `dokumentacja/ZRODLA-KANALY.md`, a praktykę pobierania
  `dokumentacja/ZRODLA-POBIERANIE-PRAKTYKA.md`.
