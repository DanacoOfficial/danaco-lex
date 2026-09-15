Praca zakończona. Raport:

## Co zrobione

Skan strumieniowy całej gałęzi: **2 744 682 pozycje** (SN, NSA, WSA, TK, TSUE, KIO, interpretacja, inny), 261 plików, 7,2 GB skompresowanego materiału, jeden przebieg, pełna treść nigdy nie opuszcza procesu roboczego. Zero uszkodzonych wierszy JSON.

**Produkt** w `/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/`:
- `orzeczenia-wyzsze.jsonl` — 2 489 457 wierszy, 2,0 GB
- `interpretacje-podatkowe.jsonl` — 198 116 wierszy, 169 MB
- `inny-rozbior.jsonl` — 58 115 wierszy (pełny rozbiór worka „inny")
- `nie-orzeczenia.jsonl` — 132 wiersze
- `METRYKA-orz-wyzsze.json` — 23 sekcje, z dopiętymi pomiarami części wspólnej i ciągłości numeracji

Kod: `weryfikacja/organy_wyzsze.py`, `etap1_wyzsze_skan.py`, `etap2_wyzsze_wykaz.py`, `etap3_czesc_wspolna_tsue.py`, `etap4_ciaglosc_numeracji.py`, `etap5_czesc_wspolna_sn.py`, `etap6_metryka_zbiorcza.py`.

## 1. Kategoria „inny" (58 115) — rozebrana

Trzy tory rozpoznania: kod repertorium, pole `sad`, komparycja w treści. Wynik:

| przypisanie | pozycji |
|---|---|
| sądy powszechne (SO 22 307, SR 20 506, SA 11 055, bez instancji 2 765) | **56 633** |
| Sąd Najwyższy (RN, ARN, AZP, PRN — rewizje nadzwyczajne 1988–2003) | **1 295** |
| TK 129, NSA 13, KIO 12, TSUE 10, WSA 5 | 169 |
| nie jest orzeczeniem | 6 |
| nierozstrzygnięte | **10** |

To nie była kategoria — to worek po nieudanym imporcie. 97,5 % to zwykłe orzeczenia sądów powszechnych z polem `sad` ustawionym na dosłowny napis „Sąd powszechny" (56 820 pozycji). **Nie przenoszę ich** — należą do gałęzi sądów powszechnych, są wskazane w `inny-rozbior.jsonl` do decyzji Operatora. 768 pozycji ma w polu `sad` wpisany skład orzekający zamiast nazwy sądu (ślad przesunięcia kolumn przy imporcie).

## 2. Interpretacje i inne nie-orzeczenia

Wydzielone **198 116** pozycji: 184 652 interpretacje indywidualne, 11 389 wiążących informacji stawkowych, 533 akcyzowe, 61 interpretacji ogólnych, reszta rozpoznana po sygnaturze wnioskowej i nagłówku.

**Poza nimi w zbiorze orzeczeń siedziało jeszcze:**
- 44 interpretacje w katalogach WSA (40), NSA (2) i inny (2) — wyjęte
- 132 pisma urzędowe: odpowiedzi na interpelacje poselskie (100), broszury informacyjne (70 — częściowo w katalogu interpretacji), informacje o opiniach zabezpieczających (40), wytyczne resortu (18), odpowiedzi dla senatorów (9) — plik `nie-orzeczenia.jsonl`
- **6 021 czynności sądu nierozstrzygających sprawy**: zarządzenia przewodniczącego (5 840) i wyciągi z protokołu SN (159). Zostają w wykazie z jawnym znacznikiem `czynnosc-sadu-nierozstrzygajaca-sprawy` — decyzja o ich losie należy do Operatora.

## 3. Część wspólna ze świeżymi kanałami

**SN** (zdjęcie stanu 2026-09-14 16:44, pobieranie trwa, 10 plików): kanał niesie 11 328 sygnatur, **10 830 (95,6 %) już mamy**, nowych 498 — wszystkie z 2026 r. Baza pokrywa 2024 i 2025 w całości.

**TSUE** (12 952 pliki pobrane z 43 538 zapowiedzianych): baza ma 4 116 sygnatur spraw, kanał zapowiada 30 749 spraw orzeczniczych. Część wspólna **3 798 (92,3 % naszego zbioru)**. Kanał wniesie **26 951 spraw, których nie mamy**. Odwrotnie: **318 sygnatur z naszej bazy nie występuje w zapowiedzianym wykazie CELEX** — kanał w obecnej konfiguracji ich nie zastąpi.

## 4. Daty i sygnatury — na całości, nie na próbie

Zarzut sprawdzony na **2 744 682 pozycjach** (272-krotność żądanej próby 10 000).

| organ | pozycji | data zgodna | data różna | niepotwierdzalna |
|---|---|---|---|---|
| WSA | 1 802 498 | 1 521 708 | **262 158 (14,5 %)** | 18 632 |
| NSA | 445 968 | 329 414 | **98 239 (22,0 %)** | 18 315 |
| SN | 203 454 | 171 302 | 1 487 (0,7 %) | 30 665 |
| TK | 10 374 | 10 192 | 13 | 169 |
| KIO | 22 094 | 21 861 | 57 | 176 |
| TSUE | 3 925 | 3 494 | 2 | 429 |

Rozbieżność dat jest **wyłącznie problemem sądów administracyjnych** i pochodzi z kanału `archiwum-danaco`: nagłówek zrzutu podaje jedną datę, metryka bazy inną. Z 362 945 rozbieżności **106 526 to inny rok** — te pozycje leżą w złym roczniku. Przykład: `VI SA/Wa 2259/11`, metryka 2015-12-31, nagłówek dokumentu 2012-03-06. 1 424 pozycje WSA mają datę 31 grudnia, 124 — 1 stycznia; to wypełniacze, nie daty.

Sygnatury: rozbieżnych **5 406** (0,2 %). Za to **1 509 015 pozycji (55 %) nie da się sprawdzić** — zrzuty ze źródła `standardyprawa` zaczynają się od „Sentencja", bez nagłówka z własną sygnaturą. To nie wada danych, tylko granica weryfikowalności; oznaczona osobno, nie zmieszana z błędami.

**Powtórzenia** — miara szeroka (sama sygnatura) i wąska (sygnatura + data + rodzaj):

| organ | rekordów | różnych sygnatur | ponad pierwszy: sygnatura / trójka | w tym między źródłami |
|---|---|---|---|---|
| WSA | 1 802 498 | 1 082 855 | 719 614 / **184 493** | 159 597 |
| NSA | 445 968 | 288 449 | 157 036 / **54 497** | 53 091 |
| SN | 203 454 | 184 963 | 18 490 / 209 | 0 |

**1 165 821 pozycji ma sygnaturę występującą w dwóch kanałach pobrania naraz** (`archiwum-danaco` + `standardyprawa`). Suma kontrolna treści tego nie łapie — zrzuty różnią się nagłówkiem i łamaniem wierszy. Prawdziwa liczba duplikatów w WSA i NSA leży między 239 tys. a 877 tys.

Treść: 130 067 kadłubków poniżej 500 znaków (z tego 105 939 w WSA, 21 410 w SN), 2 460 pustych, 718 uszkodzonych kodowaniem.

## 5. TK — gdzie jest dziura

Pobieranie z IPO nie istnieje na dysku (`pozyskiwanie/tk` jest pusty), więc braku nie da się policzyć przez porównanie. Policzyłem go z ciągłości numeracji sygnatur, co daje wynik niezależny od kanału.

Suma najwyższych numerów w parach (repertorium, rocznik) = **12 642 sprawy zarejestrowane**, posiadamy 10 374. **Dziur w ciągach: 4 782**, z tego Ts 2 898, SK 769, P 361, K 317, Tw 180.

Załamanie jest ostre i datowane: do 2014 r. mamy 340–556 pozycji rocznie, od 2015 — 25–176. W latach 2015–2025 posiadamy **868 pozycji**, a własna numeracja dowodzi co najmniej **3 874 spraw** w tym okresie. Licząc datą orzeczenia, lata **2016–2023 to łącznie 365 pozycji** na osiem lat. Wznowienie nastąpiło dopiero przy zaciągu ze źródła `tk` (907 pozycji, 2024–2026).

Do zapowiadanych ~25 500 brakuje ~15 100 i tej liczby **nie potwierdzam** — mój pomiar udowadnia 5 032 braki, reszta leży poza zasięgiem miary, bo najwyższy posiadany numer sam jest zaniżony (Ts 2020: mamy do 169, w sąsiednich latach ciąg sięga 288–324).

## Nierozstrzygnięte i dlaczego

- **26 pozycji bez organu** — kod repertorium wieloznaczny (K, U, P, W, S) i treść nie nazywa sądu. Powód wpisany w `powod_braku`, żadnej cichej pustki.
- **14 765 pozycji ze sporem organu** (`organ-sporny`) — tory rozpoznania się kłócą, rozstrzyga większość, ale spór zostaje oznaczony. Największa grupa: 5 097 pozycji w katalogu NSA z kodem WSA i 3 307 takich samych bez potwierdzenia w treści; to prawdopodobnie orzeczenia WSA złożone w katalogu NSA, ale bez kanału źródłowego nie przesądzam.
- **Brak TK z kanału IPO** — nic do porównania na dysku.
- **Część wspólna SN i TSUE** policzona na zdjęciach stanu z trwających pobierań (znaczniki czasu w metryce); po zakończeniu pobrań `etap3` i `etap5` trzeba puścić ponownie — liczby się zmienią, reguły nie.
- **318 sygnatur TSUE spoza zapowiedzianego wykazu CELEX** — albo wykaz kanału jest niepełny, albo te sygnatury w bazie są błędne; rozstrzygnięcie wymaga sięgnięcia do kanału, czego nie robię.

Uwaga proceduralna: `weryfikacja/wspolne.py` był w trakcie mojej pracy zmieniany przez gałąź sądów powszechnych (odczyt daty i sygnatury zyskał trzeci element wyniku i drabinę dowodów). Skan przyjmuje obie postacie, żeby zmiana w module nie przerwała wielogodzinnego przebiegu — pomiar dat i sygnatur po obu gałęziach liczony jest tymi samymi regułami.
