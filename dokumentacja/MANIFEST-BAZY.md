# MANIFEST BAZY — Danaco LEX

**Data:** 2026-09-15 03:45 (trzecia korekta; pierwotnie 2026-09-14) · **Zakres:** sześć komponentów źródłowych **i zbudowana z nich baza**.

> **Stan zmienił się 15.09.2026: baza wyszukiwawcza już stoi.** PostgreSQL 18
> z sześcioma schematami, wektory w Qdrancie i usługa zapytań na
> `127.0.0.1:8713` — opis i polecenia w [PUBLIKACJA.md](PUBLIKACJA.md),
> wynik kontroli w [WALIDACJA-BAZY.md](WALIDACJA-BAZY.md). Rozdziały poniżej
> opisują **materiał źródłowy**, z którego ta baza powstała; rozdz. „Co stoi
> w bazie" podaje, ile z tego materiału jest już wczytane.
>
> Wszystkie liczby źródeł policzone strumieniowo (`wc -l`, `zstdcat | wc -l`)
> w dniu sporządzenia — nie przepisane z metryk. Każda kanoniczna ścieżka
> poniżej istnieje na dysku; `katalogowanie/buduj_baze.py` przerywa budowę
> z błędem, gdy któregoś pliku brak.
>
> **Pozyskiwanie zamknięte (decyzja 42).** Horyzont kompletności każdego
> źródła to **15.09.2026**; stany „dopływa" z poprzedniej redakcji należy
> czytać jako „zamknięty na stanie 15.09.2026".

## Komponenty

| # | Komponent | Kanoniczny plik | Rekordów | Naprawy naniesione | Stan | Uwagi |
|---|---|---|---:|---|---|---|
| 1 | Akty prawne (z tekstem) | `zrodla/01-akty-prawne/wykaz/akty-wykaz.jsonl` (v1, 14.09 16:22) | 155 039 | akty-tekst-v2 (N8: 1 419 aktów zmieniających, N9: zaślepki/bez-liter) — w osobnym katalogu `01-akty-prawne/wykaz/akty-tekst-v2/`, NIE wczytane do wykazu | zamknięty 15.09.2026 | Wykaz kompletny. **Korekty tekstu O dla 13 946 aktów NIE są wczytane** — plik korekt nie istnieje. `01-akty-prawne/wykaz/akty-tresc.jsonl` (164 572 pozycji join, 14.09 16:49) jest **starszy** niż `01-akty-prawne/wykaz/akty-tekst-v2/` (21:42) i `mapa-zastapien.jsonl` (1 112) → join do przeliczenia. Treść z `eli-O-tekst/{DU,MP}`, OCR z `eli-O-ocr`/`eli-O-ocr-strony` (jeszcze dopisywany). W sprawdzonym zbiorze obowiązujących: 1 433 z 1 435 mają tekst. |
| 2 | Przepisy (jednostki + oś czasu) | `zrodla/02-przepisy/artykuly/artykuly.000{1..5}.jsonl.zst` | 982 284 | N7: oś czasu — pozorne zmiany brzmień scalone (2 673), rozszczepienia indeksu górnego, jednostki nierozstrzygalne (962) | zamknięty 15.09.2026 | Jednostki bieżące (982 284) + historyczne (370 964) kompletne z bazy zastanej. Oś czasu (N7) = 195 948 wierszy, ale tylko dla 287 aktów / 47 016 jednostek. Nowa segmentacja N6 (`02-przepisy/przepisy-v2/pilotaz-200`) wciąż w pilotażu 200 aktów. Oś czasu `02-przepisy/N7-v1/przepisy-daty-v1.jsonl` (195 948 wierszy) = część komponentu, nie sumowana. |
| 3 | Orzeczenia (wykaz v4) | `zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl` | 2 871 304 | N4-v1 (powszechne, 533 085 rek.); N14-v1 (rocznik + deduplikacja WSA/NSA, 472 718 przepięć); N15-v1 (organy: WSA/NSA/SN/KKO, kodowanie); N12 (nowy materiał: Portal, SN P2, KIO, Eureka poza wykazem) | zamknięty 15.09.2026 | `wc -l` z 15.09 00:18 (plik z 00:17, bieg N12 → v4 prowadzi osobny agent; liczbę potwierdzić po zakończeniu). v3 (2 554 847, nadpisany 14.09 22:54) **nie zawierał** nowego materiału N12 — stąd różnica względem 3 002 038 z biegu N12 z 22:44; awaryjnie `buduj_baze.py` cofa się do v3 z ostrzeżeniem. |
| 4 | Tezy | `zrodla/04-tezy/tezy-zebrane.jsonl` (odtworzony 14.09 23:56) | 1 107 478 | bramka pokrycia cytatem zdjęta (odrzuty: `04-tezy/tezy-odrzucone.jsonl`, 33 840) | kompletny | **8 przepięć z `03-orzecznictwo/naprawy/N14-v1/przepiecia-tezy.jsonl` (16 wierszy w pliku) nanosi osobny agent** — jeszcze nie naniesione. Autotezy AI (89 360, `pismiennictwo/autotezy_ai`) to osobny zbiór; bieg 5xxx/9xxx poprawiony, stary 0xxx z wadą gałęzi. +33 840 przywróconych po bramce cytatu (reguła 30  flaga  pewność niska); część: autotezy z podów `04-tezy/autotezy-komplet-20260915.jsonl` 46 967  z czego 1 229 wstrzymanych (błąd gałęzi  decyzja 35). |
| 5 | Linie orzecznicze | `zrodla/05-linie-orzecznicze/jednostki/linie.0001.jsonl.zst` | 1 115 | — | kompletny | + `linia_orzeczenia.0001.jsonl.zst` = 9 723 powiązań linia→orzeczenie. Teksty czytelne: `zrodla/05-linie-orzecznicze/teksty-md/*.md` = 1 116 plików. |
| 6 | Komentarze | `zrodla/06-komentarze/jednostki/komentarze.0001.jsonl.zst` + `zrodla/06-komentarze/jednostki/komentarze-zakup-2026.jsonl.zst` | 8 049 | — | kompletny | Pliki źródłowe: `zrodla/komentarze/` = 4 619 plików / 154,2 MB. Publikacji policzonych z pliku = 46 (zlecenie podawało 47 — rozbieżność 1). 3 378 = tylko stara baza; zakupione pełne księgi (14 epub + 110 pdf w `zrodla/komentarze/`) w segmentacji → `komentarze-zakup-2026.jsonl.zst`. Zakup 2026: +4 671 jednostek posegmentowanych per artykuł. |

Skreślone (pliki nie istnieją, nigdy nie powstały): `akty-wykaz-v2.jsonl`, `naprawa/tezy-zebrane-v2.jsonl`.

## REGUŁY BUDOWY (poprawiać w budowie, nie w źródłach)

| Reguła | Ustalenie | Co robi budowa |
|---|---|---|
| S3 — klucz obcy powiązań | Klucze obce w powiązaniach (`03-orzecznictwo/naprawy/N14-v1/powiazania-v2/`) i w grafie cytowań (`03-orzecznictwo/graf-cytowan/`) to **STARE `id`** z bazy zastanej, nie `danaco_id`. **Rozstrzygnięte 15.09.2026: mapa istnieje** — `zrodla/03-orzecznictwo/mapa-id-danaco.tsv`, 3 181 383 pary, 0 powołań bez odwzorowania. | Budować mapę `id → danaco_id` skryptem `katalogowanie/mapa_id_danaco.py` → `zrodla/03-orzecznictwo/mapa-id-danaco.tsv`. **Uwaga 15.09 00:18:** wykaz v3 nie ma pola `id` w żadnym z 2 554 847 wierszy (0 par) — stare `id` jest tylko w plikach źródłowych `zrodla/03-orzecznictwo/korpus/*/*.jsonl.zst` i w `katalogowanie/dedup-WSA-NSA/wynik/mapa-przepiec.jsonl` (472 718 par usunięty/ocalały, oba klucze). Mapa zbudowana z plików korpusu i z `mapa-przepiec.jsonl`; złączenia rozdz. 8–9 idą przez nią. |
| S5 — klauzule | `klauzula_orzeczenia` v1 błędne w 100 % (`90-poza-baza/weryfikacja-S3-S5/S5-klauzule-wady.jsonl`). **15.09.2026 powstała v2** — `90-poza-baza/klauzule/klauzula_orzeczenia-v2.jsonl`, 7 463 klauzule, 1 693 z odzyskanym wyrokiem (22,7 %). | v1 **WYKLUCZYĆ** z budowy. v2 zostaje poza sześcioma komponentami — do wprowadzenia osobnym zleceniem; 4 126 sygnatur bez wyroku wymaga wniosku do SOKiK (decyzja Operatora). |
| S4 — eli-T | `eli-T` zawiera 1 121 orzeczeń TK + 380 plików starej konwencji. | Filtr przy komponencie aktów: pozycje TK i starej konwencji nie wchodzą do aktów. |
| Interpretacje | Interpretacje Eureka (podatkowe) nie są orzeczeniami. | Poza wykazem orzeczeń; pliki zostają poza bazą (patrz niżej). |

## Zostawić poza bazą, nie kasować

| Ścieżka | Powód |
|---|---|
| `zrodla/90-poza-baza/interpretacje/interpretacje-podatkowe-wykaz.jsonl` (174M) | interpretacje — poza 6 komponentami |
| `zrodla/90-poza-baza/interpretacje/interpretacje-podatkowe.jsonl` (168M) | interpretacje — poza 6 komponentami |
| `zrodla/03-orzecznictwo/naprawy/mapa-przepiec-duplikaty-WSA-NSA.jsonl` (236M) | mapa deduplikacji — potrzebna do złączeń (S3) |
| `zrodla/04-tezy/tezy-odrzucone.jsonl` (33 840 tez) | odrzuty po zdjęciu bramki — do przeglądu |

## DO UPRZĄTNIĘCIA

**WYKONANE 15.09 00:12** — kosz pusty, dysk 418 GB wolne (`df` 00:18: 416G).
Usunięto: `orzeczenia-wykaz.jsonl` (v1) i `orzeczenia-wykaz-v2.jsonl`, `naprawa/orzeczenia-wyzsze.jsonl`,
`naprawa/orz-wyzsze-v2/`, `graf-cytowan-v2/`, `autotezy-paczki/`, `naprawa/kolejka-tez-do-przegladu.jsonl`,
stara baza, `lex.db`.

Stwierdzono też brak na dysku (00:18) pozycji z pierwotnej listy: `naprawa/orzeczenia-powszechne.jsonl`,
`naprawa/korekty-dat-WSA-NSA.jsonl`, `naprawa/akty-wersje.jsonl`, `naprawa/przepisy-daty*.jsonl` (4 pliki),
`90-poza-baza/weryfikacja-S3-S5/robocze/`, `naprawa/{inny-rozbior,korekty-dat-pozostale,korekty-portal-tresc,tezy-przywrocone-po-zdjeciu-bramki,duplikaty-pozostale-kandydaci-usuniecia}.jsonl`.
Katalog `naprawa/` waży teraz **3,1 GB** (było 12 GB).

Pozostałe pozycje pośrednie (do decyzji Operatora, `zrodla/` nietknięte poza powyższym):

| Ścieżka | Rozmiar | Powód |
|---|---:|---|
| `03-orzecznictwo/naprawy/N4-v1/` | 669M | produkt N4 (`orzeczenia-powszechne-v1.jsonl`) wchłonięty do wykazu |
| `03-orzecznictwo/naprawy/N14-v1/` | 329M | `powiazania-v2/` (216M) potrzebne do S3; `przepiecia-tezy.jsonl` do naniesienia; reszta pośrednia |
| `02-przepisy/N7-v1/` | 249M | produkt N7 — zostawić do włączenia osi do kanonicznego przepisy; wejścia pośrednie do uprzątnięcia |
| `01-akty-prawne/wykaz/akty-tresc.jsonl` | 152M | join tekstu aktów — do przeliczenia (starszy niż akty-tekst-v2) |
| `90-poza-baza/weryfikacja-S3-S5/` | 151M | raport kontroli S3-S5 — do zwinięcia po zamknięciu wad |
| `03-orzecznictwo/naprawy/N15-v1/robocze/` | 108M | robocze N15 (produkty wchłonięte do wykazu) |

## Co przybyło 15.09.2026

Materiał, którego poprzednia redakcja manifestu jeszcze nie znała. Liczby
policzone na plikach w dniu dopisania.

| Co | Gdzie | Liczba | Uwaga |
|---|---|---:|---|
| Komentarze — **komplet dwóch plików** | `06-komentarze/jednostki/komentarze.0001.jsonl.zst` + `komentarze-zakup-2026.jsonl.zst` | **8 049** | 3 378 ze starej bazy + 4 671 z 12 zakupionych ksiąg; 23 881 tez w polu `tezy`, 997 dubli oznaczonych. Rozdz. 9 ładuje **oba** pliki, nie sam pierwszy |
| Wykaz orzeczeń v4 | `03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl` | **2 871 304** | domknięty biegiem N12; v3 (2 554 847) nie zawierał nowego materiału |
| Tezy zebrane | `04-tezy/tezy-zebrane.jsonl` | **1 107 478** | z tego 747 362 to `fragment-uzasadnienia` — decyzją 43 **nie jest tezą** w wynikach; 33 840 pozycji spod zdjętej bramki cytatu jest **wewnątrz** tego pliku (flaga `bramka-cytatu:nie-przeszla`), `tezy-odrzucone.jsonl` to proweniencja, nie materiał do wczytania |
| Mapa stare `id` → `danaco_id` | `03-orzecznictwo/mapa-id-danaco.tsv` (dowiązanie: `wyciag/mapa-id-danaco.tsv`) | **3 181 383 pary** | zamyka regułę S3: powołania i graf złączają się przez tę mapę, 0 powołań bez odwzorowania |
| Klauzule niedozwolone v2 | `90-poza-baza/klauzule/klauzula_orzeczenia-v2.jsonl` + `METRYKA-…json` | **7 463** | odbudowa po S5: 1 693 klauzule mają wyrok (22,7 %), 5 770 nie ma. Sufit korpusu wyczerpany — wyroków XVII AmC dla pozostałych 4 126 sygnatur nie ma w żadnym źródle automatycznym. **Stara tablica v1 pozostaje wykluczona z budowy** |
| Etykiety wektorowe v2 | `wyciag/wektory/etykiety-przepisy-v2.jsonl`, `etykiety-akty-v2.jsonl`, `METRYKA-etykiety-v2.json` | **90 006** + **155 039** | rozwiązywacz oparty na rejestrze aktów zamiast 287 skrótów; 121 035 jednostek ma tytuł, mediana etykiety 120 znaków |
| Linie orzecznicze wg decyzji 44–45 | `bazy/robocze/linia*.tsv.zst`, `bazy/robocze/METRYKA-linie.json` | **553 466 linii** | 552 351 z cytowań + 1 115 źródłowych; 4 379 186 wiązań, z tego **1 471 223 mocno dopasowanych** (miernik ≥ 0,70); **40 096 linii ugruntowanych** (≥ 6 mocnych wiązań). Wagi miernika: przesłanka 0,40 · wspólny przepis 0,20 · gałąź 0,15 · ranga organu 0,15 · świeżość 0,10 |
| Wektory w Qdrancie | kolekcje `lex_przepisy`, `lex_akty` | **56 742** + **155 039** | BGE-M3, wektor gęsty 1024, cosine, obie kolekcje zielone; decyzje 37–39 |

### Decyzje 43–45 — gdzie mają skutek

| Decyzja | Skutek w materiale i w bazie |
|---|---|
| **43** — w wynikach pokazują się pełne tezy, nie fragmenty uzasadnienia | 747 362 z 1 107 478 pozycji komponentu 4 to `fragment-uzasadnienia`: zostają w bazie jako materiał orzeczenia, ale nie wychodzą jako teza. Przekrój repozytorium (rozdz. 14.3) liczy je jako **bez tezy** |
| **44** — cytowanie jest wiązaniem | próg linii budowanej **3 → 1**, wymóg wspólnego przepisu głównego **zniesiony**; linia powstaje z grafu 4 365 942 krawędzi. Stąd 552 351 linii zamiast 17 624. Problem „próg 60 % przechodzi 9 linii z 1 115" przestaje istnieć — linie źródłowe zostają jako materiał dodatkowy |
| **45** — 6–10 dopasowanych wiązań = linia ugruntowana | wiązanie niesie miernik 0–1 (`pismiennictwo.linia_orzeczenie.miernik`), linia — `wiazan_mocnych` i `ugruntowana`; usługa zwraca te pola przy każdej linii i porządkuje linie ugruntowanymi naprzód |

## Co stoi w bazie (pomiar 15.09.2026 03:46)

Materiał wyżej jest źródłem; poniżej stan wczytania. Pełny wykaz kontroli —
[WALIDACJA-BAZY.md](WALIDACJA-BAZY.md), uruchomienie — [PUBLIKACJA.md](PUBLIKACJA.md).

| Tablica | Wierszy | Wobec źródła |
|---|---:|---|
| `akty.akt` | 155 039 | komplet |
| `akty.akt_tekst` | 90 278 | 1 320 376 691 znaków |
| `akty.jednostka` | 374 584 | 982 284 wiersze `artykuly` to powtórzenia jednostek w kolejnych tekstach jednolitych; nadmiar poszedł do `akty.brzmienie` |
| `akty.brzmienie` | 673 751 | |
| `orzecznictwo.orzeczenie` | 2 871 304 | komplet wykazu v4 |
| `orzecznictwo.powolanie` | 12 661 002 | |
| `orzecznictwo.cytowanie` | 4 266 733 | wobec 4 365 942 z metryki grafu |
| `pismiennictwo.teza` | 887 679 | ładowanie trwało w chwili pomiaru (cel 1 107 478) |
| `pismiennictwo.autoteza` | 46 967 | do publikacji wchodzi 46 521 — 446 wstrzymanych decyzją 35 |
| `pismiennictwo.komentarz` | 8 049 | komplet |
| `pismiennictwo.linia` | 553 466 | 552 351 z grafu cytowań + 1 115 źródłowych; **40 096 ugruntowanych**, 4 842 045 wiązań z miernikiem (decyzje 44–45) |
| `pismiennictwo.linia_orzeczenie` | 4 842 045 | wiązanie niesie `miernik`, `przeslanka`, `do_rankingu` |
| `wspolne.indeks` | 4 897 088 | rejestr numerów DanacoLex |
| Qdrant `lex_przepisy` / `lex_akty` | 56 742 / 155 039 | obie zielone |

**Wada do naprawy przed odbiorem:** 365 480 z 374 584 jednostek (97,6 %) ma
w `wspolne.indeks` adres trwały wskazujący inny akt niż `(eli, numer_kanon)` —
numer i treść są poprawne, rozjeżdża się sam adres. Naprawa: przeliczyć
`katalogowanie/rejestr_danacolex.py` na wczytanych tablicach i przeładować
`./baza/importuj_indeks_danacolex.sh`.

## Postać maszynowa

`zrodla/wyciag/MANIFEST-BAZY.json` — te same liczby, do odczytu programowego.
