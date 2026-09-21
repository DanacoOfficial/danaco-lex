# Biblioteka źródeł Danaco LEX

Tu leży **majątek źródłowy projektu**: treść dokumentów prawnych w plikach `.txt`.
Z tego katalogu da się zbudować bazę od zera. Nic innego tu nie stoi — wykazy są
w `ewidencja/`, pliki odłożone w `kwarantanna/`, surowiec i paczki pobrań
w `material-odniesienia/`.

## Zasady

1. **Jeden dokument = jeden plik `.txt`.** Jeden akt w jednym wydaniu, jedno orzeczenie
   z tezą i autotezą, jedna interpretacja. Bez dowiązań, bez kopii, bez drugiego składu obok.
2. **Nazwa pliku to oznaczenie nadane przez wydawcę**, bez zer wiodących i bez naszych
   przyrostków: `DzU_1997_553.txt`, `DzUrzWoj-zachodniopomorskie_2025_1853.txt`,
   `DzUrzUE_2016_32016R0679.txt`.
3. **Układ katalogów odwzorowuje repozytorium wydawcy** — publikator i rok dla aktów,
   instancja i rok dla orzeczeń. Podziału wedle dziedzin prawa nie ma w katalogach;
   niesie go baza na usłudze.
4. **Każdy plik zaczyna się metryczką**, a treść stoi pod wierszem `Treść:`. Metryczka
   aktu niesie oznaczenie, tytuł, **status: obowiązujący albo uchylony**, daty i nowelizacje;
   metryczka orzeczenia — sygnaturę, sąd, rodzaj, datę i numer DanacoLex. Gdy baza statusu
   nie zna, wiersza nie ma — statusu się nie zmyśla.
5. **Nowelizacja to osobny plik**, bo jest osobną pozycją publikacyjną. Który akt zmienia
   i kiedy — stoi w metryczce aktu zmienianego (`Nowelizacje`, `Zmieniany przez`,
   `Tekst jednolity`) i zmieniającego.
6. **Tekst ujednolicony nie jest wydaniem.** Opracowania (np. teksty Kancelarii Sejmu)
   leżą poza biblioteką, w `material-odniesienia/`.
7. **Pliku się nie nadpisuje.** Wadliwy idzie do `kwarantanna/<data>-<naprawa>/`, a na
   jego miejsce wchodzi nowy.

## Gałęzie

| Katalog | Co w nim leży | Nazwa pliku |
|---|---|---|
| `akty/<publikator>/<rok>/` | akty prawne wszystkich publikatorów | `<publikator>_<rok>_<pozycja>.txt` |
| `orzeczenia/<instancja>/<rok>/` | orzeczenia z uzasadnieniem, tezą i autotezą | `<sygnatura>_<data>_<DanacoLex>.txt` |
| `interpretacje-podatkowe/<rok>/` | interpretacje i pisma organów podatkowych | `<sygnatura>_<data>_<DanacoLex>.txt` |
| `komentarze/<akt>/` | komentarze rozebrane na artykuły | `art-<nr>_<autor>_<DanacoLex>.txt` |
| `linie-orzecznicze/<dziedzina>/` | linie orzecznicze redakcji | `<tytuł>_<DanacoLex>.txt` |
| `wzory-pism/<zbiór>/` | wzory pism procesowych | `<nr>_<tytuł>.txt` |
| `pismiennictwo/` | tezy, autotezy, piśmiennictwo otwarte, biuletyny SN, źródłowe wydania komentarzy | wedle zbioru |

Katalogi publikatorów w `akty/` noszą pełne nazwy; skrót publikatora zostaje w nazwie
pliku, bo tam jest oznaczeniem wydawcy:

| Katalog | Nazwa pliku | Podział |
|---|---|---|
| `dziennik-ustaw/<rok>/` | `DzU_<rok>_<pozycja>.txt` | rocznik |
| `monitor-polski/<rok>/` | `MP_<rok>_<pozycja>.txt` | rocznik |
| `dzienniki-urzedowe-wojewodztw/<województwo>/<rok>/` | `DzUrzWoj-<województwo>_<rok>_<pozycja>.txt` | województwo, rocznik |
| `dziennik-urzedowy-unii-europejskiej/<rok>/` | `DzUrzUE_<rok>_<CELEX>.txt` | rocznik |
| `dzienniki-urzedowe-ministrow/<publikator>/<rok>/` | `DzUrzMin-<publikator>_<rok>_<pozycja>.txt` | publikator, rocznik |
| `dzienniki-urzedowe-urzedow-centralnych/<publikator>/<rok>/` | `DzUrzCentr-<publikator>_<rok>_<pozycja>.txt` | publikator, rocznik |
| `samorzady-zawodowe/<izba>/` | `SamorzadZaw-<izba>-<organ>_<rok>_<numer>.txt` | izba |

Przełożenie skrótu na nazwę katalogu stoi w jednym miejscu: `baza/nazwy_galezi.py`.

Instancje w `orzeczenia/`: `sad-najwyzszy`, `naczelny-sad-administracyjny`,
`wojewodzkie-sady-administracyjne`, `sady-apelacyjne`, `sady-okregowe`, `sady-rejonowe`,
`sady-powszechne-szczebel-nieustalony`, `trybunal-konstytucyjny`,
`trybunal-sprawiedliwosci-ue`, `europejski-trybunal-praw-czlowieka`,
`krajowa-izba-odwolawcza`, `inne-organy`.

## Czym to sprawdzić

| Pytanie | Polecenie |
|---|---|
| co i ile tu leży | `python-lex kontrola/drzewo_zrodel.py` → `ewidencja/DRZEWO.md` |
| czy nazwy i układ trzymają regułę | `python-lex kontrola/kontrola_skladu.py` |
| czy orzeczenia zgadzają się z bazą | `python-lex kontrola/pliki_orzeczen.py` |
| czy źródła są domknięte wobec wykazów wydawców | `python-lex kontrola/zamkniecie_zrodel.py` |

Opis stanu i tego, czego brakuje: `dokumentacja/ZRODLA-ZAMKNIECIE-I-UKLAD.md`.

## Plik orzeczenia bez treści

Część plików w `orzeczenia/` niesie metryczkę i tezę, a w sekcji `Treść:` stoi zdanie
„Treści nie ma u źródła — źródłem tej pozycji jest teza." Takich plików jest 452 689
i powstały 21.09.2026 z materiału tezowego: redakcja opisała tezą orzeczenie, którego
pełnego tekstu nikt nie pobrał. Plik jest w bibliotece, bo teza jest źródłem i ma prawo
stać pod swoją sygnaturą; brak treści jest w nim powiedziany wprost, więc nikt nie weźmie
go za pełne orzeczenie.

## Pliki bez sygnatury

Korpus starej bazy niesie orzeczenia, którym nikt nie zapisał sygnatury. Ich treść jest
pełna, więc stoją w swojej instancji i roczniku pod nazwą `bez-sygnatury_<data>_<odcisk>.txt`
— odcisk to osiem znaków skrótu treści, żeby nazwa była jednoznaczna. Krótkie tezy
redakcyjne bez sygnatury i bez uzasadnienia nie są orzeczeniem i leżą osobno,
w `pismiennictwo/tezy-bez-orzeczenia/<rok>/`.

Gdy ta sama sygnatura i data mają w źródłach dwie różne treści, druga dostaje odcisk
w nazwie (`<sygnatura>_<data>_<odcisk>.txt`). Nic się nie nadpisuje.

## Czego w bibliotece nie ma — stan zamknięcia 21.09.2026

Biblioteka jest zamknięta z brakami wypisanymi niżej. **Nie jest kompletna** i nikt nie
powinien jej za taką uznawać. Pobierania są wstrzymane decyzją Operatora; braki, których
nie dało się zamknąć w godzinę, zostały świadomie odpuszczone (decyzja z 21.09.2026).

| Zbiór | Brakuje | Dlaczego |
|---|---:|---|
| Dz. Urz. Woj. mazowieckiego | 88 269 pozycji | całe roczniki 2009, 2010 i 2011 bez plików, 2012–2014, 2016 i 2023 częściowo; pobrania nie podjęto — czterech tygodni nie da się nadrobić w godzinę |
| Interpretacje podatkowe 2022–2025 | 71 676 pozycji | wykaz wydawcy był, treści nie pobrano; 71 tys. dokumentów to ~20 na sekundę bez przerwy — nieosiągalne w godzinę |
| Dzienniki wojewódzkie, osiem pozostałych | 334 pozycje | pojedyncze pozycje, z tego 287 wydawca oddaje jako 404, 72 z pustym PDF-em |
| Dzienniki urzędowe ministrów i urzędów | do 1 242 pozycji | część niedostępna u wydawcy, dwa serwery nieosiągalne |
| Prawo UE | 7 300 sygnatur | CELLAR ma je wyłącznie w innych językach, po polsku nie istnieją |
| Dziennik Ustaw i Monitor Polski | 3 pozycje | wydawca nie ma tekstu w żadnej postaci |
| Orzeczenia | 492 pozycje wobec wykazu, 1 900 bez treści | treści nie ma u źródła; 17 761 spraw seryjnych niesie treść orzeczenia głównego |
| Akty samorządów zawodowych, część aktów nadzoru | nie do stwierdzenia | wykazy wydawców nie zachowały się, więc kompletności nie da się zmierzyć |

Wykazy wydawców, po których to policzono, skasowano 21.09.2026 — były zdjęciem katalogu
wydawcy z dnia pobrania, więc do niczego poza tym pomiarem nie służyły. Ponowny pomiar
wymaga świeżego pobrania wykazów.
