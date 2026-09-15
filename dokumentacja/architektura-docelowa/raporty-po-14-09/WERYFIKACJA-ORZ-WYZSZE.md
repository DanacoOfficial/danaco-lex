---
name: WERYFIKACJA-ORZ-WYZSZE
description: Raport weryfikatora produktu gałęzi „orzecznictwo wyższe” z 14.09.2026 — wady W1–W7 z identyfikatorami
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: werdykt ZASTRZEŻENIA
---

# Weryfikacja produktu „orzecznictwo wyższe”

**Werdykt: ZASTRZEŻENIA.** Treść i metryka wierne źródłu w 100 % próby 438 losowych + 291 celowanych.
Wady w grupach brzegowych. Produkty: `zrodla/wyciag/naprawa/orzeczenia-wyzsze.jsonl` (2 489 457),
`interpretacje-podatkowe.jsonl` (198 116), `inny-rozbior.jsonl` (58 115), `nie-orzeczenia.jsonl` (132).
Kod: `weryfikacja/organy_wyzsze.py`, `etap1_wyzsze_skan.py`, `etap2_wyzsze_wykaz.py`. Pomiary weryfikatora:
`/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/weryfikacja-orz-wyzsze/`
(`pr_wynik.json`, `zgubione.json`, `cele_zrodlo.jsonl`, `c_pomiary.json`).

## W1 — 334 rekordy nie trafiły do żadnego pliku
SN 258, NSA 55, interpretacja 18, WSA 3. Etap 2 zapisuje rozstrzygnięcia „orzeczenie-sądu-powszechnego”
i „nierozstrzygnięte” tylko dla rekordów z katalogu `inny`. Przy pustym kodzie remis między polem `sad`
(SN/NSA) a pierwszą nazwą sądu w treści rozstrzyga treść — wygrywa sąd niższej instancji z uzasadnienia.
Przykłady: 205 zarządzeń SN (1254104 `IV KO 123/17`, 945124 `III KZ 93/11`), NSA 2166212 `III SA 1099/87`,
2572598 `SA/Ka 470/90`, WSA 2218588 `I SA/Ka 1624/03`, 2954593 `III SA 2851/03`, 16 dokumentów „Pigułka wiedzy”.
16 z 26 „bez organu” nie ma w żadnym pliku.

## W2 — ok. 3 307 NSA sprzed 2004 przypisanych do WSA
Katalog NSA, kod `SA/xx`, brak nazwy sądu w treści, reguła „kod-wbrew-polu”. 4 619 rekordów „WSA” sprzed 2004.
Ten sam katalog/kod/okres daje 5 097 rekordów z treścią wprost „Naczelny Sąd Administracyjny” (np. 2526735
`I SA/Po 796/96`), wskazań WSA < 22. Błędne: 2552137 `SA/Wr 66/94`, 2538362 `SA/Gd 1413/94`, 2511023 `SA/Rz 384/97`.
1 173 sygnatury w produkcie jednocześnie jako WSA i NSA (np. `IV SA 602/90`, `FPS 3/99`).

## W3 — sprawy sądów powszechnych jako organy wyższe (z katalogu `inny`)
Reguły „jeden-tor” i „tresc-wbrew-metryce” — wystarcza jedna wzmianka w uzasadnieniu. Sygnatura z numerem
wydziału i repertorium sądu powszechnego: TK 112/129, KIO 12/12, TSUE 10/10, WSA 5/5, SN do 48.
Potwierdzone: 2505655 `VIII U 1609/19`→TK, 2503623 `IV U 337/19`→TK, 2429168 `V Ca 3382/14`→KIO,
2646406 `XII Ga 731/14`→KIO, 2466880 `I C 1081/19`→TSUE, 2438787 `I C 759/15`→WSA, 2442764 `I C 3284/15`→SN,
2462900 `III K 305/18`→SN.

## W4 — 44 „interpretacje wyjęte z WSA/NSA” to wyroki i postanowienia
Metryka: wyrok/postanowienie, treść „Sentencja … w składzie”. Rozstrzelony zapis „W o j e w ó d z k i S ą d …”
nie daje organu z treści, blokada na cytat „Dyrektor Izby Skarbowej” nie działa. Przykłady: 2218435
`I SA/Gl 529/04`, 2382220 `I SA/Ka 2382/03`, 2528748 `SA/Bk 986/95`, 2540172 `III SA/Wa 1395/05`.

## W5 — pisma urzędowe i omówienia w złych plikach
W `interpretacje-podatkowe` 106 pism (87 odpowiedzi na interpelacje, 11 wytycznych MF, 7 odpowiedzi dla
senatorów, 1 informacja dla mediów). W `orzeczenia-wyzsze` 16 pism jako NSA/WSA/TK (3040667, 3040721, 3040731,
3040973 →TK, 3040679 →WSA) i 22 „Orzeczenia sądów” z serwisu MF — omówienia bez sygnatury i daty (np. 3040664),
błędnie jako czynność nierozstrzygająca. `nie-orzeczenia.jsonl` ma 2 interpelacje, nie 100; kategorie raportu
sumują się do 247 przy 132 wierszach. 6 pozycji uznanych za nie-orzeczenia to uzasadnienia na formularzu UK
(„WZÓR FORMULARZA UZASADNIENIA…”): 2501434 `II K 762/19`, 2513525 `IV Ka 872/19` i 4 kolejne.

## W6 — znaczniki
- 36 rekordów bez daty bez znacznika `brak-daty-w-metryce`: 23 SN z `korpus-md` (901246–901268), 13 z katalogu interpretacji.
- KIO: `sygnatura-rozna-od-naglowka` (729) to głównie zapis `KIO/ 636 /10` wobec `KIO 636/10` (933708); prawdziwe uszkodzenie kodowania „Bartczak-śuraw” nieoznaczone.
- TSUE: `uszkodzone-kodowanie` 696 z 3 925 (18 %) — fałszywe trafienia, wzorzec w `wspolne.py` łapie litery bałtyckie (np. 2926960).
- 1 459 rekordów WSA z sygnaturą NSA w polu `sygnatura`, bez znacznika (367912: metryka `II OZ 816/07)`, nagłówek `II SA/Bd 528/07`).
- 156 interpretacji z `organ_ustalony` = SR/SO/WSA/NSA (np. 3043189).

## W7 — nieścisłości raportu naprawczego (TK)
Dziury w numeracji raz 4 782 (metryka), raz 5 032 (tekst); pomiar: 12 642 − 7 610 różnych numerów = 5 032.
„12 642 zarejestrowane wobec 10 374 posiadanych” zestawia rekordy ze sprawami — różnych numerów jest 7 610.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
