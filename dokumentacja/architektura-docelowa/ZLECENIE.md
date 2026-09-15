# Zlecenie: architektura docelowa bazy wiedzy prawnej Danaco LEX

Zlecenie Operatora z 14.09.2026. Ten sam tekst otrzymuje każdy zespół projektowy.

## 1. Cel

Na podstawie istniejącej bazy LEX, doświadczeń rynkowych, dostępnych źródeł prawnych,
najlepszych światowych praktyk budowy baz wiedzy prawnej i aktualnych możliwości
technologicznych zaprojektuj najbardziej zaawansowaną technologicznie bazę wiedzy
prawnej w Polsce — przewyższającą obecne rozwiązania rynkowe trafnością, semantyką,
szybkością i jakością wyszukiwania.

## 2. Założenia strategiczne

- Priorytetem nie jest największa liczba wyników, lecz **jak najmniejsza liczba wyników
  przy maksymalnej trafności**.
- Docelowa trafność wyszukiwania ma przekraczać **99 %**.
- System rozumie znaczenie zapytania, a nie tylko słowa kluczowe.
- W systemie działa **aktywny agent AI**, który analizuje intencję użytkownika, samodzielnie
  wyszukuje zasoby, klasyfikuje wyniki, odrzuca mniej istotne i zwraca najtrafniejsze
  odpowiedzi. Działa jako inteligentny asystent prawny, nie jako klasyczna wyszukiwarka.

**Obowiązek rzetelności przy progu 99 %:** zdefiniuj, co dokładnie ten próg znaczy
(metryka, poziom — dokument, przepis, odpowiedź agenta — głębokość wyników, zbiór testowy,
kto ocenia trafność), jak będzie mierzony i jak zbudować zbiór kontrolny. Oceń uczciwie,
czy i w jakich warunkach jest osiągalny. Nie deklaruj osiągnięcia progu bez podstawy
pomiarowej. Punkt odniesienia z systemu zastanego: recall@10 0,528–0,613.

## 3. Model aktualizacji danych

Baza jest stale aktualizowana wyłącznie ze zweryfikowanych źródeł:

1. raz w tygodniu pobranie danych ze źródeł;
2. import do repozytorium roboczego (staging);
3. automatyczna i ręczna walidacja spójności danych;
4. weryfikacja poprawności powiązań;
5. publikacja na produkcji dopiero po pozytywnej weryfikacji.

Wskaż najlepszą architekturę procesu ETL/ELT i zarządzania aktualizacjami.

## 4. Architektura logiczna danych

Rozmiar przekracza 100 GB; preferowana jest architektura z odrębnych modułów/baz,
łatwa w modernizacji i zarządzaniu.

**Baza 1 — Akty prawne:** ustawy, rozporządzenia, kodeksy, akty wykonawcze, akty lokalne.
Wymagania: pełne wersjonowanie historyczne; dostęp do każdej historycznej wersji przepisu;
porównywanie zmian między wersjami; przejście od pierwszej wersji przepisu do aktualnego
brzmienia. Każdy akt ma powiązania do orzecznictwa, komentarzy, linii orzeczniczych
i instytucji powiązanych.

**Baza 2 — Orzecznictwo:** sądy powszechne, SN, NSA, TK, TSUE, inne źródła orzecznicze.
Wymagania: brak wersjonowania; orzeczenia nie tracą ważności; docelowo do każdego
orzeczenia automatyczne tezy (Auto-Tezy AI); streszczenia eksperckie; automatyczna
klasyfikacja tematyczna.

**Baza 3 — Komentarze:** komentarze autorskie, opracowania eksperckie, analizy, publikacje
powiązane z aktami i orzeczeniami. Powiązana z aktami, orzecznictwem i liniami orzeczniczymi.

**Baza 4 — Instytucje:** sądy, komornicy, prokuratury, urzędy, organy administracyjne,
inne podmioty. Dane: adresy, kontakt, właściwość miejscowa i rzeczowa, identyfikatory.

**Linie orzecznicze — budowane automatycznie.** Kryteria: liczba cytowań, częstotliwość
cytowania sygnatur, kierunek powiązań między orzeczeniami, siła wpływu orzeczenia na
kolejne rozstrzygnięcia. Po wybraniu orzeczenia użytkownik widzi: które orzeczenia je
cytują, jak często, które są z nim najsilniej powiązane. Hierarchia linii wynika
z trafności i znaczenia orzeczeń, nie z chronologii.

## 5. Pytania technologiczne — odpowiedz na każde wprost

1. Jaki silnik bazodanowy jest optymalny.
2. Jedna baza czy architektura wielu baz.
3. Jak przechowywać relacje między aktami, orzeczeniami i komentarzami.
4. Jak realizować indeksowanie.
5. Jak realizować wyszukiwanie semantyczne.
6. Jak realizować wyszukiwanie hybrydowe.
7. Jak realizować rankingi trafności.
8. Jak realizować wersjonowanie aktów prawnych.
9. Jak realizować budowę linii orzeczniczych.
10. Jak realizować aktualizacje tygodniowe.
11. Jak zapewnić skalowalność dla zbioru ponad 100 GB.
12. Jak zapewnić dalszą rozbudowę bez przebudowy całej architektury.

## 6. Wektorowanie — wymóg obowiązkowy, niepodlegający zmianie

Przyjmij jako założenie projektowe, że poniższy sposób wektorowania został zweryfikowany
praktycznie i daje najwyższą trafność. Każdy wektor składa się **wyłącznie** z:

- numeru artykułu,
- numeru aktu prawnego,
- maksymalnie 100 znaków rozwinięcia tytułu aktu prawnego, którego dotyczy dane
  orzeczenie lub dokument.

Łączna długość tekstu wejściowego do embeddingu — około 150 znaków. Zaprojektuj
architekturę wyszukiwania semantycznego przy tym właśnie modelu.

**Nie proponuj zmiany tej zasady.** Masz natomiast obowiązek rzetelnie opisać jej skutki
dla projektu — w szczególności to, co wynika z faktu, że wszystkie dokumenty przypięte do
tego samego przepisu otrzymują identyczny tekst wejściowy — i pokazać, jak architektura
te skutki obsługuje **bez łamania zasady** (np. przez to, co dzieje się przed wektorem
i po nim w potoku zapytania).

## 7. Oczekiwany format odpowiedzi

1. Proponowana architektura.
2. Uzasadnienie wyboru technologii.
3. Struktura baz danych (schematy, kluczowe tabele, klucze, ograniczenia).
4. Architektura indeksowania.
5. Architektura wyszukiwania semantycznego (w tym agent AI i potok zapytania).
6. Proces aktualizacji danych (ETL/ELT, staging, walidacja, publikacja, wycofanie).
7. Model budowy linii orzeczniczych.
8. Analiza zalet i wad rozwiązania.

Dodatkowo: odpowiedzi wprost na 12 pytań z punktu 5, definicja i metoda pomiaru progu 99 %,
założenia sprzętowe, ryzyka, plan wdrożenia etapami.

**Oznaczaj pochodzenie każdej liczby:** `[pomiar własny]`, `[pomiar: PROJEKT-ARCHITEKTURY-BAZY]`,
`[dane z dysku]`, `[źródło zewnętrzne: odnośnik]`, `[szacunek]`. Weryfikator będzie te liczby
sprawdzał.

---

## 8. Kontekst faktyczny — stan na 14.09.2026

### Serwer i ograniczenia

- `danaco-server`: Ubuntu 26.04, 24 wątki, 62 GiB RAM, **brak GPU**, `/danaco` 937 GB
  (665 GB wolne). Dysk systemowy `/` ma 9,6 GB — **nic tam nie zapisujesz**.
- Przeciążenie wątkami zmierzone: wektor zapytania 73,7 ms przy 16 wątkach, 1 728 ms przy 24.
- Qdrant działa na `127.0.0.1:6333` (kolekcja `pamiec_danaco` — nie dotyczy LEX).
  PostgreSQL nie jest zainstalowany. Docker dostępny przez sudo.
- Zainstalowane narzędzia i modele: `/context/rejestr/*.yaml` (m.in. `modele-ai.yaml`,
  `srodowiska-pythona.yaml`). Nie rób rozpoznania dysku — czytaj rejestr.
- Środowisko produkcyjne nie jest przesądzone — założenia sprzętowe podaj jawnie.
- **Generowanie tez (Auto-Tezy AI) Operator przewiduje na wynajmowanym vGPU**, nie na tym
  serwerze. Dotyczy to w pierwszej kolejności tez Portalu Orzeczeń do ponownego wytworzenia:
  3 592 pozycji z treścią „brak"/„nietezowane" oraz ok. 13 385 (30 %) tez krótszych niż
  40 znaków, które są rozstrzygnięciami, a nie tezami. Uwzględnij to w procesie i kosztach.
- Modele Claude, jeśli je rekomendujesz: Opus 5 `claude-opus-5`, Sonnet 5 `claude-sonnet-5`,
  Haiku 4.5 `claude-haiku-4-5-20251001`, Fable 5.1 `claude-fable-5-1`. Uwzględnij poufność
  zapytań użytkowników i koszt.

### Materiał i jego rozmiar

| Zbiór | Liczba |
|---|---|
| orzeczenia — wykaz | 3 027 565 pozycji; 2 726 832 po odjęciu 300 733 duplikatów |
| treść orzeczeń | ok. 52 GB, mediana 8 904 znaki |
| interpretacje podatkowe (nie orzeczenia) | 198 254 |
| akty — łańcuchy tożsamości | 155 039 (z 164 434 pozycji rejestru ELI); 35 302 z tekstem odpowiadającym stanowi bieżącemu |
| wersje aktów | 222 774; KPC ma 317 brzmień |
| jednostki redakcyjne (przepisy) w wyciągu | 982 284 |
| powiązania orzeczenie–przepis | 17 413 384 |
| tezy zebrane | 1 073 638 (jakość sporna — patrz raporty kontroli) |
| komentarze | 3 378 z 47 publikacji; brak KSH, KRO, KP |
| linie orzecznicze zastane | 1 115, powiązania 9 723 |
| instytucje | 396 sądów, 2 191 wydziałów, słownik 26 właściwości rzeczowych |
| skany bez czytelnej treści | 123 066 aktów (OCR bezużyteczny) |
| akty lokalne | **brak źródła na dysku** |

### Ustalenia, które zmieniają budowę

1. Baza zastana stała na tekście ogłoszonym (HTML z ELI), nie ujednoliconym — KC figurował
   z brzmieniem z 1964 r. Nowa baza ma stać na tekstach U i T.
2. Brzmień przepisów „na dzień" **nie ma w żadnym polskim źródle urzędowym** (sprawdzono
   29 ścieżek API ELI). Jedyna droga: odtwarzanie przez nakładanie nowelizacji, sprawdzane
   trafieniem w kotwicę (odtworzenie od TJ z roku A musi dać TJ z roku B). 69 % plików U
   nie ma żadnego odnośnika nowelizacyjnego. 1 793 akty mają tekst ogłoszony mimo nowelizacji.
3. Klasyfikacja: kod repertorium z sygnatury daje gałąź prawa dla ok. 98 % orzeczeń.
   Słownik gałęzi prawa nie jest rozstrzygnięty (propozycja 10 gałęzi).
4. Daty: partia `archiwum-danaco` (800 237 pozycji) ma daty i sygnatury z pisma
   cytowanego w sentencji — ok. 35 % dat sprzecznych z treścią. Duplikaty między kanałami
   `archiwum-danaco` i `standardyprawa`: 239–877 tys.
5. Tytuły orzeczeń: 61,1 % to metryka portalu, tytuł tematyczny ma 0,1 %.
6. Wada polskiego słownika Hunspell w FTS: zdejmowanie przedrostka „nie" (nieruchomość ↔
   ruchomość, czyn dozwolony ↔ niedozwolony).

### Źródła do aktualizacji tygodniowej

| Źródło | Stan |
|---|---|
| API ELI Kancelarii Sejmu (rejestr, teksty U/T/H/W) | dostępne |
| Portal Orzeczeń MS (SA, SO, SR) | dostępne, indeks 468 062, treść pobierana |
| sn.pl — SN | dostępne; Imperva, limit kubełkowy z trwałą karą, odmowa ukryta w HTTP 200 |
| TSUE — CELLAR / EUR-Lex | dostępne; polska treść tylko dla części spraw |
| TK — IPO | niepozyskiwane; mamy 10 374 z co najmniej 12 642 spraw |
| NSA/WSA — CBOSA | **zamknięte** dla pobierania maszynowego; zbiór zamrożony na 2 248 466 |
| standardyprawa | wygaszane |
| akty lokalne (dzienniki urzędowe wojewódzkie) | nierozpoznane |

### Decyzje Operatora — wiążą projekt

Pełny rejestr: `/danaco/projekty/danaco-lex/dokumentacja/DECYZJE-OPERATORA.md` — przeczytaj.
Najważniejsze: baza dzieli się na bazy składowe; orzeczenie nie traci ważności; przy każdym
źródle zapisujemy horyzont kompletności; materiał ze standardyprawa traktujemy jak własny;
bramka pokrycia cytatem przy tezach zdjęta (bramka kieruje do przeglądu, nie odrzuca).

### Materiał wejściowy do przeczytania

Katalog projektu: `/danaco/projekty/danaco-lex`

- `dokumentacja/PROJEKT-ARCHITEKTURY-BAZY.md` — wcześniejszy projekt z pomiarami na żywym
  silniku. **Materiał wejściowy, nie rozstrzygnięcie**: możesz go przyjąć, zmienić albo
  odrzucić, ale każdą decyzję uzasadnij. Powstał przed wymogiem wektorowania z punktu 6.
- `dokumentacja/DECYZJE-OPERATORA.md`, `PRZEKAZANIE-SESJI.md` (uwaga: napisany przed
  zakończeniem kontroli, część ustaleń zakwestionowana), `PROPOZYCJA-SLOWNIK-GALEZI-PRAWA.md`,
  `USTALENIA-WERSJONOWANIE-AKTOW.md`, `USTALENIA-KLASYFIKACJA-*.md`, `TABELE-BAZY-ZASTANEJ.md`,
  `ZRODLA-*.md`, `STAN-ZEBRANEGO-MATERIALU.md`.
- `zrodla/*/METRYKA.md`, `zrodla/wyciag/naprawa/METRYKA-*.json`.
- Raporty naprawy i kontroli pięciu gałęzi źródeł (wady materiału, które staging musi łapać):
  `/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/wejscie-wspolne/raporty-kontroli/*.md`
- Baza zastana: `stara-baza/baza-lex-migawka-20260914/lex.db` (106 GiB) oraz
  `lex_autorytet.db`, `lex_linie_bufor.db` — wyłącznie odczyt przez
  `file:<ścieżka>?mode=ro&immutable=1`, tylko schemat i zapytania punktowe, bez pełnych skanów.
  Opis: `stara-baza/CZYM-TO-JEST.md`, `dokumentacja/TABELE-BAZY-ZASTANEJ.md`.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
