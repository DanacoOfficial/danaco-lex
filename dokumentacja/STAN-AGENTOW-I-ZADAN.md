---
name: STAN-AGENTOW-I-ZADAN
description: Zrzut stanu na wypadek urwania sesji — co robią agenci w tle, co czeka, gdzie logi, jakie decyzje otwarte
product: Danaco LEX
version: 1.0.0
date: 15.09.2026
mark: przekazanie robocze — czytać razem z STAN-BUDOWY.md, NAPRAWY-DANYCH-BACKLOG.md, DECYZJE-OPERATORA.md
---

# Stan agentów i zadań (zrzut 15.09 ~02:40)

## Agenci/procesy w tle TEJ sesji

| Zadanie | Log | Stan / co robi | Po zakończeniu |
|---|---|---|---|
| **SOKiK/SA — wyroki do klauzul** (S5) | `katalogowanie/pobieranie-sokik/pobieranie.log` | ZBUDOWANE v2: `klauzula_orzeczenia-v2.jsonl` (7 463). 5 194 unikalnych sygn.: korpus 1 034 + portal ~25, **brak ~4 135**. **XVII AmC (I inst.) niedostępne publicznie** (Portal ma tylko apelacje SA; UOKiK zanonimizowany). Ogon pobierania jeszcze dobiega (~22 min, nice 19) | po zakończeniu ponownie `03_zbuduj_v2.py` (idempotentny); dalsze wyroki tylko wnioskiem do SOKiK — decyzja Operatora |
| **Kontrola słownika gałęzi** | ZAKOŃCZONA 15.09 | WERDYKT: **UWAGI, NIE zatwierdzać** — pokrywa ~16 % luki, 57/465 kodów, brak mapy organ→gałąź (62 % sygnału), metryki z innej migawki; realna luka w v4 = **381 782** (nie 116 019) | **NIE zatwierdzony** — dopracować (patrz backlog #1); zgłoszone Operatorowi |
| **adwokaci — karty** (P13) | `katalogowanie/instytucje-p13/adwokaci-wznow.log` | 1 wątek, 2 s, ~21 tys. kart, serwis 403-uje przy ruchu; poza zakresem budowy | zostawić do końca |

## Budowa bazy — SĄSIEDNIA sesja (nie moja)
6 agentów, tablica **`dokumentacja/STAN-BUDOWY.md`** (jedyne źródło stanu budowy). PostgreSQL 18 stoi
(schematy gotowe), ładują: orzeczenia (2,87 mln), tezy (1,11 mln), przepis główny, powiązania, indeksy,
usługi RAG/repozytorium. Piszą do `baza/`, `bazy/`, `uslugi/` — **nie ruszać tych katalogów**.
Numer DanacoLex liczony bez bazy → `zrodla/wyciag/indeks-danacolex.tsv` (import przez COPY).

## CZEKA NA DECYZJĘ / DZIAŁANIE

### 4 pody RunPod — do uruchomienia, brak decyzji o zadaniu
- Klucz API: **`/danaco/uzytkownik/danaco-root/.config/runpod-key`** (600, poza repo). **Rotować** — trafił do czatu.
- Operator: „uruchom 4 pody" + „rob co trzeba", ale na pytanie o zadanie: **[brak preferencji]**. NIE uruchomiłem
  — 4 pody GPU to koszt, a obraz/model zależą od zadania. Trzy warianty (jeden do wyboru przez Operatora):
  1. **Regeneracja 446 autotez** z błędem gałęzi (paczka gotowa `katalogowanie/autotezy/paczka-korekcyjna-galezi/`, model pan-paragraf) — uchyla decyzję 33 dla tych 446.
  2. **Wektory** kolejnej warstwy (bge-m3, jak sąsiednia sesja: lex_przepisy 56 742, lex_akty 155 039) — pod RAG.
  3. **Pełny bieg autotez** poprawionym promptem — uchyla decyzję 33 szerzej.
- Pipeline podów odtworzony: `katalogowanie/autotezy/pipeline-pod/` (`przygotuj_pod.sh`, `uruchom_pody.py`,
  `dokarmiaj_pody.py`, `prompt_systemowy.txt` sha ff8e0bc9, `zloz_komplet.py`).

### Backlog napraw danych — `dokumentacja/NAPRAWY-DANYCH-BACKLOG.md`
- Po budowie (kolejność): #4 mapa zastąpień→`akty-tekst-v3` → #2 pełna segmentacja → #3 parser nowelizacji.
- eli-T: **ZROBIONE 15.09 03:34.** Metodę rozstrzyga rejestr ELI (organ + tytuł), nie sufiks nazwy:
  **1 725 orzeczeń TK, 93 stara konwencja, 11 626 tekstów ujednoliconych**. Przeniesione `mv` + dowiązania
  do `zrodla/03-orzecznictwo/tk-eli-t/` i `zrodla/01-akty-prawne/eli-T-stara-konwencja/`. Lista:
  `zrodla/90-poza-baza/weryfikacja-S3-S5/S4-eli-t-klasyfikacja.jsonl`. Zostaje poz. 5a backlogu:
  filtr ładowacza aktów nie zna 320 z nich, 318 aktów ma za tekst wyrok TK.
- Decyzje Operatora otwarte: słownik gałęzi (kontrola w toku — patrz wyżej), klauzule (zgoda dana, pobranie
  w toku), 446 autotez (wariant 1 podów).

## Drzewo źródeł — GOTOWE (decyzja 36)
`zrodla/01-akty-prawne` `02-przepisy` `03-orzecznictwo` `04-tezy` `05-linie-orzecznicze` `06-komentarze`
`90-poza-baza`; opis `zrodla/DRZEWO.md`; stare ścieżki `zrodla/wyciag/...` = dowiązania (0 zerwanych).
`buduj_baze.py --policz` = 6/6: 155 039 / 982 284 / 2 871 304 / 1 107 478 / 1 115 / 8 049.
Kanoniczne wejścia i reguły S3/S4/S5: `dokumentacja/UZGODNIENIA-DRZEWO-A-PLAN-BUDOWY.md`.

## Uwaga o commitach
Sprzątanie i naprawy commituje sąsiednia sesja `git add -A` (uzgodnione). Moje pliki wchodzą przy jej
commitach. Dane (`zrodla/`, `bazy/*.db`, wyniki, `*.przed-*`) są w `.gitignore`.
