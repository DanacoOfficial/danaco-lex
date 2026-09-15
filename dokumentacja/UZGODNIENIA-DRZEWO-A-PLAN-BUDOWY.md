---
name: UZGODNIENIA-DRZEWO-A-PLAN-BUDOWY
description: Rozbieżności między drzewem źródeł zbudowanym 15.09.2026 (decyzja 36) a wiążącym planem budowy i indeksacji; co w planie wymaga korekty, z rozstrzygnięciami Operatora
product: Danaco LEX
version: 1.0.0
date: 15.09.2026
mark: uzgodnienia — do naniesienia w PLAN-BUDOWY-I-INDEKSACJI.md przez jego autora
---

# Uzgodnienia: drzewo źródeł a plan budowy

Plan [PLAN-BUDOWY-I-INDEKSACJI.md](PLAN-BUDOWY-I-INDEKSACJI.md) (15.09, 00:43) powstał równolegle
z budową drzewa źródeł (`zrodla/01-…06-`, `90-poza-baza`, opis w `zrodla/DRZEWO.md`). Jego rozdziały
2.1–2.3 (przygotowanie źródeł) zostały wykonane, ale plan nie zna kilku rzeczy, które powstały tego
wieczoru, a w jednym miejscu jest z nimi sprzeczny. Ten dokument nie zmienia planu — wskazuje, co w nim
poprawić. Plan pozostaje w gestii jego autora.

## 1. Rozstrzygnięcia Operatora (15.09, tryb planu)

| Sprawa | Rozstrzygnięcie |
|---|---|
| 33 840 tez odrzuconych przez bramkę cytatu | **wczytać tylko raz** — są już przywrócone do `tezy-zebrane.jsonl` |
| Miejsce uzgodnień | osobny dokument (ten), plan nietknięty |
| Utrwalenie | jeden commit obejmujący drzewo i porządkowanie dokumentacji |

## 2. Tabela rozbieżności

| Miejsce planu | Plan mówi | Stan faktyczny | Do zmiany w planie |
|---|---|---|---|
| 1.3, warstwa 0 | źródła pod `zrodla/wyciag/...` | kanoniczne ścieżki to drzewo: `01-akty-prawne/wykaz/akty-wykaz.jsonl`, `02-przepisy/artykuly/`, `03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl`, `04-tezy/tezy-zebrane.jsonl`, `05-linie-orzecznicze/jednostki/linie.0001.jsonl.zst`, `06-komentarze/jednostki/`; stare ścieżki są dowiązaniami (0 zerwanych) | przepisać ścieżki na drzewo (manifest już je wskazuje); dowiązania utrzymać do końca migracji skryptów |
| 2.1 | wykaz v4 „do wytworzenia", ≈ 2 871 308 | wytworzony: **2 871 304**, 0 kolizji `danaco_id`, interpretacje Eureka wyłączone | wpisać liczbę i stan „gotowe" |
| 2.2 | przepięcia 8 tez, ścieżki w manifeście | wykonane; tezy = 1 107 478 (patrz 7.1) | zaktualizować liczby |
| 2.3 | RTF (371) i przepisy robocze (223) czekają w `naprawa/przyjete-bez-decyzji/` na decyzję | zafilowane jako źródła: `01-akty-prawne/rtf-import-20260914/`, `02-przepisy/przepisy-robocze-import-20260914/` (223 .md z nagłówkiem YAML i podziałem na artykuły — robocze wersje jednostek) | **potwierdzenie Operatora**, że to źródła; w planie zdjąć „do decyzji" |
| 2.3 | 22 komentarze nowe, 23 duplikaty | 20 nowych (`06-komentarze/zrodlowe/import-20260914/`), **25** duplikatów (sha256 — dwa dodatkowe to pliki „(1).epub") | poprawić liczby |
| **7.1** | wczytuje `tezy-zebrane.jsonl` (1 073 638) **oraz osobno** `tezy-odrzucone.jsonl` (33 840, flaga `do-przegladu`) | 33 840 jest już **wewnątrz** `tezy-zebrane.jsonl` (1 107 478) z flagą `bramka-cytatu:nie-przeszla`, pewność `niska` (reguła 30, decyzja 27) | **jedno wejście**: wyłącznie `04-tezy/tezy-zebrane.jsonl`; `tezy-odrzucone.jsonl` = proweniencja, nie ładować (inaczej dubel 33 840) |
| 7.1 | autotezy = `autotezy_ai.0001` (89 360, zbiór zamknięty) | doszedł **`04-tezy/autotezy-komplet-20260915.jsonl`** — 46 967 tez z podów RunPod (jedna na orzeczenie), 783 skorygowane gałęziowo, **446 wstrzymanych** (`do_ponownej_ekstrakcji: true`, decyzja 35) | objąć w `pismiennictwo.autoteza`; rekordy wstrzymane **nie wchodzą do publikacji**, orzeczenie zostaje |
| 7.2 | stan `z-autoteza` ze `status IN ('zaakceptowana','poza-limitem')` | komplet z podów ma `flagi` zamiast `status` | dodać warunek: rekord kompletu bez `do_ponownej_ekstrakcji` |
| 8, S3 | klucze obce w powiązaniach i grafie = stare `id`, mapa „nie istnieje" | **`03-orzecznictwo/mapa-id-danaco.tsv`**: 3 181 383 par (2 708 665 z korpusu + 472 718 z mapy dedup: usunięty → ocalały), 0 kolizji | ładowacze powiązań i grafu złączają przez tę mapę |
| 9 (komentarze) | 3 378 z 46 publikacji | **8 049**: 3 378 stara baza + **4 671** z zakupionych ksiąg (`06-komentarze/jednostki/komentarze-zakup-2026.jsonl.zst`; 12 pełnych ksiąg, 4 371 artykułów, 19 aktów, 23 881 tez w polu `tezy`, 997 dubli starej bazy oznaczonych) | dodać drugie wejście i nowe kody aktów (`OrdPod`, `UPOL`, `PrProk`, `UoOS`, `WarTechR`, `USkPrzewl`, `UDorE`, `PWKK`) |
| 4.3 / rejestr decyzji | — | decyzje **33** (koniec autotez), **34** (środowisko opróżnione, lex.db usunięty), **35** (błąd gałęzi: korekta zakotwiczona, 446 wstrzymane), **36** (drzewo zamiast spiętej bazy) | uwzględnić w kolejności i w kontroli etapów |
| 3.2 | słownik polszczyzny | agenci użyli `hunspell` (pl_PL) i `pdftotext` — oba spoza `/context/rejestr` | dopisać do rejestru środowiska |

## 3. Co jest gotowe dla warstwy 1 (wejścia planu)

| Komponent | Plik kanoniczny | Rekordów | Stan |
|---|---|---:|---|
| akty | `zrodla/01-akty-prawne/wykaz/akty-wykaz.jsonl` | 155 039 | dopływa (tekst) |
| przepisy | `zrodla/02-przepisy/artykuly/artykuly.000{1..5}.jsonl.zst` (+ oś czasu `N7-v1/`, 195 948) | 982 284 | dopływa |
| orzeczenia | `zrodla/03-orzecznictwo/wykaz/orzeczenia-wykaz-v4.jsonl` | 2 871 304 | gotowe |
| tezy | `zrodla/04-tezy/tezy-zebrane.jsonl` (+ `autotezy-komplet-20260915.jsonl` 46 967) | 1 107 478 | gotowe |
| linie | `zrodla/05-linie-orzecznicze/jednostki/linie.0001.jsonl.zst` | 1 115 | gotowe |
| komentarze | `zrodla/06-komentarze/jednostki/komentarze.0001.jsonl.zst` + `komentarze-zakup-2026.jsonl.zst` | 8 049 | gotowe |

Kontrola: `python3 katalogowanie/buduj_baze.py --policz` — 6/6 zgodne (15.09, 01:0x). `buduj_baze.py`
i `WIDOK-KANONICZNY.json` służą wyłącznie do liczenia; zgodnie z decyzją 36 spięcie bazy następuje po
indeksowaniu i wektoryzacji, nie teraz.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
