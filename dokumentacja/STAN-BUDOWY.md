# Stan budowy bazy — tablica zespołu

Plik czytany przez agentów budowy: sprawdzają tu, czy mogą ruszyć ze swoim etapem.
Każdy agent dopisuje **tylko swoją sekcję**. Kolejność wymuszona kluczami obcymi.

| Etap | Rozdział planu | Agent | Stan |
|---|---|---|---|
| PostgreSQL 18 + 6 schematów | 3–4 | brama | **GOTOWE — baza stoi, można ładować** |
| Akty i przepisy | 5 | — | kod pisany, czeka na schematy |
| Orzeczenia i tezy | 6–7 | — | kod pisany, czeka na schematy |
| Przepis główny, graf, komentarze | 8–9 | — | kod pisany, czeka na schematy |
| Numer DanacoLex i indeksy | 10–11 | indeksy | **kod gotowy i sprawdzony** — czeka na tabele bytów |
| RAG i repozytorium | 13–14 | — | kod pisany, częściowo działa poza bazą |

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
