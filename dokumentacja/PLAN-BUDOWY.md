---
name: PLAN-DANACO-LEX-BUDOWA
description: Plan zbudowania bazy Danaco LEX od nowa — kompletowanie źródeł, klasyfikacja, indeksacja, złożenie
product: Danaco LEX
version: 2.0.0
date: 14.09.2026
mark: do uzgadniania odcinkami
---

# Budowa bazy Danaco LEX od nowa

> Część dotycząca złożenia bazy, indeksacji i wektorów jest rozwinięta i zastąpiona przez [Plan budowy i pełnej indeksacji bazy](PLAN-BUDOWY-I-INDEKSACJI.md) z 15.09.2026; niniejszy dokument pozostaje źródłem dla kompletowania i klasyfikacji materiału.

## 1. Kontekst

Obecna baza na `danaco-data` to jeden plik SQLite `lex.db` o rozmiarze **106 GiB**,
101 tabel, obsługiwany przez dziewięć usług. Od 10.09.2026 obowiązuje na niej rygiel
przebudowy: jedenaście jednostek zasilających odmawia startu, wszystkie 22 wyzwalacze
czasowe wyłączone. Przebudowa stanęła na etapie 2 z 7.

Operator rozstrzygnął, że baza ma powstać **od nowa**, w kolejności: najpierw pełne
skompletowanie materiału źródłowego, potem katalogowanie i klasyfikacja, potem
weryfikacja, indeksacja i testy, a **złożenie bazy dopiero na końcu**. Wynikiem ma być
zbiór baz składowych — osobno akty prawne z pełnym wersjonowaniem, osobno orzecznictwo —
działających zarazem jako wyszukiwarka i jako **repozytorium w postaci drzewa do ręcznego
przeglądania**.

### 1.1 Stan wyjściowy — pomiary na żywej bazie

Wykonane bezpośrednio na `lex.db` w trakcie rozpoznania:

| Wada | Pomiar |
|---|---|
| Brak gałęzi prawa przy orzeczeniach | **2 105 156 z 3 181 383 (66 %)** ma `dziedzina = NULL` |
| Brak gałęzi prawa przy aktach | **37 030 z 43 004 (86 %)** |
| Dwa niezgodne słowniki dziedzin | akty: `pracy-i-ubezpieczen`; orzeczenia: `pracy`, `ubezpieczen` |
| `sad_typ` miesza szczeble sądów z niesądami | `interpretacja` 198 254, `powszechny` 144 503, `inny` 58 115 |
| Drzewo struktury aktu praktycznie nie istnieje | `jednostki_struktury` — **3 014 wierszy na 43 004 akty** |
| Warstwa tożsamości doklejana po fakcie | `naprawy_log` 1 735 679 wpisów, w tym 1 469 246 wstecznych uzupełnień `sad_norm` i 239 517 `sygnatura_norm`, przez dwa miesiące |
| Wektory | `e5-small-int8`, **wymiar 384**, okno **512 żetonów**, reranker wyłączony |

### 1.2 Ustalenia dokumentacji przebudowy — materiał odniesienia

Dokumentacja na `danaco-data` (15 opracowań, etapy 0–7) zawiera pomiary, które
częściowo przeczą tezie o konieczności budowy od zera. Zapisuję je, bo są to jedyne
liczby, jakie mamy, i będą punktem odniesienia dla nowej bazy:

- **Model nie był przyczyną słabego wyszukiwania.** BGE-M3 zmierzono wobec `e5-small`:
  `recall@10` 0,6133 → 0,6200 na 150 zapytaniach, ale **0,540 → 0,525 na 400 zapytaniach**.
  *„Dwie niezależne próby dały różnice o przeciwnych znakach, obie rzędu jednego punktu.
  To jest podpis braku różnicy."*
- **Przyczyną jest zatrucie wektora metryką portalu.** *„99,6 % fragmentów zaczyna się
  metryką portalu, którą naszym własnym kodem doklejamy przed liczeniem wektora."*
  W zapytaniach nietrafionych ma ją 96 % fragmentów, w trafionych 83 %.
- **Jakość wyszukiwania zmierzona:** `recall@10` = 0,528–0,613, `MRR` = 0,372–0,446,
  **20,7–28,5 % zapytań nie ma trafnej odpowiedzi nawet w pierwszej setce**.
- **Rekonwersja aktów działa:** tor A daje 35 693 z 35 693 aktów, 871 275 jednostek,
  mediana zgodności per akt 0,990.
- **Trzy głośne liczby audytu były fałszywe**, a skalę pracy ręcznej zawyżono
  dwunastokrotnie: 4 136 aktów → zmierzone **334 akty, 1 452 strony**.

Wady realne i nienaprawione, które nowa baza musi wyeliminować u źródła:

| Wada | Skala |
|---|---|
| `data_wyroku` niesie złą datę | **66,6 %** próby archiwum sądów administracyjnych; rozstrzygnięcie po nagłówku w treści: **100 na 100 przeciw kolumnie** |
| `sygnatura` bywa sygnaturą pierwszej instancji | ~40 000 rekordów |
| Ten sam akt pod dwoma–trzema identyfikatorami | 308 pozycji rejestru, 652 akty, **506 402 powiązania do przepięcia**, w 101 grupach różna treść |
| Ubytek treści aktów | rząd **78 000 jednostek redakcyjnych** obecnych w pliku, nieobecnych w bazie |
| Zła diakrytyka z czcionki `Univers-PL` | 14 312 artykułów; `∏`=ł 208 604 wystąpienia |
| Nazwa sądu bywa składem sędziowskim | 25 922 rekordy z dwukropkiem, 26 167 dłuższych niż 60 znaków |
| Ewidencja aktualności orzeczeń | wypełniona w **0,2 %** — de facto nie istnieje |
| Kod poza kontrolą wersji | `.gitignore` wyklucza cały `dane/` — **100 plików `.py`, 1,7 MB** |
| Kopie bazy | nie powstają od **07.09.2026** |

## 2. Materiał zastany

### 2.1 Na `danaco-data` — gotowe do przeniesienia

| Pakiet | Rozmiar | Zawartość |
|---|---|---|
| `/srv/dane/baza-lex-zrodla/` | **64 GB, 2 313 378 plików** | akty (ELI HTML 39 109 plików / 7,1 GB, ELI PDF 57 837 / 14 GB, archiwum RTF, wersje tekstów jednolitych, przepisane ze skanów), orzeczenia (standardyprawa 1 944 379, archiwum RTF 800 237, Portal MS **35 321 jeszcze nie w bazie**, biuletyny SN), komentarze, tezy urzędowe, linie, wzory pism |
| `/srv/dane/baza-lex-repozytoria/` | 3,9 MB | trzy lustra git; `danaco-lex-engine.git` niesie **28 plików `.py` nieistniejących nigdzie indziej**, w tym `zloty_test.py` — zestaw kontrolny trafności |
| `/srv/dane/baza-lex-instytucje/` | 21 MB | `instytucje.db`: 3 293 jednostki, 2 191 wydziałów, **10 074 wpisy właściwości miejscowej**, 26 pozycji słownika właściwości rzeczowej |
| `/srv/dane/autotezy-gpu/` | 73 MB | 13 160 orzeczeń z tezami — **surowiec z potwierdzonymi halucynacjami**, wpięcie z 06.09 cofnięto tego samego dnia |
| `/srv/dane/10-kopia-bazy-lex/` | ~86 GB | zrzut SQL z 09.09 (46 GB spakowane, **141,9 GiB rozpakowane**) i migawka z 29.07 |

Dostęp: SSH `danaco-user@vps-9cc5cfa6.vps.ovh.net`, materiał czytelny, sprawdzone.
Przepustowość zmierzona: **69 MB/s**. Wąskim gardłem nie jest łącze, lecz 2,3 mln małych
plików — katalogi o dużej liczbie plików idą strumieniem `tar` przez SSH.

### 2.2 Braki materiału — stan ustalony

| Brak | Skala |
|---|---|
| Akty bez pliku źródłowego | **1 370** (3 %) — weszły z rejestru, nigdy nie istniały jako plik |
| Orzeczenia bez treści nigdzie | **4 291** ze źródła `korpus-md` |
| Orzeczenia mające treść tylko jako wyciąg z bazy | **436 766** |
| Pełne egzemplarze komentarzy | **46 wydań — nie ma ich na żadnym z trzech serwerów** |
| Komentarze do KC 1–699, KPC 1–729, KSH, KRO | brak materiału; *„Import działa poprawnie — brakuje MATERIAŁU"* |
| KPK tom II (art. 426–682) | nigdy niedostarczony |

## 3. Sekwencja prac

Kolejność narzucona przez Operatora: **kompletowanie → katalogowanie → weryfikacja
i indeksacja → złożenie**. Baza powstaje na końcu, nie na początku.

### Faza 0 — repozytorium i drzewo katalogów, przed pobraniem czegokolwiek

Rozstrzygnięcie Operatora: najpierw powstaje repozytorium git ze zdalną kopią na GitHubie
i pełne drzewo katalogów, dopiero potem cokolwiek jest ściągane z `danaco-data`.

**0.1 Repozytorium.** `git init` w `/danaco/projekty/danaco-lex`, tożsamość autora,
`.gitignore` wykluczający materiał źródłowy i wytwory (64 GB nie wchodzi do git),
pierwsza rewizja z samym drzewem i dokumentacją.

**0.2 Zdalna kopia.** Repozytorium **prywatne** na GitHubie, zdalny po **SSH**.
Kolejność: generuję parę kluczy ED25519 dla konta `danaco-root` (klucz prywatny w
`~/.ssh`, czyli na partycji danych), podaję Ci klucz publiczny do dodania w ustawieniach
GitHuba, po potwierdzeniu ustawiam zdalny i wypycham gałąź główną.

Stan zastany: poświadczeń GitHuba nie ma nigdzie — ani na `danaco-server`, ani na
`danaco-data`. Wszystkie tamtejsze repozytoria są wyłącznie lokalne, lustra wskazują na
ścieżki w systemie plików. Zdalna kopia zakładana jest od zera.

**0.3 Drzewo katalogów.**

```
/danaco/projekty/danaco-lex/
  dokumentacja/          opracowania, metryki, decyzje
  zrodla/                materiał źródłowy — poza git
    akty-prawne/         eli-sejm-html · eli-sejm-pdf · eli-rejestr · archiwum-rtf
                         wersje-tekstow · przepisane
    orzeczenia/          standardyprawa · archiwum-rtf-danaco · portal-ms-brakujace
                         sn-biuletyny · bez-pliku-zrodlowego · standardyprawa-z-bazy
    komentarze/          legalis · dostawy-lex · inne · z-bazy
    tezy-urzedowe/
    linie-orzecznicze/
    wzory-pism/
    instytucje/          instytucje.db · wykazy · dane-zrodlowe
    autotezy-gpu/        surowiec do bramki pokrycia cytatem
  lustra-git/            trzy lustra bare z danaco-data — poza git
  pozyskiwanie/          pobieracze: eli-sejm · sn · tk · saos · portal-ms · eurlex
  katalogowanie/         taksonomia, przypisanie gałęzi prawa, tożsamość
  weryfikacja/           kontrola treści, dat, sygnatur, kompletności
  indeksacja/            etykiety tematyczne, fragmentowanie, wektory
  bazy/                  akty · orzecznictwo · pismiennictwo · instytucje
  api/
  repozytorium/          drzewa nawigacji
  kontrola/              zestaw kontrolny trafności, bramki jakości
```

Materiał źródłowy ląduje w `zrodla/` wewnątrz projektu — to rozstrzyga wcześniejsze
pytanie o miejsce na 64 GB i nie narusza reguły pięciu katalogów na partycji danych.

### Faza I — skompletowanie materiału źródłowego

Cel: zebrać wszystko, co ma być zebrane, tak żeby przez najbliższy czas nie trzeba było
prowadzić aktualizacji.

**I.1 Pobranie materiału z `danaco-data`.** Rozstrzygnięcie Operatora: **wszystkie paczki
źródeł, z wyjątkiem samej bazy**. Do pobrania:

| Pakiet | Rozmiar |
|---|---|
| `baza-lex-zrodla/` — akty, orzeczenia, komentarze, tezy, linie, wzory | 64 GB, 2 313 378 plików |
| `baza-lex-instytucje/` | 21 MB |
| `baza-lex-repozytoria/` — trzy lustra git | 3,9 MB |
| `autotezy-gpu/` | 73 MB |
| **Razem** | **około 64,1 GB** |

**Nie pobieramy** `10-kopia-bazy-lex/` (86 GB zrzutów `lex.db`). Nie jest potrzebny:
treść 436 766 orzeczeń bez pliku źródłowego oraz 1 773 379 orzeczeń ze standardyprawa
została już wypisana z bazy do plików i leży w `baza-lex-zrodla/orzeczenia/`.

Kierunek ciągnący, `danaco-data` wyłącznie do odczytu, nic tam nie kasujemy. Katalogi
o dużej liczbie plików idą strumieniem `tar` przez SSH, nie `rsync` plik po pliku.

**I.2 Domknięcie aktów prawnych.** Źródło jedyne: `api.sejm.gov.pl/eli`, bezpłatne, bez
klucza. Komplet do pobrania: **97 564 pozycje Dz.U. + 66 456 M.P. = 164 020**.
Zastane 39 109 plików HTML i 57 837 PDF. Do dociągnięcia: 772 PDF-y wskazane w rejestrze,
551 aktów z HTML w rejestrze i bez pliku lokalnie, oraz zaległość roczników 2025–2026,
gdzie **HTML nie istnieje** (`textHTML=false` dla wszystkich 1 900 pozycji Dz.U. 2025)
i trzeba iść PDF-em.

**I.3 Domknięcie orzecznictwa.** Kolejność narzucona przez Operatora: **SN, TK, SO, SA,
SR i prawo UE mają pierwszeństwo; NSA i WSA są priorytetem najniższym.**

| Priorytet | Źródło | Stan drogi |
|---|---|---|
| 1 | **Sąd Najwyższy** | czynne, jedyne źródło swojego orzecznictwa. `robots.txt` zabrania `/api/`, nie zabrania `index.php` |
| 1 | **Trybunał Konstytucyjny** | czynne; 2 927 pozycji serii A i B za 2019–2026 |
| 1 | **SO, SA, SR — Portal Orzeczeń MS** | czynne, źródło pierwsze; niesie znaczniki `xLexLink` z identyfikatorem ISAP, czyli **gotowe powiązania z przepisami, lepsze niż skanowanie treści po naszej stronie**. 35 321 orzeczeń czeka już na dysku |
| 1 | **Prawo UE — TSUE i EUR-Lex** | w bazie 3 925 orzeczeń TSUE. EUR-Lex określony w dokumentacji jako *„etap drugi — osobne źródło i osobny model danych"*; kanał do zbudowania od zera |
| 2 | SAOS (ICM UW) | rola kontrolna i KIO do 2018. **Jako źródło SN martwy od 2016-06-22**; w oknie doby 106 ze 162 zmienionych orzeczeń miało puste `textContent` |
| 3 | **CBOSA — NSA i WSA** | **brak dopuszczonej drogi.** `robots.txt` zabrania wszystkim robotom. Dotyczy 2 248 466 orzeczeń, ale priorytet najniższy — zostajemy przy materiale zastanym i zapisujemy to jawnie w metryce |
| — | standardyprawa | **wygaszane**; treść dla SA i SO urywa się na lipcu 2019. Materiał zastany zachowujemy, kanału nie budujemy |
| — | Interpretacje podatkowe | 198 254 rekordy z importu jednorazowego, bez kanału — poza zakresem |
| — | eureka | 198 254 orzeczenia w bazie; żaden dokument nie opisuje kanału pozyskania |

**I.4 Komentarze.** Brak kanału automatycznego i brak materiału. Wymaga dostarczenia
przez Operatora eksportem z LEX (rozdz. 6, pyt. 3).

**I.5 Weryfikacja kompletności.** Wykaz zbiorczy: co zebrane, ile pozycji, z jakiego
źródła, z jaką sumą kontrolną. To jest produkt fazy I i warunek przejścia dalej.

### Faza II — katalogowanie i klasyfikacja

Klasyfikacja powstaje **przed** złożeniem bazy, nie po. To odwrócenie błędu, który dał
dzisiejsze 66 % i 86 % braków.

**II.1 Słowniki taksonomiczne** — jeden wspólny dla aktów i orzeczeń, nie dwa niezgodne:
- gałęzie i dziedziny prawa,
- hierarchia sądownictwa: rodzaj organu → apelacja → okręg → sąd → wydział,
- **właściwość rzeczowa** (26 pozycji słownika z `instytucje.db`) i **miejscowa**
  (10 074 wpisy) — dziś w bazie LEX nie istnieją w żadnej postaci,
- rodzaje pism i statusy aktów.

**II.2 Przypisanie każdej pozycji.** Akty: z publikatora, tytułu i zakresu przedmiotowego.
Orzeczenia: z wydziału, sygnatury, rodzaju sprawy i powołanych przepisów. **Pozycja bez
przypisania trafia do kolejki ręcznej, nie dostaje `NULL` po cichu.**

**II.3 Rozstrzygnięcie tożsamości.** Jeden akt — jeden identyfikator. Jedno orzeczenie —
jeden numer ewidencyjny. Normalizacja sądu i sygnatury **wykonana przy wczytaniu**, nie
uzupełniana wstecznie.

### Faza III — weryfikacja, indeksacja, wzbogacanie, testy

**III.1 Weryfikacja treści.** Zgodność z plikiem źródłowym, daty i sygnatury rozstrzygane
nagłówkiem w treści (metoda zmierzona: 100 na 100), diakrytyka, kompletność jednostek
redakcyjnych.

**III.2 Warstwa etykiet tematycznych** — koncepcja Operatora, rozdz. 4.

**III.3 Indeksy** — kształt do uzgodnienia (rozdz. 6, pyt. 5).

**III.4 Testy przed złożeniem.** `zloty_test.py` z lustra git jako kryterium odbioru,
na materiale jeszcze nieskładanym.

### Faza IV — złożenie baz

Dopiero tutaj powstają bazy docelowe. Osobno akty, osobno orzecznictwo (rozdz. 5).

## 4. Warstwa wyszukiwania — koncepcja Operatora

Rozstrzygnięcie: **wektor liczy się z etykiety tematycznej o długości do 200 znaków**,
nie z treści dokumentu. Etykieta niesie:

```
numer aktu prawnego · skrót kodeksu lub ustawy · potoczne określenie tematu
```

Wyszukiwanie idzie po **głównych tezach i głównych tematach**, nie po dodatkowej treści.
Cel trafności: 100 %.

### 4.1 Dlaczego ten kierunek jest słuszny

Pomiar z dokumentacji potwierdza diagnozę wprost: dzisiejszy wektor liczony jest z
`naglowek + treść`, gdzie nagłówek to `WYROK | Sąd powszechny | VI Ka 397/14 | 2014-09-23`.
Ma go **99,6 % fragmentów**. Metryka portalu wypiera znaczenie z wektora. Rozstrzygnięcie
zapisane już wcześniej w dokumentacji: *„Wektor liczy się z samej treści. Metadane
zostają w bazie i wchodzą do wyszukiwania jako filtr, a do wyniku jako opis."*
Koncepcja etykiety idzie krok dalej: wektorowane jest **samo zagadnienie**.

### 4.2 Co ten kierunek kosztuje i gdzie ma słabe miejsce

Etykiety trzeba **wytworzyć** dla całego korpusu: ~1 mln jednostek redakcyjnych i
3,18 mln orzeczeń. Trzy drogi wytworzenia, w kolejności bezpieczeństwa:

| Droga | Pokrycie | Ryzyko |
|---|---|---|
| Z danych, które już są — powołane przepisy, rodzaj sprawy, wydział, teza urzędowa | **950 371 tez** istnieje, w tym **202 545 kuratorowanych** | żadne; etykieta wyprowadzona, nie zmyślona |
| Z tytułu jednostki redakcyjnej aktu | akty — pokrycie pełne tam, gdzie tytuł jest | żadne |
| Wygenerowana modelem | reszta korpusu | **potwierdzone halucynacje** — kontrola z 06.09 wykazała tezy zawierające zdania, których w orzeczeniu nie ma; wpięcie cofnięto tego samego dnia |

Dlatego etykieta generowana musi przechodzić **bramkę pokrycia cytatem** — narzędzie
istnieje (`wpnij_redakcje.py`, próg 0,22; na drugiej redakcji przepuściło 2 734 z 2 995).

Drugie słabe miejsce: etykieta krótka podnosi precyzję i **obniża zupełność**. Zapytanie
sformułowane inaczej niż etykieta nie trafi. Dlatego proponuję **dwie warstwy wektorowe**,
nie jedną: warstwa etykiet jako podstawowa i rozstrzygająca o porządku wyników, oraz
warstwa treści jako droga zapasowa dla zapytań, które w etykiety nie trafiły. Pełny tekst
zostaje w bazie w indeksie pełnotekstowym — do filtrów dosłownych: sygnatur, numerów
przepisów, nazw własnych. **To jest punkt do uzgodnienia** (rozdz. 6, pyt. 4).

### 4.3 O trafności 100 %

Trafność 100 % jest osiągalna dla zapytań **adresowanych** — „art. 415 KC", „III CZP 34/20",
„odpowiedzialność za produkt niebezpieczny" — i tam ma ją dać wyszukiwanie dosłowne po
identyfikatorze oraz etykiecie, nie wyszukiwanie przybliżone. Dla zapytań opisowych
100 % nie jest wielkością, którą da się zagwarantować konstrukcją; da się natomiast
zagwarantować, że **każde orzeczenie ma etykietę** i że żadne nie jest nieosiągalne.
Miarą odbioru proponuję pokrycie etykietami (ma być 100 %) oraz `recall@10` na zestawie
kontrolnym wobec dzisiejszych **0,528–0,613**.

## 5. Bazy składowe

| Baza | Zawartość | Uwaga |
|---|---|---|
| **Akty prawne** | akty, jednostki redakcyjne, **pełne wersjonowanie czasowe**: każde brzmienie z zakresem obowiązywania od–do, akty uchylone i nieaktualne zachowane na równi z obowiązującymi, teksty jednolite wiązane z aktem macierzystym, obwieszczenia rozwiązywane; **komentarze przypisane do konkretnych przepisów** | Infrastruktura częściowo istnieje: `akty_wersje`, `artykuly_historyczne` (370 964 wiersze), `akty_tj_powiazania` (10 249). Brakuje wersji „brzmienie na dzień" |
| **Orzecznictwo** | orzeczenia z pełnym podziałem na sądy, powiązane z aktami i przepisami, które przywołują | Powiązań w obecnej bazie 16,2 mln; źródłem pierwszym mają być znaczniki `xLexLink` Portalu MS, nie skanowanie treści |
| **Piśmiennictwo** | linie orzecznicze (1 115), tezy urzędowe | Powiązania linii trafiają dziś w bazę w 72,2 % |
| **Instytucje i taksonomia** | sądy, prokuratury, komornicy, wydziały, właściwość rzeczowa i miejscowa, słowniki gałęzi prawa | Przeniesienie z `instytucje.db` |

**Sposób rozdzielenia wymaga rozstrzygnięcia** (rozdz. 6, pyt. 6). Ostrzeżenie techniczne:
powiązania orzeczenie–przepis liczą 16,2 mln wierszy, a cytowania 5,7 mln. Rozcięcie tego
na osobne pliki baz zrywa integralność referencyjną — każde zapytanie „artykuł → komplet
orzecznictwa" musi wtedy łączyć dane spoza własnej bazy. Jest to wykonalne, ale kosztuje
i trzeba to zaprojektować świadomie, nie odkryć w trakcie.

### 5.1 Repozytorium przeglądalne

Dwa drzewa nawigacji, każdy węzeł pod trwałym adresem:

```
Akty:        gałąź prawa → dziedzina → publikator → rok → akt → wersja (od–do) → jednostka
Orzeczenia:  rodzaj organu → apelacja → okręg → sąd → wydział → gałąź prawa → rok → orzeczenie
Właściwość:  rzeczowa (szczebel) i miejscowa (obszar) jako osobne przekroje
```

Numery ewidencyjne `DanacoLex{numer}` — w obecnej bazie 3 172 321 pozycji, zakres
`DanacoLex100001 – DanacoLex170020553`, ciągłość pełna, zero luk i duplikatów — proponuję
przenieść bez zmian, żeby nie zerwać odwołań w aktach spraw klientów.

## 6. Pytania do uzgodnienia teraz

Rozstrzygnięte wcześniej: zakres pobierania (wszystkie paczki źródeł poza samą bazą),
priorytet źródeł orzecznictwa (SN, TK, SO, SA, SR, UE przed NSA i WSA), miejsce na 64 GB
(`zrodla/` wewnątrz projektu), kolejność (repozytorium i drzewo przed pobraniem),
tezowanie (konkrety ustalane osobno, praca na podach vGPU).

Rozstrzygnięte także: repozytorium **prywatne**, zdalny po **kluczu SSH**, silnik bazy
wybierany **po zaprojektowaniu modelu danych** (faza 0 i faza I ruszają bez tej decyzji).

Ograniczenie wiążące, podane przez Operatora: **nic nie trafia na dysk systemowy.**
Wszystko idzie na partycję danych — do `/danaco/programy` albo do katalogu projektu.
Partycja systemowa ma 2,6 GB wolnego przy 72 % zajętości, więc nie jest to wskazówka,
lecz warunek. Dotyczy też instalacji pakietowych, buforów budowy i katalogów danych usług.

Punkt 45-punktowego wykazu o niesamodzielnym instalowaniu oprogramowania i o zakazie
skryptów **nie wiąże tej pracy** — rozstrzygnięcie Operatora.

Otwarte:

1. **Właściciel i nazwa repozytorium na GitHubie** oraz **tożsamość autora rewizji**
   (imię i adres). W sekretach są dwa adresy: `dnaharnowicz@danacogroup.com.pl`
   i `dnaharnowicz@danaco-group.pl` — trzeba wskazać, który obowiązuje.
2. **Komentarze.** Brakuje KC 1–699, KPC 1–729, KSH, KRO, KPK tom II. Eksport z LEX może
   wykonać wyłącznie Operator. Czy dostarczasz i w jakim terminie?
3. **Indeksy.** Kształt do ustalenia: co indeksowane pełnotekstowo, co wektorowo, co
   dosłownie po identyfikatorze.
4. **Rozdzielenie baz.** Osobne pliki baz czy osobne przestrzenie w jednym silniku —
   wobec 16,2 mln powiązań między orzecznictwem a aktami.
5. **Etykiety tematyczne.** Konkrety ustalane osobno; praca na podach vGPU.

Żadne z tych pytań nie blokuje faz 0 i I.

## 7. Czego ten plan nie obejmuje

- Zdjęcia rygla przebudowy na `danaco-data`. Stara baza ma dalej tylko odpowiadać na
  zapytania.
- Kasowania czegokolwiek na `danaco-data`. Materiał wpięto dowiązaniami twardymi —
  kasowanie oryginału nie zwolni miejsca.
- Włączania autotez z maszyn GPU bez ponownego przebiegu przez bramkę pokrycia cytatem.
- Zakupu sprzętu.

## 8. Ryzyka

1. **Ktoś inny zmienia `danaco-server` równolegle.** O 11:58 pojawił się `~/.ssh/config`,
   którego o 11:50 nie było. Wcześniejsza sesja odnotowała to samo.
2. **Serwer stoi na publicznym adresie bez zapory** — `ufw` nieaktywny, `nft` pusty,
   `iptables -P ACCEPT`. Każda nowa usługa bazodanowa musi nasłuchiwać wyłącznie na pętli
   zwrotnej, tak jak dziś Qdrant.
3. **`/etc/systemd/system` ma tryb 0777** — konto `danaco-user`, celowo pozbawione `sudo`,
   może tą drogą zostać rootem.
4. **Brak izolacji między projektami** — sesja w jednym projekcie zapisuje i kasuje
   w innym; potwierdzone testem.
5. **Reguła pięciu katalogów jest już naruszona** — na partycji danych są `docker/`
   i `qdrant/` ponad umówioną piątkę.
6. **Partycja systemowa ma 2,6 GB wolnego** przy 72 % zajętości.
7. **Brak karty graficznej.** Wytworzenie etykiet dla 3,18 mln orzeczeń modelem to praca
   generacyjna, której ten serwer nie wykona w rozsądnym czasie. Dokumentacja opisuje
   drogę przetartą: pody GPU, klucz RunPod jest w sekretach, bieg z 21.07 przeliczył
   16 mln fragmentów w 2 h 55 min za około 3 USD. Wąskim gardłem była trasa HTTP,
   nie karta: 8 klientów równolegle dało **272 fragm./s** wobec 14 przy jednym.

## 9. Weryfikacja

| Sprawdzenie | Kryterium |
|---|---|
| Kompletność zebranego materiału | wykaz zbiorczy fazy I z sumami kontrolnymi; zgodność z metrykami `ZRODLA.md` |
| Pokrycie klasyfikacją | **100 % pozycji ma przypisaną gałąź prawa albo stoi w kolejce ręcznej**; dziś 34 % i 14 % |
| Pokrycie etykietami | 100 % — każde orzeczenie i każdy przepis ma etykietę |
| Poprawność dat orzeczeń | rozstrzygnięcie nagłówkiem w treści; dziś kolumna kłamie w 66,6 % próby |
| Tożsamość aktu | jeden akt — jeden identyfikator; dziś 308 pozycji pod wieloma |
| Spójność wersji aktów | zero nakładających się zakresów obowiązywania — pilnuje baza, nie audyt |
| Spójność powiązań | zero sierot w powiązaniach orzeczenie–przepis |
| Trafność | `zloty_test.py`; `recall@10` powyżej dzisiejszych **0,528–0,613** |
| Drzewo repozytorium | każdy węzeł osiągalny, każdy liść pod trwałym adresem |
| Czas odpowiedzi | nie gorzej niż dzisiejsze **6,3 s** |

Danaco Core CRS v1.1.0 / © Danaco Holding Group
