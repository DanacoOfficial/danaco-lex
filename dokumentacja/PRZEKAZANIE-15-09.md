---
name: PRZEKAZANIE-15-09
description: Stan prac i zadania agentów na 15.09.2026 — przekazanie po urwaniu sesji
product: Danaco LEX
version: 1.0.0
date: 15.09.2026
mark: przekazanie sesji
---

# Przekazanie — 15.09.2026, budowa bazy

## Polecenie Operatora, które obowiązuje

**Cała baza ma być na produkcji.** Termin podany: 30 minut (powtórzone: „nie interesują mnie
twoje tłumaczenia"). Uczciwy stan: samo wczytanie danych to wg planu rzędu 8 godzin pracy maszyny
— 2,87 mln orzeczeń, 982 tys. przepisów, 17,4 mln powołań. Priorytet ustawiony w `STAN-BUDOWY.md`.

## Co JUŻ jest na produkcji

| Warstwa | Stan | Gdzie |
|---|---|---|
| PostgreSQL 18.6 natywnie | działa, usługa wstaje po restarcie | `/danaco/bazy-danych/postgresql-18/lex`, `. /danaco/programy/postgresql-18/srodowisko.sh` |
| 8 schematów + słowniki | gotowe | `wspolne` (sądy 396, wydziały 2 191, właściwość 10 074, gałęzie 10) |
| Słownik polszczyzny | gotowy, sprawdzony | konfiguracja `polski` z Hunspella |
| **Numer DanacoLex** | **5 131 624 w `wspolne.indeks`** | `[DanacoLex nr 0000922791] -> /orzeczenia/922791` |
| Wektory | **Qdrant zielony** | `lex_przepisy` 56 742, `lex_akty` 155 039 |
| Wyszukiwanie | działa poza bazą | `katalogowanie/zapytaj.py` — adresowane 4/4, opisowe 5/6 |

## Czego w bazie NIE MA

Żadnych aktów, przepisów, orzeczeń ani tez — tabele `akty.*` i `orzecznictwo.*` jeszcze nie
istnieją. Ładowanie robi pięciu agentów (niżej).

## Sześciu agentów — co mają zrobić

| Agent | Rozdział planu | Zakres | Stan |
|---|---|---|---|
| brama | 3–4 | PostgreSQL, schematy, słowniki, rejestr numerów | **SKOŃCZONE** |
| akty | 5 | `akty.akt`, `akty.jednostka`, `akty.brzmienie`; reguła pełnego brzmienia z 5.2; filtr S4 (eli-T ma 1 121 orzeczeń TK) | w toku |
| orzecznictwo | 6–7 | `orzecznictwo.orzeczenie` z wykazu v4 (2 871 304); tezy (1 107 478); złączenie przez `mapa-id-danaco.tsv`, bo klucz obcy to **stare `id`**, nie `danaco_id` | w toku |
| powiązania | 8–9 | przepis główny z 17,4 mln powołań; graf — **tylko 80 640 krawędzi** o przesłankach `data-pelna`, `rodzaj`, `jedyny-wyrok-lub-uchwala`; linie; komentarze. **S5 klauzule wykluczone** | w toku |
| indeksy | 10–11 | numer DanacoLex — **importować `zrodla/wyciag/indeks-danacolex.tsv`**, nie liczyć od nowa; indeksy dosłowne i GIN | w toku |
| usługi | 13–14 | RRF po trzech torach, złożenie RAG, repozytorium przeglądalne | w toku |

## Do naprawienia zaraz po wczytaniu

1. **Rejestr DanacoLex przeliczany** — pierwsza wersja nadawała różne numery temu samemu adresowi
   trwałemu (33 867 powtórzeń, jeden 99 razy); `UNIQUE (adres_trwaly)` odrzucił 40 166 jednostek.
   Poprawka w `katalogowanie/rejestr_danacolex.py` naniesiona, przeliczenie w toku. Po nim:
   `baza/importuj_indeks_danacolex.sh` (COPY + `setval` w jednej transakcji).
2. Sekwencja `danacolex_nr_seq` ustawiona przez bramę na 172 812 666 — nie cofać.
3. `lex_przepisy` nie ma wektora rzadkiego ani kwantowania int8 z rozdz. 3.3.

## Decyzje Operatora z tej sesji (37–43)

- **37** — wektory tylko dla przepisów; akty nienormatywne w osobnej kolekcji `lex_akty`.
- **38** — dwa poziomy wyszukiwania; **limit 150 znaków jest umowny, nazwy aktu się nie tnie**.
- **39** — wektory policzone na 6 podach L40S, 3 126/s.
- **40** — akty lokalne zamknięte na 165 429 PDF, reszty nie dobieramy.
- **41** — OCR stron-obrazów zamknięty na 18 787 stronach.
- **42** — **pozyskiwanie źródeł zamknięte w całości**, baza powstaje na tym, co jest.
- **43** — w wynikach **tylko pełne tezy**; 747 362 fragmentów uzasadnienia to nie teza,
  w przekroju liczą się jako „bez tezy".

## Co zostaje poza agentami

Naprawy: 116 019 orzeczeń bez gałęzi, pełna segmentacja przepisów (był pilotaż 200), parser
nowelizacji (nanosi 27,7 %), niezastosowana mapa 1 110 odzyskanych tekstów, rozdzielenie `eli-T`,
przebudowa tablicy klauzul, 446 autotez z błędem gałęzi.
Plan: rozdz. 15 (walidacja, kopia zapasowa), odświeżenie wektorów po naprawach.
Decyzje Operatora: słownik gałęzi, próg trafności przepisu głównego, los 371 plików RTF.
Operacyjne: **zrotować klucz API RunPoda** — przeszedł przez czat.

## Pułapki, na które ktoś już wpadł

- `psql` bez `. /danaco/programy/postgresql-18/srodowisko.sh` nie wystartuje (brak `libpq.so.5`).
- Klucz obcy w powiązaniach i grafie to **stare `id`** — złączać przez `mapa-id-danaco.tsv`.
- `transformers` z PyPI wymaga torcha nowszego niż 2.4 z obrazu poda — przypinać `==4.44.2`.
- Pojedynczy strumień do HuggingFace jest dławiony; `hf download` z `hf_transfer` działa normalnie.
- Skrypty w `katalogowanie/` używające `requests`/`numpy` uruchamiać interpreterem
  `/danaco/programy/srodowiska/wiedza/bin/python`.
