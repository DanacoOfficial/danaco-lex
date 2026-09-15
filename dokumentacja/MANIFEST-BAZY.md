# MANIFEST BAZY — Danaco LEX

**Data:** 2026-09-15 00:18 (korekta; pierwotnie 2026-09-14) · **Zakres:** sześć komponentów źródłowych.

> **To nie jest gotowa baza wyszukiwawcza.** Brak warstwy indeksacji i wektorów.
> Manifest opisuje kanoniczne pliki źródeł i ich stan, a nie zmaterializowany,
> przeszukiwalny produkt. Wszystkie liczby policzone strumieniowo (`wc -l`,
> `zstdcat | wc -l`) w dniu sporządzenia — nie przepisane z metryk.
> Każda kanoniczna ścieżka poniżej istnieje na dysku (sprawdzone `ls` 15.09 00:18);
> `katalogowanie/buduj_baze.py` przerywa budowę z błędem, gdy któregoś pliku brak.

## Komponenty

| # | Komponent | Kanoniczny plik | Rekordów | Naprawy naniesione | Stan | Uwagi |
|---|---|---|---:|---|---|---|
| 1 | Akty prawne (z tekstem) | `zrodla/01-akty-prawne/wykaz/akty-wykaz.jsonl` (v1, 14.09 16:22) | 155 039 | akty-tekst-v2 (N8: 1 419 aktów zmieniających, N9: zaślepki/bez-liter) — w osobnym katalogu `01-akty-prawne/wykaz/akty-tekst-v2/`, NIE wczytane do wykazu | dopływa | Wykaz kompletny. **Korekty tekstu O dla 13 946 aktów NIE są wczytane** — plik korekt nie istnieje. `01-akty-prawne/wykaz/akty-tresc.jsonl` (164 572 pozycji join, 14.09 16:49) jest **starszy** niż `01-akty-prawne/wykaz/akty-tekst-v2/` (21:42) i `mapa-zastapien.jsonl` (1 112) → join do przeliczenia. Treść z `eli-O-tekst/{DU,MP}`, OCR z `eli-O-ocr`/`eli-O-ocr-strony` (jeszcze dopisywany). W sprawdzonym zbiorze obowiązujących: 1 433 z 1 435 mają tekst. |
| 2 | Przepisy (jednostki + oś czasu) | `zrodla/02-przepisy/artykuly/artykuly.000{1..5}.jsonl.zst` | 982 284 | N7: oś czasu — pozorne zmiany brzmień scalone (2 673), rozszczepienia indeksu górnego, jednostki nierozstrzygalne (962) | dopływa | Jednostki bieżące (982 284) + historyczne (370 964) kompletne z bazy zastanej. Oś czasu (N7) = 195 948 wierszy, ale tylko dla 287 aktów / 47 016 jednostek. Nowa segmentacja N6 (`02-przepisy/przepisy-v2/pilotaz-200`) wciąż w pilotażu 200 aktów. Oś czasu `02-przepisy/N7-v1/przepisy-daty-v1.jsonl` (195 948 wierszy) = część komponentu, nie sumowana. |
| 3 | Orzeczenia (wykaz v4) | `zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl` | 2 871 304 | N4-v1 (powszechne, 533 085 rek.); N14-v1 (rocznik + deduplikacja WSA/NSA, 472 718 przepięć); N15-v1 (organy: WSA/NSA/SN/KKO, kodowanie); N12 (nowy materiał: Portal, SN P2, KIO, Eureka poza wykazem) | w budowie | `wc -l` z 15.09 00:18 (plik z 00:17, bieg N12 → v4 prowadzi osobny agent; liczbę potwierdzić po zakończeniu). v3 (2 554 847, nadpisany 14.09 22:54) **nie zawierał** nowego materiału N12 — stąd różnica względem 3 002 038 z biegu N12 z 22:44; awaryjnie `buduj_baze.py` cofa się do v3 z ostrzeżeniem. |
| 4 | Tezy | `zrodla/04-tezy/tezy-zebrane.jsonl` (odtworzony 14.09 23:56) | 1 107 478 | bramka pokrycia cytatem zdjęta (odrzuty: `04-tezy/tezy-odrzucone.jsonl`, 33 840) | kompletny | **8 przepięć z `03-orzecznictwo/naprawy/N14-v1/przepiecia-tezy.jsonl` (16 wierszy w pliku) nanosi osobny agent** — jeszcze nie naniesione. Autotezy AI (89 360, `pismiennictwo/autotezy_ai`) to osobny zbiór; bieg 5xxx/9xxx poprawiony, stary 0xxx z wadą gałęzi. +33 840 przywróconych po bramce cytatu (reguła 30  flaga  pewność niska); część: autotezy z podów `04-tezy/autotezy-komplet-20260915.jsonl` 46 967  z czego 1 229 wstrzymanych (błąd gałęzi  decyzja 35). |
| 5 | Linie orzecznicze | `zrodla/05-linie-orzecznicze/jednostki/linie.0001.jsonl.zst` | 1 115 | — | kompletny | + `linia_orzeczenia.0001.jsonl.zst` = 9 723 powiązań linia→orzeczenie. Teksty czytelne: `zrodla/05-linie-orzecznicze/teksty-md/*.md` = 1 116 plików. |
| 6 | Komentarze | `zrodla/06-komentarze/jednostki/komentarze.0001.jsonl.zst` + `zrodla/06-komentarze/jednostki/komentarze-zakup-2026.jsonl.zst` | 8 049 | — | kompletny | Pliki źródłowe: `zrodla/komentarze/` = 4 619 plików / 154,2 MB. Publikacji policzonych z pliku = 46 (zlecenie podawało 47 — rozbieżność 1). 3 378 = tylko stara baza; zakupione pełne księgi (14 epub + 110 pdf w `zrodla/komentarze/`) w segmentacji → `komentarze-zakup-2026.jsonl.zst`. Zakup 2026: +4 671 jednostek posegmentowanych per artykuł. |

Skreślone (pliki nie istnieją, nigdy nie powstały): `akty-wykaz-v2.jsonl`, `naprawa/tezy-zebrane-v2.jsonl`.

## REGUŁY BUDOWY (poprawiać w budowie, nie w źródłach)

| Reguła | Ustalenie | Co robi budowa |
|---|---|---|
| S3 — klucz obcy powiązań | Klucze obce w powiązaniach (`03-orzecznictwo/naprawy/N14-v1/powiazania-v2/`) i w grafie cytowań (`03-orzecznictwo/graf-cytowan/`) to **STARE `id`** z bazy zastanej, nie `danaco_id`. `mapa-id-danaco.tsv` z dziennika nie istnieje. | Budować mapę `id → danaco_id` skryptem `katalogowanie/mapa_id_danaco.py` → `zrodla/03-orzecznictwo/mapa-id-danaco.tsv`. **Uwaga 15.09 00:18:** wykaz v3 nie ma pola `id` w żadnym z 2 554 847 wierszy (0 par) — stare `id` jest tylko w plikach źródłowych `zrodla/03-orzecznictwo/korpus/*/*.jsonl.zst` i w `katalogowanie/dedup-WSA-NSA/wynik/mapa-przepiec.jsonl` (472 718 par usunięty/ocalały, oba klucze). Źródło pełnej mapy do rozstrzygnięcia przez Operatora. |
| S5 — klauzule | `klauzula_orzeczenia` błędne w 100 % (`90-poza-baza/weryfikacja-S3-S5/S5-klauzule-wady.jsonl`). | **WYKLUCZYĆ** z budowy. |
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

## Postać maszynowa

`zrodla/wyciag/MANIFEST-BAZY.json` — te same liczby, do odczytu programowego.
