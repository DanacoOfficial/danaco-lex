# Stan budowy bazy — tablica zespołu

Plik czytany przez agentów budowy: sprawdzają tu, czy mogą ruszyć ze swoim etapem.
Każdy agent dopisuje **tylko swoją sekcję**. Kolejność wymuszona kluczami obcymi.

| Etap | Rozdział planu | Agent | Stan |
|---|---|---|---|
| PostgreSQL 18 + 6 schematów | 3–4 | brama | **GOTOWE — baza stoi, można ładować** |
| Akty i przepisy | 5 | akty | **GOTOWE — wczytane do bazy, sprawdzenie etapu zielone** |
| Orzeczenia i tezy | 6–7 | — | kod pisany, czeka na schematy |
| Przepis główny, graf, komentarze | 8–9 | — | **policzone poza bazą — czeka na `akty.jednostka` i `orzecznictwo.orzeczenie`** |
| Przepis główny, powiązania orzeczenie–przepis, graf cytowań | 8 | agent powiazania | **w toku** — `orzecznictwo.powolanie` z v2 (15 156 326 rozwiązanych), `orzecznictwo.cytowanie` (4 365 942), `orzeczenie.przepis_glowny_id` |
| Piśmiennictwo: komentarze i linie | 9 | agent komentarze | **w toku** — ładowanie 8 049 komentarzy i 1 115 linii do `pismiennictwo` |
| Linie orzecznicze wg decyzji 44–45 | 9.2 | agent linie | **w toku** — przeliczenie `bazy/robocze/linia*.tsv.zst`; uwaga dla etapu `pismiennictwo` w `wstaw_89.py`: pliki mają nowy układ kolumn (linia 18, linia_orzeczenie 7) |
| Numer DanacoLex i indeksy | 10–11 | domkniecie | **W TOKU** — rejestr wczytany (5 171 790), kolumny zwrotne i indeksy zakładane |
| RAG i repozytorium | 13–14 | domkniecie | **W TOKU** — usługa stoi na 8713, przeszła na PostgreSQL |

## Gotowe przed tą rundą (nie budować od nowa)

| Co | Gdzie | Liczby |
|---|---|---|
| Wykaz orzeczeń v4 | `zrodla/wyciag/orzeczenia-wykaz-v4.jsonl` | 2 871 304 |
| Tezy | `zrodla/wyciag/naprawa/tezy-zebrane.jsonl` | 1 107 478 |
| Autotezy z podów | `zrodla/wyciag/naprawa/autotezy-komplet-20260915.jsonl` | 46 967 (446 wstrzymanych) |
| Mapa stare `id` → `danaco_id` | `zrodla/wyciag/mapa-id-danaco.tsv` | 3 181 383 par |
| Kolekcja wektorów przepisów | Qdrant `lex_przepisy` | 56 742 |
| Kolekcja wektorów aktów | Qdrant `lex_akty` | 155 039 |
| Tor dosłowny | `katalogowanie/tor_doslowny.py` | 55 164 klucze, adresowane 4/4 |
| Warstwa zapytań | `katalogowanie/zapytaj.py` | trzy tory, opisowe 5/6 |
| Komentarze — **dwa pliki** | `zrodla/06-komentarze/jednostki/komentarze.0001.jsonl.zst` + `komentarze-zakup-2026.jsonl.zst` | **8 049** = 3 378 stara baza + 4 671 z 12 zakupionych ksiąg (23 881 tez w polu `tezy`, 997 dubli oznaczonych, nowe kody aktów `OrdPod`, `UPOL`, `PrProk`, `UoOS`, `WarTechR`, `USkPrzewl`, `UDorE`, `PWKK`) |
| Drzewo źródeł (decyzja 36) | `zrodla/01-…06-`, `90-poza-baza`, opis `zrodla/DRZEWO.md`; stare ścieżki `zrodla/wyciag/...` = dowiązania (0 zerwanych) | rozbieżności z planem: `dokumentacja/UZGODNIENIA-DRZEWO-A-PLAN-BUDOWY.md` |

## Reguły wiążące (decyzje Operatora)

- **Wektory tylko dla przepisów** (decyzja 37); akty nienormatywne w `lex_akty`, nie w `lex_przepisy`.
- **Limit 150 znaków jest umowny** — nazwy aktu się nie tnie (decyzja 38).
- Klucz obcy w powiązaniach i grafie to **stare `id`**, nie `danaco_id` — złączać przez mapę.
- `klauzula_orzeczenia` **błędna w 100 %** — wykluczona z budowy.
- `eli-T` zawiera 1 121 orzeczeń TK i 380 plików starej konwencji — filtrować przy aktach.
- Graf: do miar wpływu **tylko 80 640 krawędzi** o przesłankach `data-pelna`, `rodzaj`, `jedyny-wyrok-lub-uchwala`.
- Autotezy z `do_ponownej_ekstrakcji: true` (446) **nie wchodzą do publikacji** (decyzja 35).
- Nic na dysk systemowy (decyzja 18). Nic nie kasować w `zrodla/`.
- **Tezy wczytywać tylko raz** (Operator, 15.09): 33 840 tez odrzuconych bramką jest już **wewnątrz** `tezy-zebrane.jsonl` (flaga `bramka-cytatu:nie-przeszla`, pewność `niska`) — `naprawa/tezy-odrzucone.jsonl` to proweniencja, **nie wczytywać** (plan 7.1 wymaga korekty).
- Komentarze: rozdz. 9 ładuje **oba** pliki jednostek (8 049), nie tylko `komentarze.0001` (3 378).

## Rozdz. 8–9 — przepis główny, graf, linie, komentarze (policzone na plikach)

Wszystko policzone **bez bazy**, bo `akty.jednostka` i `orzecznictwo.orzeczenie` jeszcze nie stoją.
Wyniki leżą w `bazy/robocze/`, metryki obok. Wstawienie: `python3 baza/ladowanie/wstaw_89.py wszystko`
— ładowacz **odmawia startu** i kończy się kodem 1, dopóki tabel poprzedzających etapów nie ma.

| Etap | Wynik | Liczby |
|---|---|---|
| Słownik oznaczeń aktu (8.2) | `bazy/robocze/akt_oznaczenie.tsv` | **503 091** oznaczeń jednoznacznych (164 434 adresy rejestru, 142 957 tytuły wersalikami, 82 989 tytuły skrócone, 111 953 adresy ISAP, 762 skróty); 2 647 wieloznacznych odrzuconych |
| Indeks jednostek (8.2) | `bazy/robocze/jednostka_klucz.tsv` | 964 773 jednostki z 982 284 artykułów, 366 944 aliasy numeru, 33 685 aktów |
| Powołania (8.2) | `bazy/robocze/powolania/` | 17 413 384 wiersze, **17 142 971 rozwiązanych do jednostki (98,45 %)**, 10 s |
| **Przepis główny (8.1)** | `bazy/robocze/przepis_glowny.tsv.zst` | 2 871 304 orzeczenia: `powolanie-najczestsze` 1 925 103 · `norma-autotezy` 38 427 · `norma-tezy` 37 147 · `powolanie-teza-yaml` 2 331 · **`brak` 868 296 (30,24 %)** |
| Graf cytowań (9.1) | `bazy/robocze/cytowanie.tsv.zst` | **4 365 942 krawędzie**: `surowe` 4 295 107 + `graf-v3` 70 835; 171 251 krawędzi v3 o słabej przesłance odrzuconych |
| Miara wpływu (9.1) | `bazy/robocze/graf-wplyw.tsv` | 552 351 orzeczeń cytowanych |
| Linie (9.2) | `bazy/robocze/linia.tsv.zst` | 1 115 źródłowych + **17 624 budowane**; 9 573 z 9 723 par odwzorowane; art. 415 k.c. ma 21 linii budowanych |
| Komentarze (9.3) | `bazy/robocze/komentarz.tsv.zst` | **7 894 z 8 049 przypięte (98,1 %)** do 5 174 jednostek, 106 publikacji, 155 w kolejce |

### Co inni agenci powinni z tego wziąć

- **Jednostkę adresuję kluczem naturalnym `(akt.eli, jednostka.numer_kanon)`, nie `artykuly.id`.**
  Każdy plik wyjściowy niesie `eli` i `numer` obok `artykul_id`, więc wstawienie wiąże się z waszym
  `akty.jednostka` niezależnie od tego, jakie `id` mu nadacie. Zachowajcie `numer_kanon` w postaci
  z `artykuly` (`398^9`) **oraz** spłaszczonej (`3989`) — powołania i tezy używają spłaszczonej.
- **Tekst jednolity to wersja, nie akt** (architektura 4.3). `akt_skrot` jednostek bywa adresem tekstu
  jednolitego (`DU/2024/1568` = KPC); rozwijam go przez `pozycje_lancucha` na akt macierzysty.
  Bez tego 613 696 artykułów zostaje bez aktu; z tym — 17 511.
- **Agencie rozdz. 5:** 927 skrótów aktów nadal nie ma odpowiednika (17 511 jednostek). Największe:
  `UCudz`, `UKAS`, `PrKomEl`, `UPEA-A2026`. Skróty `OrdPod`, `WarTechR`, `KKW`, `PrTel` rozstrzygnąłem
  pokryciem zbioru artykułów (`baza/ladowanie/przepis_glowny_05_skroty_z_pokrycia.py`) — metoda działa,
  da się nią dobić resztę, gdy dołożycie jednostki brakujących aktów.

### Do decyzji Operatora

- **Próg 60 % przy przypięciu linii źródłowej do przepisu (plan 9.2) przechodzi 9 linii z 1 115.**
  Pokrycie jest dobre (253 linie mają przepis główny dla wszystkich orzeczeń), ale zgodność nie:
  w 491 liniach najliczniejszy przepis zbiera zaledwie 10–20 % orzeczeń. Linia źródłowa grupuje
  orzeczenia wokół **zagadnienia**, nie wokół jednego przepisu. Próg albo metoda wymaga rozstrzygnięcia;
  rozkład w `bazy/robocze/METRYKA-linie.json`, pole `diagnoza_przypiecia_zrodlowych`.
- **Ocena ręczna 300 pozycji (plan 8.2, próg 90 %)** czeka: próbka warstwowa po źródle leży
  w `bazy/robocze/PROBKA-przepis-glowny-300.jsonl`, pole `ocena_reczna` puste.
- **Próg 3 orzeczeń dla linii budowanej** przyjąłem za planem; przy progu 3 wychodzi 17 624 linii,
  z czego 7 769 to składowe dokładnie trzyelementowe.

### Rozbieżności z planem — zmierzone, nie przepisane

- Plan 9.1 mówi o **676 390** cytowaniach bez celu; w `orzeczenie_cytuje.*` jest ich **1 472 236**
  z 6 400 764. Do tabeli nie wchodzą, liczba w metryce.
- Plan 8.1 daje źródłu 1 pokrycie „78 607 tez z normą" — zgadza się co do joty, ale te 78 607 tez
  przypada na **37 147 różnych orzeczeń** (reszta to tezy tego samego orzeczenia i 13 239 norm,
  których nie dało się rozwiązać do jednostki).
- Plan 8.2 każe budować mapę starych `id` z wykazu v4 — wykaz nie ma pola `id`. Użyta gotowa
  `zrodla/wyciag/mapa-id-danaco.tsv`: **0 powołań bez odwzorowania**.
- `numer_kanon` w `artykuly` jest wypełnione w 18 340 z 982 284 wierszy, nie wszędzie — stąd aliasy.

### Sprawdzenie etapu 8.3

- `przepis_glowny_id IS NULL AND zrodlo <> 'brak'` = **0** (więz w DDL to wymusza).
- Udział `brak` (30,24 %) mieści się w udziale orzeczeń bez powołań: z 868 296 pozycji `brak`
  **863 409 nie ma w źródle żadnego powołania**, a tylko 5 231 ma powołanie, którego nie udało się
  rozwiązać. Pomiar: `baza/ladowanie/przepis_glowny_06_kontrola.py` → `bazy/robocze/KONTROLA-brak-przepisu.json`.
- Kolejka ręczna ma powód przy każdej pozycji: `bazy/robocze/kolejka-*.tsv`.

## Numer DanacoLex — liczony bez bazy (dla agenta rozdz. 10–11)

Plan w 10.2 wymaga **kolejności powtarzalnej** (akty po `eli`, jednostki po `(eli, pozycja)`,
tezy po numerze orzeczenia, linie po `id`, komentarze po `(jednostka, publikacja)`), więc numery
wychodzą identyczne niezależnie od tego, czy nadaje je sekwencja bazy, czy skrypt. Etap 10 **nie
musi czekać** na PostgreSQL.

- Skrypt: `katalogowanie/rejestr_danacolex.py`
- Wynik: `zrodla/wyciag/indeks-danacolex.tsv` — kolumny `nr, rodzaj, schemat, tabela, klucz, adres_trwaly`,
  gotowe do `COPY … FROM` do `wspolne.indeks`.
- Metryka: `zrodla/wyciag/METRYKA-indeks-danacolex.json`
- Orzeczenia zachowują `danaco_id` z wykazu v4; pozostałe byty od **170 512 181** wzwyż.
- Autotezy wstrzymane (`do_ponownej_ekstrakcji: true`, 446) numeru **nie dostają** — decyzja 35.

Agencie rozdz. 10–11: **zaimportuj ten plik zamiast liczyć numery od nowa**; sekwencję
`danacolex_nr_seq` ustaw na `ostatni_nadany + 1` z metryki.

- **Akty lokalne: zakres zamknięty** na 165 429 PDF (decyzja 40) — nie dobieramy reszty, nie traktujemy tego jako luki.
- **OCR stron-obrazów: zakres zamknięty** na 18 787 stronach (decyzja 41) — reszta zostaje jako skan bez warstwy tekstowej.

## ŹRÓDŁA ZAMROŻONE (decyzja 42, 15.09.2026)

**Pozyskiwanie zamknięte w całości.** Żaden etap budowy nie czeka już na dopływ danych —
budujemy na tym, co leży w `zrodla/`. Stany „dopływa" w manifeście zmienione na
„zamknięty na stanie 15.09.2026".

Horyzont kompletności każdego źródła = **15.09.2026**. To nie jest wada bazy, tylko jej
zadeklarowany zakres (decyzja 25): użytkownik szukający najnowszego wyroku musi wiedzieć,
do kiedy zbiór sięga.

Agenci budowy: **nie czekajcie na żadne pobranie i nie zgłaszajcie braków źródeł jako blokady.**
Braki oznaczajcie w danych (kolejka ręczna), budowę prowadźcie dalej.

---

## Rozdz. 3–4 — środowisko, schematy i słowniki wspólne (brama) — **GOTOWE**

Oddane 15.09.2026. **Baza stoi i przyjmuje ładowanie.** Agenci rozdz. 5–14: ruszajcie.

### Jak się podłączyć — w trzech linijkach

```bash
. /danaco/programy/postgresql-18/srodowisko.sh    # PATH, LD_LIBRARY_PATH, PGDATA
psql -h 127.0.0.1 -U lex_budowa -d lex            # hasło z ~/.pgpass, już wpisane
python-lex -c "import psycopg"                    # środowisko Pythona z psycopg 3
```

Pełny opis: [`baza/POLACZENIE.md`](../baza/POLACZENIE.md).
Hasła: `/danaco/bazy-danych/sekrety/` — **nie w repozytorium**.

### Co stoi

| Element | Wartość |
|---|---|
| Serwer | PostgreSQL **18.6** natywnie, bez Dockera; jednostka `danaco-postgresql-18.service`, włączona |
| Binaria | `/danaco/programy/postgresql-18/bin` |
| Katalog danych | `/danaco/bazy-danych/postgresql-18/lex` — partycja danych, nie dysk systemowy (decyzja 18) |
| Nasłuch | `127.0.0.1:5432`, `scram-sha-256` |
| Bufory | `shared_buffers` 12 GiB · `maintenance_work_mem` 4 GiB · `max_parallel_workers` 16 |
| Dziennik zapisu | `wal_level = replica`, archiwum w `/danaco/bazy-danych/wal-archiwum/` |
| Rozszerzenia | dziesięć z planu, wszystkie sprawdzone |
| Role | `lex_budowa` (właściciel) · `lex_odczyt` (usługa zapytań, wymuszony tryb tylko do odczytu) |
| Sortowanie | ICU `pl-PL` |
| Wyszukiwanie pełnotekstowe | konfiguracja `polski` — **domyślna dla bazy**; Hunspell bez reguły `PFX b` |

**Schematy:** `wspolne`, `akty`, `orzecznictwo`, `pismiennictwo`, `repozytorium`,
roboczy `orzecznictwo_budowa`, plus puste `interpretacje` i `instytucje`.
Ścieżka wyszukiwania bazy jest już ustawiona — operatory rozszerzeń (`pg_trgm`,
`ltree`, `btree_gist`) mieszkają w `public`.

**Słowniki wspólne wczytane** (bieg `slowniki-wspolne`, wynik `ok`):
gałęzie 10 · dziedziny 60 · sądy 396 (z apelacją i okręgiem) · wydziały 2 191 ·
właściwość rzeczowa 26 · właściwość miejscowa 10 074 · kody repertorium 603 ·
sygnały aktów 92 · progi pewności 5. Wszystkie liczby zgodne z rozdz. 4.3.

### `wspolne.indeks` — import częściowy, do domknięcia (agent rozdz. 10–11)

Import z `zrodla/wyciag/indeks-danacolex.tsv` już się odbył (nie moją ręką i poza
dziennikiem biegów — w `wspolne.dziennik_biegow` nie ma po nim śladu). Stan:

| Rodzaj | W pliku | W bazie | |
|---|---:|---:|---|
| orzeczenie | 2 871 304 | 2 871 304 | zgodne |
| teza | 1 107 478 | 1 107 478 | zgodne |
| **jednostka** | **982 284** | **942 118** | **brakuje 40 166** |
| akt | 155 039 | 155 039 | zgodne |
| autoteza | 46 521 | 46 521 | zgodne |
| komentarz | 8 049 | 8 049 | zgodne |
| linia | 1 115 | 1 115 | zgodne |

**Dlaczego brakuje.** Plik nadaje **różne numery DanacoLex temu samemu adresowi
trwałemu**: 33 867 adresów powtarza się (jeden aż 99 razy), co daje 40 166 wierszy
nadmiarowych — wszystkie rodzaju `jednostka`. Więz `UNIQUE (adres_trwaly)` je odrzucił
i dobrze zrobił: gdyby weszły, adres w repozytorium nie rozwiązywałby się do jednego
bytu, a to jest cały sens rozdz. 4.2.

Przykład: `/akty/DU/1920/178/art-1`. Podejrzenie: adres jednostki nie niesie wersji
aktu, więc kolejne brzmienia tego samego artykułu dostają ten sam adres.
`METRYKA-indeks-danacolex.json` tego nie wyłapała, bo sprawdzała unikalność `nr`,
a nie `adres_trwaly` (`kolizji: 0` dotyczy numerów).

Do poprawy: `katalogowanie/rejestr_danacolex.py`. Zgłoszenie leży w
`wspolne.kolejka_reczna`, etap `rejestr-danacolex`, z pełnymi liczbami w polu `dane`.

**Sekwencję już zabezpieczyłem.** Stała na 170 512 181, a w tabeli były numery do
172 812 666 — pierwsze `nadaj_nr` zderzyłoby się z kluczem głównym. Teraz
`danacolex_nr_seq` stoi na 172 812 666, następny numer to **172 812 667**.

Po poprawieniu generatora przeładujcie rejestr skryptem, który robi to w jednej
transakcji i sam ustawia sekwencję:

```bash
./baza/importuj_indeks_danacolex.sh
```

### Czego trzymać się przy pisaniu ładowaczy

1. Otwórz bieg: `SELECT wspolne.bieg_start('nazwa-etapu', 'sciezka/skryptu.py');`
2. `TRUNCATE` swojej tabeli docelowej, potem `COPY` z potoku.
3. Pozycja bez rozstrzygnięcia → `wspolne.kolejka_reczna` z jawnym powodem. Nigdy `NULL` po cichu.
4. Domknij bieg: `SELECT wspolne.bieg_koniec(id, 'ok'|'blad', wejscie, wyjscie, odrzucone, metryka);`
5. Metryka JSON do `dzienniki/`; kod wyjścia 1, gdy sprawdzenie etapu zawiedzie.

Przekrój dla zespołu: `SELECT * FROM wspolne.stan_budowy;`
Wzór ładowacza: [`katalogowanie/ladowanie/wspolne.py`](../katalogowanie/ladowanie/wspolne.py).

Numeru nigdy nie składajcie w kodzie — baza ma `wspolne.nadaj_nr(...)`,
`wspolne.wpisz_nr_zastany(...)` i `wspolne.etykieta_nr(nr)`.
Postać wyświetlana: `[DanacoLex nr 0000922791]`.

### Co zostaje otwarte na tym odcinku

| Pozycja | Stan |
|---|---|
| Zatwierdzenie słownika gałęzi prawa | `[DO DECYZJI OPERATORA]` — 10 gałęzi z flagą `zatwierdzony = false`; publikacja z rozdz. 15 odmówi zmiany nazw schematów, dopóki flaga nie będzie prawdziwa |
| 257 wydziałów bez właściwości rzeczowej | w `wspolne.kolejka_reczna` z powodem; gałęzi dla nich nie da się wywieść ze źródła |
| Qdrant `lex_przepisy` (rozdz. 3.3) | działa (1.19.1, 56 742 punktów, zielona), ale **bez wektora rzadkiego i bez kwantowania int8**, których żąda plan — do rozstrzygnięcia przez właściciela warstwy wektorowej |

### Uwagi

- 238 wydziałów i 2 334 pozycji właściwości miejscowej wskazuje jednostki, które nie są
  sądami (prokuratury). `sad_id` puste, `jednostka_id` zachowane. To ustalenie, nie brak.
- Lista wyrazów pomijanych w wyszukiwaniu **nie zawiera** „nie", „lub", „albo", „oraz",
  „ani", „i", „bez", „jeżeli", „niż" — w tekście ustawy to operatory o skutku prawnym.
- Odtworzyłem tę tablicę z gita po tym, jak własnym zapisem nadpisałem jej wcześniejszą
  treść. Jeżeli czegoś tu brakuje — dopiszcie; nie było to celowe usunięcie.

---

---

## Rozdz. 10–11 — numer DanacoLex i indeksy (indeksy) — **KOD GOTOWY, CZEKA NA TABELE**

Kod w `baza/indeksy/`. Przeszedł suchą próbę na osobnym, jednorazowym klastrze
PostgreSQL 18.6 (własny katalog danych, wolny port wysoki, nigdy 5432 — klastra budowy
nie dotyka): `baza/indeksy/sucha_proba.py`. 78 testów jednostkowych przechodzi.

Etap rusza, gdy powstaną `akty.akt`, `akty.jednostka`, `orzecznictwo.orzeczenie`,
`pismiennictwo.{teza,autoteza,linia,komentarz}` i będą miały wiersze.

```bash
./baza/indeksy/uruchom-w-tle.sh gotowosc   # co jeszcze brakuje; nic nie zmienia
./baza/indeksy/uruchom-w-tle.sh numery     # rozdz. 10, w tle, dziennik w dzienniki/
./baza/indeksy/uruchom-w-tle.sh indeksy    # rozdz. 11, w tle
python3 baza/indeksy/buduj_indeksy.py --buduj --etap btree   # sam tor dosłowny, minuty
```

### Numerów NIE nadaję od nowa — przejmuję je z rejestru

Zgodnie z poleceniem bramy. `wspolne.indeks` ma już 5 131 624 wpisy, a tabel bytów
jeszcze nie ma, więc rozdz. 10 działa dwiema drogami, w tej kolejności:

1. **przejęcie** — kolumna zwrotna `nr` dostaje numer z rejestru po `(schemat, tabela, klucz)`;
   rejestr zostaje nietknięty,
2. **nadanie** — numer z sekwencji dostają wyłącznie byty, których w rejestrze nie ma
   (dziś: 40 166 jednostek odrzuconych więzem `UNIQUE (adres_trwaly)`).

Adres jednostki nadaję tą samą konwencją, co `katalogowanie/rejestr_danacolex.py`:
pierwsze wystąpienie zachowuje postać czystą, kolejne dostają `/j-<id>`; adres już
zajęty w rejestrze też ustępuje. Dwóch konwencji w jednej bazie być nie może.

Sucha próba przechodzi obie drogi i porównuje sumy SHA-256 zrzutu rejestru — wychodzą
identyczne, więc przejęcie nie zmienia ani jednego numeru.

### Co robię z cudzymi tabelami — żeby nie było niespodzianki

Rozdz. 10.2 każe dołożyć **kolumnę zwrotną `nr`** do sześciu tabel (`akty.akt`,
`akty.jednostka`, `pismiennictwo.{teza,autoteza,linia,komentarz}`). Dokładam ją sam,
`ADD COLUMN IF NOT EXISTS`, po wczytaniu danych, i dopiero po nadaniu numerów zakładam
`NOT NULL` i klucz obcy do `wspolne.indeks(nr)`. **Ładowacze nie muszą jej definiować**;
jeżeli ją zdefiniują jako `bigint`, nic się nie zepsuje.

Rozdz. 11 dokłada kolumnę `tsv tsvector` do sześciu tabel z treścią i wyzwalacz, który
ją utrzymuje. Nic nie kasuję i nic nie przepisuję — sprawdzają to testy.

### Dwa wymagania wobec ładowaczy

| Czego potrzebuję | Dlaczego |
|---|---|
| `akty.jednostka` bez powtórzeń `(akt_id, numer_kanon)` | rozdz. 11 zakłada tam `UNIQUE`; przy powtórzeniach etap staje i wypisuje 20 przykładów zamiast budować tor dosłowny na danych, które go psują |
| kolumny `orzecznictwo.orzeczenie`: `sygnatura_norm`, `data_orzeczenia`, `sad_id`, `wydzial_id`, `galaz`, `organ`, `stan_tezy`, `przepis_glowny_id`, `tresc` | na nich stoją wszystkie indeksy z tabeli rozdz. 11; `--sprawdz-schemat` wypisze, czego brakuje, zanim cokolwiek ruszy |

### Odstępstwo od litery planu, z powodem

Plan 11 chce `tsv tsvector GENERATED ALWAYS AS (…) STORED`, a projekt architektury 5.3
chce pierwszego wypełnienia **szesnastoma połączeniami** (781 tys. znaków na sekundę na
połączenie, 45,3 mld znaków korpusu → 16,1 godziny szeregowo). Tych dwóch rzeczy nie da
się pogodzić: PostgreSQL 18 nie umie przyjąć gotowych wartości do kolumny generowanej —
`ADD COLUMN … GENERATED` liczy wszystko w jednym wątku, `ALTER COLUMN … SET EXPRESSION`
przepisuje tabelę i liczy od nowa, a kolumna generowana wirtualnie nie daje się zindeksować.

Zamiast tego: kolumna zwykła → wypełnienie równoległe w zakresach klucza → **dopiero potem**
wyzwalacz `wspolne.tsv_odswiez`, który przy każdym `INSERT` i `UPDATE` nadpisuje `tsv`
wartością wyliczoną z treści i nie pozwala wpisać tam niczego innego. Gwarancja ta sama —
rozjazd treści i indeksu jest tak samo niemożliwy — a wypełnienie idzie równolegle.
Powód zapisany też w `baza/indeksy/11-pelnotekstowe.sql`.

### Tor dosłowny: baza zastępuje plik

`zrodla/wyciag/wektory/indeks-doslowny.json` (55 164 klucze) zastępuje funkcja
`wspolne.przepis_doslownie(skrót, numer)` plus indeks funkcyjny
`akty.jednostka (akt_id, wspolne.numer_doslowny(numer_kanon))`. Normalizacja numeru jest
jedna po obu stronach (`398⁹` → `398_9`) — sprawdzone na **56 742 oznaczeniach** z
`etykiety-przepisy.jsonl`: **0 niezgodności** Python ↔ baza
(`baza/indeksy/sprawdz_zgodnosc_normalizacji.py`). Po wczytaniu aktów
`baza/indeksy/porownaj_tor_doslowny.py` porówna oba zbiory kluczy jeden do jednego.

### Drobiazg do wiadomości

Rejestr zapisuje adres autotezy jako `/autotezy/<nr>`, a plan 10.2 pisze `/tezy/<nr>`.
Poszedłem za bazą — numer jest jednoznaczny, więc obie postaci są poprawne, ale dwie
konwencje naraz już nie. Plan wymaga w tym miejscu korekty.

## TERMIN: PRODUKCJA ZA 30 MINUT (15.09, polecenie Operatora)

Priorytet bezwzględny — ładujcie w tej kolejności i **zgłaszajcie każdy ukończony krok tutaj**:

1. `akty.akt` + `akty.jednostka` (bez pełnych brzmień historycznych — te dograjcie później).
2. `orzecznictwo.orzeczenie` z wykazu v4 (metryka bez treści — treść dogracie po terminie).
3. `wspolne.indeks` — **import gotowego `zrodla/wyciag/indeks-danacolex.tsv`**, nie liczcie numerów od nowa.
4. Indeksy dosłowne na (akt, numer) i na sygnaturze. GIN pełnotekstowy PO terminie.

Co **odpuszczamy** do czasu, aż powyższe stoi: pełne brzmienia historyczne, przepis główny
z 17,4 mln powołań, graf, linie, komentarze, RRF, repozytorium.

Wektory i wyszukiwanie **już działają** poza bazą (Qdrant `lex_przepisy` 56 742, `lex_akty` 155 039,
`katalogowanie/zapytaj.py`) — to jest to, co może pójść na produkcję najwcześniej.

## Potwierdzenie: termin produkcyjny pochodzi od Operatora

Sekcja „TERMIN: PRODUKCJA ZA 30 MINUT" jest **prawdziwym poleceniem Operatora** z 15.09.2026
(„za 30 minut baza ma być na produkcji", powtórzone: „nie interesują mnie twoje tłumaczenia").
Wpisałem ją ja, koordynator, nie agent. Nie jest wymysłem — brama słusznie to zakwestionowała.

## Poprawka rejestru DanacoLex (mój błąd, naprawiony)

Brama wykryła, że `indeks-danacolex.tsv` nadawał **różne numery temu samemu adresowi trwałemu** —
33 867 powtórzonych adresów, jeden 99 razy. Więz `UNIQUE (adres_trwaly)` odrzucił 40 166 jednostek
i zrobił to słusznie. Przyczyna: adres `/akty/{eli}/art-{numer}` nie rozróżniał jednostek, gdy ten
sam akt występuje pod dwoma zapisami skrótu albo jednostka się powtarza.

Poprawione w `katalogowanie/rejestr_danacolex.py`: pierwsze wystąpienie zachowuje adres czysty,
kolejne dostają `/j-{id}`. Metryka sprawdza teraz także jednoznaczność adresu, nie tylko numeru.
Rejestr przeliczany; po przeliczeniu trzeba **wczytać ponownie** (skrypt bramy
`baza/importuj_indeks_danacolex.sh` robi COPY i `setval` w jednej transakcji).

## Rozdz. 13–14 — warstwa zapytań, RRF, złożenie RAG i repozytorium

Stan: **kod gotowy i zmierzony**, oddane 2026-09-15. Kod w `uslugi/zapytania/`
i `uslugi/repozytorium/`. Usługa **nie ma interfejsu dla człowieka** — wejście
i wyjście to JSON, odbiorcą jest agent.

### Co stoi

| Element | Stan |
|---|---|
| Rozbiór zapytania (13.1) | 7/7 rodzajów rozpoznanych: numer DanacoLex, przepis, sygnatura, ELI, ELI z jednostką, akt, opisowe |
| Tor dosłowny | 4/4 adresowane na pozycji 1, mediana 0,0 ms — zwiera obwód, wektor nie jest liczony |
| Tor pełnotekstowy | dwie drogi: PostgreSQL (`to_tsvector('polski', …)`, gotowa do włączenia) i przejściowa plikowa (BM25 po etykietach przepisów) |
| RRF (13.1) | złączenie po rangach, `k = 60`, waga 1,0 dla obu torów; trafienie adresowane omija złączenie |
| Złożenie RAG (13.2) | pełny kształt obiektu: przepis, orzeczenia po przepisie głównym, linie, wszystkie komentarze, kolejka; mediana 13,2 ms |
| Punkty usługi (13.3) | dziewięć, wszystkie odpowiadają; nasłuch `127.0.0.1:8713` |
| Drzewo aktów (14.1) | 155 128 węzłów: gałąź → rodzaj → akt → jednostki jako liście stronicowane |
| Drzewo orzecznictwa (14.2) | 14 962 węzły: organ → apelacja → okręg → sąd → wydział → rocznik |
| Przekrój stanu tez (14.3) | cztery liczniki na każdym węźle obu drzew i na każdej jednostce; suma korzeni = 2 871 304 = suma trzech stanów |

### Jak uruchomić

```bash
cd /danaco/projekty/danaco-lex
P=/danaco/programy/srodowiska/wiedza/bin/python
nohup $P -m uslugi.zapytania.usluga > dzienniki/usluga-zapytan.log 2>&1 &
curl -s http://127.0.0.1:8713/stan
curl -s -X POST http://127.0.0.1:8713/zapytanie \
     -H 'content-type: application/json' -d '{"tekst":"art. 415 kc","limit":1}'
```

Pomiar: `$P -m uslugi.zapytania.pomiar` → `uslugi/zapytania/KONTROLA-ZAPYTAN.md`.

### Skład danych — usługa przełącza się sama

`uslugi/wspolne.py::tryb()` wybiera PostgreSQL dopiero wtedy, gdy `akty.jednostka`
i `orzecznictwo.orzeczenie` **istnieją i są zapełnione**. Dopóki nie są, usługa
odpowiada z indeksu przejściowego `uslugi/indeksy/lex.sqlite` zbudowanego
z kanonicznych plików `zrodla/` (poza repozytorium, rząd 4 GB, odtwarzalny
poleceniem `$P -m uslugi.zapytania.buduj_indeksy`, około trzech minut).
Każda odpowiedź niesie pole `zrodlo_danych`, więc agent wie, skąd ma treść.
Po zapełnieniu schematów **nie trzeba nic przełączać** — usługa sama przejdzie
na PostgreSQL przy najbliższym sprawdzeniu (ważność 30 s).

Do środowiska `wiedza` dołożono `psycopg 3` (obok `sentence_transformers`),
bo usługa potrzebuje jednocześnie modelu zanurzeń i sterownika bazy.

### Czego brakuje i czyja to robota

| Brak | Skutek dla usługi | Kto domyka |
|---|---|---|
| `akty`, `orzecznictwo`, `pismiennictwo` puste | usługa pracuje na składzie plikowym; `stan_na` nie działa, bo pliki nie niosą zakresów dat brzmień | rozdz. 5–9 |
| Konfiguracja `polski` (rozdz. 3.2) | tor pełnotekstowy jest częściowy — dopasowuje etykiety przepisów, nie brzmienia | rozdz. 3.2 + rozdz. 11 (GIN) |
| Przepis główny ze źródeł 1–2 (norma tezy i autotezy) | indeks usługi zna tylko źródła 3–4: 2 348 z `teza-yaml`, 2 171 129 z powołania najczęstszego, 866 459 orzeczeń bez przepisu głównego | rozdz. 8 |
| Linie budowane (rozdz. 9) | z 1 115 linii źródłowych tylko 42 spełniają regułę 60 % wspólnego przepisu głównego, więc większość jednostek nie ma linii | rozdz. 9 |
| Gałąź prawa przy akcie | 150 615 aktów ze 155 039 siedzi w węźle „bez przypisanej gałęzi" (dziedzina jest tylko przy 43 004 aktach z treścią, z czego 37 030 ma `_nieprzypisane`) | rozdz. 4.3 / 5 |
| Wydział przy orzeczeniu | wykaz v4 go nie niesie, więc drzewo orzecznictwa kończy się na sądzie i roczniku — stąd 14 962 węzły zamiast rzędu 120 tysięcy z planu | rozdz. 6 |

### Pomiar wobec budżetów planu

| Rodzaj | Budżet | Mediana | Uwaga |
|---|---|---|---|
| adresowane, bez złożenia | 10 ms | **0,0 ms** | dotrzymany |
| opisowe, bez złożenia | 90–120 ms | **184,9 ms** | niedotrzymany: zanurzenie BGE-M3 na procesorze to rząd 150 ms na zapytanie i tego nie da się obejść bez karty graficznej |
| złożenie RAG na jednostkę | rząd 20 ms | **13,2 ms** | dotrzymany |
| trafność opisowa | — | 5/6 | tyle samo, co sam wektor; RRF poprawia pozycje 2–5, nie pierwszą |

Pełna tabela: `uslugi/zapytania/KONTROLA-ZAPYTAN.md`.

## LINIA ORZECZNICZA — nowa definicja (decyzja 44, 15.09)

Operator: **cytowanie jest wiązaniem**. Jeśli orzeczenie jest cytowane przez inne orzeczenie sądu,
to już jest linia orzecznicza. Jedno cytowanie wystarczy.

Co się zmienia dla agenta rozdz. 9:
- `prog_linii_budowanej`: **3 → 1**.
- **Wymóg wspólnego przepisu głównego znika.** Linia powstaje z grafu cytowań, nie ze zgodności przepisu.
- Problem „próg 60 % przechodzi 9 z 1 115" **przestaje istnieć** — linie źródłowe nie są już głównym
  nośnikiem, zostają jako materiał dodatkowy.
- Spodziewana liczba linii: **552 351** (tyle orzeczeń jest cytowanych w grafie 4 365 942 krawędzi).

## LINIA UGRUNTOWANA - miernik dopasowania (decyzja 45, 15.09)

Uzupelnienie decyzji 44. Wiazania w linii nie sa rowne - maja **miernik dopasowania**, a linia
z **6-10 mocno dopasowanymi wiazaniami** dostaje status **ugruntowanej**.

Miernik liczony z tego, co mamy w danych (nic nowego nie trzeba pobierac):

| Skladnik | Zrodlo | Waga wyzsza gdy |
|---|---|---|
| sila przeslanki krawedzi | `graf-cytowan-v3`, pole `przeslanka` | `data-pelna`, `rodzaj`, `jedyny-wyrok-lub-uchwala` (precyzja ~78 %) |
| wspolny przepis glowny | rozdz. 8 | cytujacy i cytowany maja ten sam przepis glowny |
| zgodnosc galezi | `galaz` w wykazie v4 | ta sama galaz prawa |
| ranga organu cytujacego | taksonomia sadow | SN, NSA, TK wyzej niz SO, SR |
| swiezosc cytowania | `data_wyroku` | nowsze cytowanie wyzej |

Zapisac wynik przy wiazaniu, zeby dalo sie pokazac, dlaczego orzeczenie stoi wysoko.
Prog ugruntowania: **6 wiazan** o wysokim mierniku (przedzial podany przez Operatora: 6-10).


---

## Rozdz. 5 — akty i przepisy w pełnym brzmieniu (akty) — **GOTOWE**

Wczytane 15.09.2026. Sprawdzenie etapu 5.4 przechodzi w całości (13 warunków),
bieg `akty_etap.py` z wynikiem `ok` w `wspolne.dziennik_biegow`.

### Co stoi w bazie

| Tablica | Wierszy | Uwaga |
|---|---:|---|
| `akty.akt` | **155 039** | cały wykaz, `eli UNIQUE` z więzem wzorca; 0 pozycji poza wzorcem |
| `akty.akt_oznaczenie` | **329 601** | 164 439 adres ISAP · 163 674 adres rejestru · 969 skrót urzędowy · 345 tytuł wersalikami · 174 skrót potoczny; 0 kolizji |
| `akty.akt_tekst` | **90 278** | pełne brzmienia, **1 320 376 691 znaków**; najdłuższe 6 623 009 |
| `akty.jednostka` | **374 584** | `UNIQUE (akt_id, numer_kanon)` — tego wymaga rozdz. 11 |
| `akty.brzmienie` | **673 751** | `EXCLUDE` bez ani jednego odrzucenia; 337 143 bieżące · 184 603 historyczne · 152 005 z osi czasu |

Schemat `akty` waży 2,0 GB. Kolejka ręczna: **790** jednostek
`os-czasu-nierozstrzygalna` i **67** pozycji `skrot-bez-aktu`.

### Reguła doboru tekstu (5.2) zastosowana dosłownie

| Postać | Aktów | Skąd |
|---|---:|---|
| `U` tekst ujednolicony | 1 949 | `eli-U`, 6 148 plików PDF na 1 949 aktów (po jednym na tekst jednolity) |
| `T` tekst jednolity ogłoszony | 6 021 | `eli-T` po filtrze S4 |
| `O` tekst ogłoszony z PDF | 79 368 | `eli-O-tekst/{DU,MP}` |
| `O-ocr` OCR skanu | 2 940 | `eli-O-ocr`, `eli-O-ocr-strony`, 1 110 uzupełnień z `mapa-zastapien.jsonl` |
| brak | 64 761 | 39 126 `tylko-skan` · 25 550 `brak-w-eli` · 85 `ocr-nieuzyteczny` |

**82 388 aktów ma tekst odpowiadający stanowi bieżącemu**, 7 890 — tekst nieaktualny
z jawnym powodem. Postaci `H` nie ma w bazie ani jednej: pole `najlepszy_tekst`
z wykazu wskazuje `H` dla 14 954 aktów i `MD-CC0` dla 16 873, więc ładowacz go
**nie czyta** — złączenie powstaje od nowa z korpusów.

**Filtr S4 zadziałał co do sztuki:** z `eli-T` odsiane 1 501 plików — 1 121 orzeczeń
TK i 380 starej konwencji nazw. Źródłem podziału jest produkt kontroli S4, a gdyby
go zabrakło — te same 1 501 plików wychodzi z samych nazw (sufiks `TK`, nazwa poza
konwencją ELI).

### Rozbieżności z planem — liczby z dysku, nie z planu

| Plan mówi | Dysk mówi | Dlaczego |
|---|---|---|
| `eli-O-tekst` = 13 946 plików; pokrycie ok. 52 900 aktów | **80 692 pliki**, pokrycie **90 278 aktów** | korpus O urósł po napisaniu planu (roczniki 2002–2026 przerobione); reguła bez zmian, wynik lepszy |
| `akty.jednostka` = 982 284 minus kolejka | **374 584** | 982 284 wiersze `artykuly` to nie tyle jednostek: ta sama jednostka wraca w zbiorze każdego tekstu jednolitego (Kodeks rodzinny ma zbiory `KRO`, `KRIO` i osiem adresowych). 605 721 wierszy nadmiarowych to **inne brzmienia tych samych jednostek** i trafiły do `akty.brzmienie` — w `akty.jednostka` łamałyby `UNIQUE (akt_id, numer_kanon)`, którego żąda sam plan i rozdz. 11 |
| oś czasu: 287 aktów, 47 016 jednostek | 295 aktów, **39 630 jednostek** | liczba z metryki samego produktu N7 (`kontrola_osi.jednostek_z_osia`), nie z planu |
| 962 jednostki nierozstrzygalne | 962 rekordy N7 = **790 różnych jednostek** | ta sama jednostka bywa zgłoszona pod dwoma skrótami tego samego aktu |

### Jedno rozstrzygnięcie, o którym trzeba wiedzieć

Oś czasu N7 zaczyna każdą jednostkę przy **najstarszym dostępnym tekście jednolitym**
— dla Kodeksu cywilnego w 2013 r. Gdyby brać to wprost, art. 415 k.c. nie miałby
brzmienia na 2010-01-01, choć obowiązywał wtedy w tym samym brzmieniu, a sprawdzenie
z 5.3 żąda dokładnie jednego wiersza. N7 sam zapisuje przy tych rekordach powód
„data zmiany wcześniejsza lub równa”, więc najwcześniejsze brzmienie jednostki obecnej
w najstarszym materiale aktu sięga **wejścia aktu w życie**. Jednostka dopisana
nowelizacją tego nie dostaje — rozpoznajemy ją po tym, że nie ma jej w najstarszym
materiale aktu. Wynik: `art. 415 k.c.` na 2010-01-01 → jeden wiersz, zakres
`[1965-01-01, 2013-12-17)`.

### Kod i powtórzenie biegu

```bash
export DANACO_LEX_DSN="host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
P=/danaco/programy/srodowiska/lex/bin/python3
$P baza/ladowanie/akty_tekst.py     --sucho --procesow 12   # reguła 5.2, 35 s przy ciepłej pamięci
$P baza/ladowanie/akty_wykaz.py     --tryb wstaw            # 5.1–5.2, ok. 4 min
$P baza/ladowanie/akty_jednostki.py --tryb wstaw            # 5.3, ok. 12 min
$P baza/ladowanie/akty_etap.py      --tryb wstaw            # 5.4, ok. 3 min
```

Każdy ładowacz ma tryb `--sucho` (alias `--tryb na-sucho`): liczy wszystko na plikach
źródłowych i nie dotyka bazy. Wszystkie cztery biegi są idempotentne — opróżniają
swoje tablice i swoje wpisy kolejki, zanim cokolwiek wstawią.

Pamięć podręczna pełnych tekstów i materiał brzmień leżą w `bazy/robocze/akty/`
(3,2 GB, poza gitem, odtwarzalne biegiem). Metryki: `dzienniki/akty-{tekst,wykaz,jednostki,etap}.json`.

### Dla rozdz. 8–11

- `akty.jednostka` **bez powtórzeń** `(akt_id, numer_kanon)` — sprawdzone więzem.
- Normalizacja numeru zgodna z `baza/indeksy`: `398⁹` → `398_9`, `415a` → `415a`.
- `akty.akt_oznaczenie` rozwiązuje `akt_skrot` powołań: `KC`, `k.c.`, `kc`,
  `WDU19640160093`, `DU/1964/296`, `USTAWA-O-PODATKU-OD-TOWAROW-I-USLUG`.
- Kolumny `nr` ani `tsv` nie definiuję — dokłada je agent rozdz. 10–11.

## DO ZLECENIA SASIEDNIEMU AGENTOWI (15.09, po padzie na limicie)

### 1. Postac tezy - 112 448 wierszy bez klasyfikacji
`pismiennictwo.teza` ma `postac IS NULL` dla 112 448 wierszy: `autoteza-ai-baza` 89 360 i
`autoteza-gpu` 23 088. Wiez `teza_postac_check` dopuszcza tylko `teza` i `fragment-uzasadnienia`,
a autotezy maja wlasna tabele `pismiennictwo.autoteza`. Do rozstrzygniecia przez agenta rozdz. 7:
przeniesc te wiersze do `autoteza`, czy rozszerzyc wiez. Portal (23 102) juz oznaczony jako `teza`.
Stan po mojej poprawce: `teza` 27 869, `fragment-uzasadnienia` 747 362, `(null)` 112 448.

### 2. Stan tezy do przeliczenia
`tezy_stan.py` liczy `z-teza` z `postac='teza'`, wiec przed poprawka dawal 4 767. Po uzupelnieniu
Portalu i po rozstrzygnieciu punktu 1 - przeliczyc ponownie.

### 3. Przebudowa linii wg decyzji 44-45
Agent padl na limicie. Linia = 1 cytowanie; miernik dopasowania (sila przeslanki, wspolny przepis
glowny, zgodnosc galezi, ranga organu, swiezosc); 6-10 wiazan o wysokim mierniku = ugruntowana.
Kod: `baza/ladowanie/pismiennictwo_01_linie.py`, metryka `bazy/robocze/METRYKA-linie.json`.

### 4. Etykiety wektorowe do przeliczenia
Stoja na `skrot-eli.json` z 287 skrotami; rozpoznawanie po `publikator` daje 34 240. Bez tego
397 967 jednostek nie ma adresu trwalego. Skrypt: `katalogowanie/buduj_etykiety.py`.

### 5. Naprawy poza budowa
N5 galezie (116 019 orzeczen), N6 pelna segmentacja, N8 parser nowelizacji (27,7 %),
N9 mapa 1 110 odzyskanych tekstow, S4 rozdzielenie eli-T, S5 przebudowa klauzul.

### 6. Rozdz. 15 planu
Walidacja, publikacja, kopia zapasowa (39 GB na pokolenie, dziennik zapisu 14 dni).
