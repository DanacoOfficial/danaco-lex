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

---

## Aktualizacja (po raportach agentów)

### Skończone

| Agent | Wynik |
|---|---|
| brama (3–4) | PostgreSQL 18.6, 8 schematów, słowniki, słownik polszczyzny |
| indeksy (10–11) | kod gotowy, 78 testów, sucha próba daje tę samą sumę SHA-256 w 3 przebiegach; **etap nie ruszy, póki nie ma tabel bytów** |
| powiązania (8–9) | **wszystko policzone na plikach**, commit `a5460fe`; czeka na tabele |

### Rejestr DanacoLex — KOMPLETNY

**5 171 790 numerów** w `wspolne.indeks`, zero odrzuceń, sekwencja = max nr = 172 812 666.
Droga do tego: pierwszy rejestr nadawał różne numery temu samemu adresowi (40 166 odrzuconych),
poprawka adresu (`/j-{id}` dla kolejnych wystąpień), potem przeładowanie czyste z jednej wersji,
bo w indeksie siedziały wpisy z dwóch pokoleń.

### Policzone przez agenta 8–9, gotowe do wstawienia

- **Przepis główny dla 2 871 304 orzeczeń**: powołanie najczęstsze 1 925 103, norma autotezy 38 427,
  norma tezy 37 147, teza-yaml 2 331, `brak` 868 296 (30,2 %) — z czego **863 409 nie ma w źródle
  żadnego powołania**, a tylko 5 231 (0,18 %) ma powołanie nierozwiązywalne.
- **Powołania: 17 142 971 z 17 413 384 rozwiązanych (98,45 %)**, 0 bez odwzorowania starego `id`.
- **Graf: 4 365 942 krawędzie**; 171 251 krawędzi o słabej przesłance odrzuconych.
- **Linie budowane: 17 624**; komentarze **7 894 z 8 049 przypięte (98,1 %)**.
- Dwa odkrycia, które podniosły jakość: tekst jednolity to **wersja, nie akt** (rozwinięcie łańcucha
  zmniejszyło „artykuły bez aktu" z 613 696 do 17 511); `numer_kanon` jest wypełnione tylko
  w 18 340 z 982 284 wierszy, więc indeksowane są obie postacie (`398^9` i `3989`).

### CO BLOKUJE WSZYSTKO

Nie istnieją tabele `akty.akt`, `akty.jednostka`, `orzecznictwo.orzeczenie`. Trzy gotowe etapy
(8–9, 10, 11) mają ładowacze, które **świadomie odmawiają startu** bez nich. Agenci rozdz. 5 i 6–7
mają kod (`baza/ladowanie/akty_*.py`, `orzeczenia_*.py`) i biegną na sucho.

Kolejność po pojawieniu się tabel:
1. `akty_*` i `orzeczenia_*` — wstawienie danych
2. `python3 baza/ladowanie/wstaw_89.py wszystko` — przepis główny, graf, linie, komentarze
3. `./baza/indeksy/uruchom-w-tle.sh numery` — przejęcie numerów z rejestru
4. `python3 baza/indeksy/buduj_indeksy.py --buduj --etap btree` — tor dosłowny w minuty

### Otwarte do rozstrzygnięcia przez Operatora

- **Próg 60 % przy przypięciu linii źródłowej do przepisu przechodzi 9 z 1 115** — linia grupuje
  orzeczenia wokół zagadnienia, nie wokół jednego przepisu. Próg do zmiany albo inna reguła.
- Ocena ręczna 300 pozycji przepisu głównego (próg 90 %) — próbka gotowa,
  `bazy/robocze/PROBKA-przepis-glowny-300.jsonl`, pole `ocena_reczna` puste.
- Plan 9.1 mówi o 676 390 cytowaniach bez celu; zmierzono **1 472 236**.

### Kolizje między agentami (rozwiązane)

- `baza/ladowanie/wspolne.py` nadpisany przez agenta 6–7; agent 8–9 przeniósł swoje do `wspolne_89.py`.
- 48 MB `bazy/robocze/akt_oznaczenie.tsv` trafiło do repozytorium — wyjęte ze śledzenia.
- `dokumentacja/STAN-BUDOWY.md` nadpisany przez bramę i odtworzony z gita.

### Usługa zapytań DZIAŁA (agent 13–14, commity `d1ef427`, `9aecb06`)

`127.0.0.1:8713`, 9/9 punktów usługi. Sprawdzone na żywo:

| Zapytanie | Tor | Wynik |
|---|---|---|
| `art. 415 kc` | dosłowny, **0,1 ms** | trafienie na pozycji 1; wektor i pełnotekst zwarte |
| `przedawnienie roszczeń majątkowych` | pełnotekstowy + wektorowy, **233 ms** | art. 117 k.c. |

Złożenie RAG 15,1 ms na jednostkę. Repozytorium: 155 128 węzłów drzewa aktów, 14 962 orzecznictwa,
przekrój stanu tez domyka się co do sztuki (2 871 304 = suma trzech stanów).

**Usługa sama przełączy się na PostgreSQL**, gdy `akty.jednostka` i `orzecznictwo.orzeczenie` będą
zapełnione — sprawdza zapełnienie, nie samą odpowiedź serwera. Do tego czasu odpowiada z plików
i **uczciwie to deklaruje** w każdej odpowiedzi (`zrodlo_danych: pliki`,
`pelnia_toru_pelnotekstowego: częściowy`). Rozdz. 5–9 nie wymagają zmian w jej kodzie.

Uruchomienie: `nohup $P -m uslugi.zapytania.usluga > dzienniki/usluga-zapytan.log 2>&1 &`
(gdzie `P=/danaco/programy/srodowiska/wiedza/bin/python`).

**Ważne ustalenie tego agenta**: rozpoznawanie ELI po samym `skrot-eli.json` dawało 287 skrótów;
dołożenie pola `publikator` daje **34 240** — bez tego 397 967 jednostek nie miałoby adresu trwałego.
To dotyczy także moich etykiet wektorowych, zbudowanych na wersji z 287 skrótami — **do przeliczenia**.

Znane braki usługi: tor pełnotekstowy częściowy (czeka na konfigurację `polski`), budżet zapytania
opisowego przekroczony (233 ms wobec 120 ms — zanurzenie na procesorze to rząd 150 ms, bez karty
graficznej nie do obejścia).
