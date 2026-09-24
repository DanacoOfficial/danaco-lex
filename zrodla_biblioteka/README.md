# Biblioteka źródeł Danaco LEX

Tu leży **majątek źródłowy projektu**: treść dokumentów prawnych w plikach `.txt`.
Z tego katalogu da się zbudować bazę od zera. **Nic poza dokumentami `.txt` i tym opisem
tu nie stoi** — wykazy, metryki i wyniki biegów leżą poza projektem (`baza/miejsca.py`),
a surowiec starej bazy i paczki pobrań zdjęto 21.09.2026, gdy każdy ich dokument miał
już swój plik.

Stan na 21.09.2026 (`kontrola/drzewo_zrodel.py`):

| Gałąź | Plików `.txt` |
|---|---:|
| `akty` | 2 035 863 |
| `orzeczenia` | 2 874 008 |
| `interpretacje-podatkowe` | 488 268 |
| `pismiennictwo` | 45 729 |
| `komentarze` | 8 049 |
| `linie-orzecznicze` | 1 115 |
| `wzory-pism` | 95 |
| **razem** | **5 453 127** |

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
   metryczka orzeczenia — sygnaturę, sąd, rodzaj, datę i numer DanacoLex; metryczka
   interpretacji — `Organ:`, bo interpretację wydaje organ administracji skarbowej,
   a nie sąd. Gdy baza statusu nie zna, wiersza nie ma — statusu się nie zmyśla.
   Gdy metryczka powstała z samej nazwy pliku (bo baza tej pozycji nie zna), mówi to
   wprost wierszem `Metryczka: niepełna`. Wymóg dotyczy sześciu gałęzi dokumentów;
   `pismiennictwo` niesie zbiory o własnej postaci — „wedle zbioru".
5. **Nowelizacja to osobny plik**, bo jest osobną pozycją publikacyjną. Który akt zmienia
   i kiedy — stoi w metryczce aktu zmienianego (`Nowelizacje`, `Zmieniany przez`,
   `Tekst jednolity`) i zmieniającego.
6. **Tekst ujednolicony nie jest wydaniem.** Opracowania (np. teksty ujednolicone
   Kancelarii Sejmu) do biblioteki nie wchodzą — biblioteka niesie wydania publikatora.
7. **Pliku się nie nadpisuje.** Wadliwy schodzi do katalogu biegów poza projektem
   (`baza/miejsca.py`, podkatalog `zdjete/<data>-<powód>`), a na jego miejsce wchodzi nowy.

## Gałęzie

| Katalog | Co w nim leży | Nazwa pliku |
|---|---|---|
| `akty/<publikator>/<rok>/` | akty prawne wszystkich publikatorów | `<publikator>_<rok>_<pozycja>.txt` |
| `orzeczenia/<instancja>/<rok>/` | orzeczenia z uzasadnieniem, tezą i autotezą (sekcje `Teza:`, `Autoteza:`, `Treść:`) | `<sygnatura>_<data>_<DanacoLex>.txt` |
| `interpretacje-podatkowe/<rok>/` | interpretacje i pisma organów podatkowych | `<sygnatura>_<data>_<DanacoLex>.txt` |
| `komentarze/<akt>/` | komentarze rozebrane na artykuły | `art-<nr>_<autor>_<DanacoLex>.txt` |
| `linie-orzecznicze/<dziedzina>/` | linie orzecznicze redakcji | `<tytuł>_<DanacoLex>.txt` |
| `wzory-pism/<zbiór>/` | wzory pism procesowych | `<nr>_<tytuł>.txt` |
| `pismiennictwo/` | tezy, autotezy, piśmiennictwo otwarte, biuletyny SN, źródłowe wydania komentarzy | wedle zbioru |

Zbiory w `pismiennictwo/` (każdy ma własną postać, bo taki przyszedł od źródła):

| Zbiór | Plików | Co to jest |
|---|---:|---|
| `otwarte/` | 32 405 | pełne teksty z repozytoriów otwartych (bibliotekanauki, DOAJ, OAI), wyjęte z PDF-ów |
| `tezy/autotezy-gpu/`, `tezy/autotezy/` | 10 908 | zrzuty autotez policzonych na GPU i sprawdzonych ręcznie, po orzeczeniu |
| `komentarze-zrodlowe/` | 2 397 | źródłowe wydania komentarzy przed rozbiorem na artykuły |
| `biuletyny-sn/` | 17 | biuletyny Izb Sądu Najwyższego |
| `tezy-bez-orzeczenia/` | 1 | krótka teza redakcyjna bez sygnatury i bez uzasadnienia |
| `tezy/tezy-urzedowe/` | 1 | pismo urzędowe („pigułka wiedzy") bez sygnatury |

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
| co i ile tu leży | `python-lex kontrola/drzewo_zrodel.py` → `dokumentacja/DRZEWO-BIBLIOTEKI.md` |
| czy nazwy i układ aktów trzymają regułę | `python-lex kontrola/kontrola_skladu.py` |
| czy każdy plik ma metryczkę i znacznik treści | `python-lex kontrola/umowa_biblioteki.py` |
| czy orzeczenia zgadzają się z bazą | `python-lex kontrola/pliki_orzeczen.py` |
| czy treść aktu w pliku zgadza się z treścią w bazie | `python-lex kontrola/rozjazd_sklad_baza.py` (drugi argument — próba) |
| czy akty oznaczają jednostki w treści | `python-lex kontrola/akty_bez_oznaczen.py` |
| czy poza biblioteką nie leży materiał źródłowy | `python-lex kontrola/straznik_zrodel.py` |
| czy orzeczenie stoi w gałęzi swojej instancji | `python-lex kontrola/rozjazd_organu.py` |
| czy liczby plików, wierszy bazy i rejestru zgadzają się co do gałęzi | `python-lex kontrola/zgodnosc_galezi.py` |
| czy pod nazwą stoi ten dokument, czy treść jest czytelna, które pliki powtarzają treść | `python-lex kontrola/tozsamosc_plikow.py` |
| jaki udział wyrazów w treści to wyrazy słownikowe (tekst z rozpoznania skanu) | `python-lex kontrola/slownikowosc_tresci.py` |

Opis stanu i tego, czego brakuje: `dokumentacja/ZRODLA-ZAMKNIECIE-I-UKLAD.md`.

## Plik orzeczenia bez treści

Sekcja `Treść:` nigdy nie jest pusta — gdy treści nie ma, plik mówi to zdaniem, i to
zdaniem prawdziwym co do tego, co jednak wiadomo:

| Zdanie w sekcji `Treść:` | Kiedy | Ile |
|---|---|---:|
| „Treści nie ma u źródła — źródłem tej pozycji jest teza." | plik niesie tezę, pełnego tekstu nikt nie pobrał | 452 689 |
| „Treści nie ma u źródła — baza zna tę pozycję wyłącznie z metryczki." | nie ma ani treści, ani tezy: znana jest sygnatura, sąd i data | 1 137 |
| „Treści nie ma u źródła — źródło podało tę pozycję wyłącznie jako obrazy stron przekładu ukraińskiego, bez tekstu." | orzeczenie ETPCz, które HUDOC dał tylko jako skany przekładu (naprawa 158); obrazy leżą w katalogu zdjętych | 2 |

Pliki tezowe powstały 21.09.2026 z materiału tezowego: redakcja opisała tezą orzeczenie,
którego pełnego tekstu nikt nie pobrał. Plik jest w bibliotece, bo **teza jest źródłem**
i ma prawo stać pod swoją sygnaturą; brak treści jest w nim powiedziany wprost, więc nikt
nie weźmie go za pełne orzeczenie.

## Pliki bez sygnatury

Korpus starej bazy niesie dokumenty, którym nikt nie zapisał sygnatury. Ich treść jest
pełna, więc stoją w swojej gałęzi i roczniku pod nazwą `bez-sygnatury_<data>_<odcisk>.txt`
— odcisk to osiem znaków skrótu treści, żeby nazwa była jednoznaczna. Po rozdzieleniu
21.09.2026 jest ich 111 865 w `interpretacje-podatkowe/` (pisma organów skarbowych,
rozpoznane po treści) i 710 w `orzeczenia/`. Krótkie tezy
redakcyjne bez sygnatury i bez uzasadnienia nie są orzeczeniem i leżą osobno,
w `pismiennictwo/tezy-bez-orzeczenia/<rok>/`.

Gdy ta sama sygnatura i data mają w źródłach dwie różne treści, druga dostaje **odcisk
treści** w nazwie (`<sygnatura>_<data>_<odcisk>.txt`). Nic się nie nadpisuje. Licznika
(`…-2.txt`) nie używamy: nie mówi nic o dokumencie i wyczerpuje się przy setkach pozycji —
dawne nazwy z licznikiem przemianowała naprawa 138.

Odcisk złożony wyłącznie z cyfr dostaje znacznik `odc-`
(`<sygnatura>_<data>_odc-90267158.txt`), bo bez niego nazwa udawałaby numer DanacoLex —
a numer w nazwie znaczy „baza zna tę pozycję" i nie wolno go zmyślać (naprawa 140).

## Dokument w języku obcym — przekład maszynowy obok oryginału

Orzeczenie ETPCz albo TSUE bez polskiej wersji, akt UE, którego po polsku nie ogłoszono, umowa
międzynarodowa ogłoszona w oryginale — niesie przekład na polski. Przekład jest maszynowy
i nieurzędowy i mówi to metryczka; oryginał zostaje w pliku bez zmian, pod przekładem:

```
Język oryginału: angielski
Tłumaczenie: maszynowe, nieurzędowe (speakleash/Bielik-11B-v2.3-Instruct, 24.09.2026)

Treść:
<przekład>

Treść oryginalna (angielski):
<oryginał>
```

- **Wiąże oryginał.** Przekład służy wyszukiwaniu i czytaniu; cytuje się oryginał.
- **Przekład przeszedł sprawdzian bez udziału modelu** (`baza/tlumaczenie/wstaw_tlumaczenia.py`):
  długość wobec oryginału, liczby oryginału obecne w przekładzie, brak wtrąceń innych pism
  i nieprzetłumaczonych akapitów, stałe formuły orzeczeń ETPCz. Dokument, który sprawdzianu nie
  przeszedł, przekładu nie dostał — leży dalej w oryginale.
- **Dokument z przekładem urzędowym** (np. Ministerstwa Sprawiedliwości w sekcji
  `Treść z kanału etpcz-hudoc:`) przekładu maszynowego nie dostaje.
- Budowa bazy bierze do wyszukiwania część pod `Treść:`, a część pod `Treść oryginalna (…):`
  trzyma jako tekst źródłowy.

**Piśmiennictwo otwarte po angielsku** (`pismiennictwo/otwarte/`, 9 587 artykułów) przekładu treści
nie ma — decyzja Operatora z 24.09.2026. Plik zaczyna się od tytułu oryginalnego i jego przekładu
(`Tytuł:`, `Tytuł po polsku:`), a treść stoi dalej w oryginale.

## Ile pozycji baza już zna

Numer DanacoLex w nazwie pliku znaczy, że pozycja stoi w bazie. Reszta to materiał
dociągnięty po ostatnim wczytaniu — wejdzie przy budowie bazy od nowa.

| Gałąź | Z numerem DanacoLex | Bez numeru |
|---|---:|---:|
| `orzeczenia` | 2 529 904 | 344 910 |
| `interpretacje-podatkowe` | 193 024 | 295 249 |

## Wady zmierzone 21.09.2026

Rozdział „Czego w bibliotece nie ma" mówi o pozycjach, których brakuje. Tu stoją wady
**plików, które są** — zmierzone, nie oszacowane, każda z poleceniem, które ją przelicza.

Umowa z rozdziału „Zasady" jest sprawdzona plik po pliku: na 5 453 127 plików trzyma ją
**każdy poza jednym** (`kontrola/umowa_biblioteki.py`, 21.09.2026 w nocy). Tym jednym jest
zrzut autotezy o długości 199 bajtów — o jeden bajt krótszy od progu, z pełną treścią tezy.
Dwa pliki zerowej długości w `pismiennictwo/tezy/tezy-urzedowe` zdjęto, a 811 kopii
stojących pod nazwą z licznikiem — po sprawdzeniu, że są kopią co do bajtu (naprawy 138, 139).

| Wada | Ile | Czym zmierzone | Co z tym |
|---|---:|---|---|
| akt, który musi mieć jednostki (ustawa, rozporządzenie, dekret), a w treści ich nie oznacza | 6 727 z 90 746 | `kontrola/akty_bez_oznaczen.py` | treść jest pełna, numerów artykułów nie ma — plik powstał ze zrzutu strony wydawcy; do naprawy pobraniem tekstu ogłoszonego z ISAP |
| z tego takie, w których podział zapisany jest tylko w drzewie nawigacji strony (`var tree = [ … ]` na końcu pliku) | 3 520 | ta sama kontrola | drzewa **nie kasujemy** — to jedyny ślad numeracji; naprawa 133 zdjęła sam napis przycisku, drzewo zostało |
| plik aktu z treścią krótszą niż 200 znaków | 0 | `kontrola/kontrola_skladu.py` | było 14 (dzienniki wojewódzkie, u wydawcy nie ma więcej); po dołożeniu metryczki kontrola przechodzi czysto, a krótka treść jest widoczna w samym pliku |
| plik orzeczenia w bibliotece, którego baza nie zna | 10 | `kontrola/pliki_orzeczen.py` | do rozstrzygnięcia przy budowie bazy od nowa |
| orzeczenie, którego metryczka nazywa inną instancję niż gałąź, w której stoi | 20 960 | `kontrola/rozjazd_organu.py` | **nie przenosimy**: myli się metryczka, nie katalog — kolumna `organ` bazy zastanej jest tam błędna (III Ca 1713/19, sygnatura Sądu Okręgowego, ma w metryczce Trybunał Konstytucyjny). Przy budowie bazy od nowa instancję rozstrzyga kod repertorium z sygnatury |
| orzeczenie bez rozstrzygniętego szczebla sądu (`sady-powszechne-szczebel-nieustalony`) | 23 730 | `find` po gałęzi | metryczka mówi tylko „Sąd powszechny"; szczebla nie zgadujemy |
| akt, w którym treść pliku różni się od treści w bazie | 31 886 z 164 423 | `kontrola/rozjazd_sklad_baza.py` | **co do jednego** te same pliki, z których naprawa 133 zdjęła napis „Pokaż całość" — zbiory pokrywają się bez reszty. Poza nimi 132 535 aktów zgadza się bajt w bajt, jeden różni się tylko białymi znakami. Biblioteka jest źródłem, baza idzie do zbudowania od nowa |
| interpretacja, której `Sygnatura:` jest sygnaturą sądu administracyjnego (III SA/Gl 994/18) | 2 137 | `fd -I -t f '_(SA\|FSK\|GSK\|OSK)_' zrodla_biblioteka/interpretacje-podatkowe` | treść to interpretacja (sprawdzone), więc plik stoi w swojej gałęzi; sygnaturę pomyliła baza zastana — sądowej sprawy o tę interpretację. Prawdziwej sygnatury nie da się odtworzyć z materiału, który mamy |
| wiersz bazy z wadliwym adresem ELI (`MP/2000/0220469` — siedem cyfr pozycji z zerami wiodącymi) | 1 | `kontrola/rozjazd_sklad_baza.py` | pliku nie ma i mieć nie może; wiersz do rozstrzygnięcia przy budowie bazy od nowa |
| akt, który jest w bibliotece, a którego baza nie zna | 1 079 | `kontrola/zgodnosc_galezi.py` | 4 w Dz.U./M.P., 1 069 w prawie miejscowym, 6 w resortowych; to pozycje dociągnięte po ostatnim wczytaniu — wejdą przy budowie bazy od nowa |

Pisma organów podatkowych, które biegi 126 i 131 wstawiły do gałęzi orzeczeń (interpretacje
indywidualne, wiążące informacje stawkowe i akcyzowe, wyjaśnienia Ministerstwa Finansów),
przeniesiono 21.09.2026 do `interpretacje-podatkowe/<rok>/` — 297 686 plików (naprawa 132)
i dalsze 105 pism Szefa KAS oraz izb administracji skarbowej, potwierdzonych treścią
(naprawa 134). Interpretacja nie jest orzeczeniem sądu i w gałęzi orzeczeń stać nie może.
98 plików z nazwą organu podatkowego, których treść tego nie potwierdza, zostało w gałęzi
orzeczeń — nie przenosimy na podstawie samej nazwy.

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
