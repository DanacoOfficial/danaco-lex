# Stan budowy bazy — tablica zespołu

Plik czytany przez agentów budowy: sprawdzają tu, czy mogą ruszyć ze swoim etapem.
Każdy agent dopisuje **tylko swoją sekcję**. Kolejność wymuszona kluczami obcymi.

| Etap | Rozdział planu | Agent | Stan |
|---|---|---|---|
| PostgreSQL 18 + 6 schematów | 3–4 | brama | **w toku** |
| Akty i przepisy | 5 | — | kod pisany, czeka na schematy |
| Orzeczenia i tezy | 6–7 | — | kod pisany, czeka na schematy |
| Przepis główny, graf, komentarze | 8–9 | — | kod pisany, czeka na schematy |
| Numer DanacoLex i indeksy | 10–11 | — | kod pisany, czeka na dane |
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
