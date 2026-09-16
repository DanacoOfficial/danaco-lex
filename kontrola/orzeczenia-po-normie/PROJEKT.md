# Orzeczenia po normie i sygnaturze — projekt z rozpoznania 15.09.2026

Rozpoznanie tylko odczytem: pięciu agentów (dane norm, złożenie odpowiedzi, wektory, stara baza, synteza).
Pełne ustalenia z liczbami: `ROZPOZNANIE.json`; kod i pomiary agentów w podkatalogach.

## Wymagania Operatora (15.09)

1. Orzeczenia wyszukują się jak przepisy: na zapytanie o artykuł (adresowe albo opisowe, które trafiło artykuł) przychodzą orzeczenia, których **norma tezy** wskazuje ten artykuł — liczy się norma, nie treść tezy.
2. Drugi obowiązkowy klucz: **sygnatura**, 100 % trafień. Kilka orzeczeń pod jedną sygnaturą to stan naturalny; nazwa sądu rozstrzyga między nimi tylko wtedy, gdy prawnik ją wpisze.
3. **Wektor sygnatury to sama sygnatura, bez nazwy sądu** — sąd w wektorze robi śmietnik.
4. Norma i sygnatura stoją na pierwszym miejscu wyników orzeczeń.
5. Wektory krótkie; nie pełne zdanie ani fragment orzeczenia. Wektory rozczłonkowane: numer artykułu osobnym wektorem, reszta drugim (sprawdzane w `kontrola/wskaznik/ROZCZLONKOWANIE-20260915.json`).
6. W wynikach zawsze pełne tezy.

## Stan dziś

Wymaganie z 15.09 dziś nie działa na żadnym poziomie. (1) Orzeczenie trafia pod przepis tylko przez orzecznictwo.orzeczenie.przepis_glowny_id (zlozenie.py:376–420). To jeden przepis na orzeczenie, w 1 881 114 z 1 942 731 przypadków wybrany regułą powolanie-najczestsze. Normę tezy jako przepis główny ma około 59 tys. orzeczeń, bo przepis_glowny_04 bierze pierwszą tezę po bramce i tylko pierwszy człon normy. Złożenie nie korzysta z pismiennictwo.teza.norma, z pismiennictwo.autoteza (46 967 wierszy z norma i akt_prawny) ani z orzecznictwo.powolanie (12,66 mln). Żadna tabela nie wiąże tezy z akty.jednostka. (2) Porządek 13.2 (stan_tezy, ranga, cytowan, data) nie zna normy, więc stronę 1 zajmują orzeczenia z tezą Portalu albo bazy zastanej, które normy nie mają. Pomiar na 10 artykułach: normę któregoś z nich ma 13 861 orzeczeń. Na stronach 1 jest ich 12, tezę z tą normą widać na 4 z 200 pozycji, a 4 670 (33,7 %) nie da się dostać z tego artykułu żadną drogą. (3) Sklad.tezy czyta tylko pismiennictwo.teza, bez filtra postaci, bramki i duplikat_do. Fragment uzasadnienia stoi przed tezą, 37 020 orzeczeń z-autoteza dostaje tezy [], a norma nie jest zwracana. (4) Stronicowanie nie działa: POST i GET nie przyjmują od_nr, a PG stronicuje warunkiem o.nr > od przy innym ORDER BY. (5) Qdrant ma tylko lex_przepisy (90 043) i lex_akty (155 039), bez indeksów ładunku. Kolekcji tez nie ma i plan rozdz. 12 jej nie przewiduje. (6) Dane są. W bazie jest 158 634 tez z normą (ai-baza 89 349, gpu 23 086, autoteza 46 199). Rozbiór R2 rozwiązuje je w 94,5 / 90,2 / 98,9 %, co daje 86 270 orzeczeń z tezą o normie przypiętej do jednostki. Norma 33 127 tez Portalu leży tylko w XML legalBasis (portal-ms-tresc) i nie jest wczytana. Z nią i z teza-yaml wychodzi 114 388 orzeczeń. (7) Stara baza spełniała to tabelą orzeczenie_przepisy i trasą klucz-przepis (wszystkie powiązania, tezy najpierw), a nie wektorem. Jej katalog usunięto 15.09 (decyzja 34), wzorzec odtworzono z kodu danaco-core.

## Projekt

* ZASADA NOŚNA. O tym, czy orzeczenie pojawi się pod przepisem, decyduje dokładne powiązanie normy tezy z akty.jednostka.id w PostgreSQL, a nie cosinus. Pomiar wyklucza wektor jako gwarancję: przy zapytaniach adresowych traf@1 wyszło 18–21/30 w puli z rozpraszaczami. Wektor tezy z normą wskazuje przepis przy zapytaniu opisowym i może porządkować wyniki, ale nigdy nie odcina orzeczeń.
* NOWE TABELE. Są addytywne: istniejących tabel projekt nie zmienia (ani ALTER, ani UPDATE). (a) pismiennictwo.norma_tezy — wiersz na każdą tezę albo autotezę z normą: id; teza_id → pismiennictwo.teza(id) albo autoteza_id → pismiennictwo.autoteza(id), CHECK dokładnie jedno, ON DELETE CASCADE; orzeczenie_nr; norma_tekst (norma do wyświetlenia, dla autotez Pana Paragrafa złożona z norma i akt_prawny); zrodlo_normy ∈ {norma-tezy, norma-autotezy, portal-legalbasis, teza-yaml}; stan ∈ {rozwiazana, czesciowo, nierozwiazana}; powod (kategoria przyczyny z pomiaru R2); bieg. (b) pismiennictwo.norma_tezy_jednostka — powiązanie wiele-do-wielu: norma_tezy_id, jednostka_id → akty.jednostka(id), orzeczenie_nr, czlon, wiodaca (pierwszy człon przed „w zw. z”), dopisek (§, ust., pkt; akty.jednostka nie ma tego poziomu), metoda ∈ {dokladna, indeks-gorny-splaszczony, dziedziczenie-aktu, obciecie-litery, slownik-tytulow, akt-z-sasiedniej-tezy, akt-z-powolania-jednoznacznego}, pewnosc, zgodna_z_powolaniem (sygnał jakości, nie filtr), bieg. PK (norma_tezy_id, jednostka_id). Indeksy CONCURRENTLY: (jednostka_id, orzeczenie_nr), norma_tezy(teza_id), norma_tezy(autoteza_id), norma_tezy(orzeczenie_nr). (c) wspolne.pokolenie_aktywne (nazwa, tabela, bieg, od). (d) pismiennictwo.wektor_tezy (punkt_id, teza_id | autoteza_id, etykieta_sha).
* PIERWSZEŃSTWO ŹRÓDEŁ NORMY TEZY. Kolejność: norma autotezy lub tezy (teza.norma, autoteza.norma + akt_prawny), potem legalBasis Portalu (norma redakcyjna tezy), potem teza-yaml (nagłówek kuratorowanej tezy korpusu). Nigdy nie są normą tezy: Portal references (przepisy całego orzeczenia; 27 213 tez miałoby 6 i więcej jednostek), powolanie zrodlo=tekst, przypisanie*, artykuł wyjęty z treści tezy. Każde z nich oznaczałoby dopasowanie treścią, a tego wymaganie zabrania.
* ROZBIÓR NORMY (produkcyjny, przeniesiony z pomiarowego R2). Bierze wszystkie człony. Wyliczenia („§ 1 i 2”, „art. 822 i 361 k.c.” jako dwie jednostki), dopełniacz „Kodeksu …”, „[1]”, „477 9 §”, numer bez „art” w Portalu, dopisek „(Dz.U. …)” w akt_prawny. Numer bierze z jednostki rozwiązanej w bazie (398^9, nie 3989). Kolejność słowników jest jawna i rozstrzyga konflikt Konstytucji (DU/1921/267 albo DU/1997/483). Każde przypisanie ma metodę i pewność. Metody heurystyczne wchodzą do warstwy 1 dopiero po ręcznej ocenie próby.
* TRZY WARSTWY ODPOWIEDZI NA PRZEPIS J, jedna ciągła numeracja. Warstwa 1: orzeczenia, w których co najmniej jedna publikowalna teza ma w normie J. Publikowalna teza to postac='teza', duplikat_do IS NULL i bramka według decyzji; autoteza musi mieć do_publikacji. Porządek: norma wiodąca przed poboczną (do decyzji), ranga organu 13.2, cytowan malejąco, data malejąco, nr. Warstwa 2: orzeczenia z przepis_glowny_id = J spoza warstwy 1, porządkiem 13.2 jak dziś. Warstwa 3: orzeczenia z orzecznictwo.powolanie na J spoza warstw 1–2, według pewności (teza-yaml, przypisanie, przypisanie-sekcja 1,0 > portalms-xlexlink 0,95 > tekst 0,8 — tekst tylko po decyzji), potem ranga, cytowan i data. Odsiew obejmuje orzeczenie.duplikat_do i powtórzone pary (sygnatura_norm, data). Każda pozycja niesie pole droga: norma-tezy, przepis-glowny albo powolanie:<zrodlo>.
* PORZĄDEK LICZONY RAZ, NIE PRZY ODSŁONIE. Tabela pokoleniowa orzecznictwo.wynik_przepisu_<pokolenie> (jednostka_id, pozycja, orzeczenie_nr, warstwa, droga, pewnosc, teza_pasujaca) z unikalnym indeksem (jednostka_id, pozycja), zakładanym CONCURRENTLY. Strona to WHERE jednostka_id = J AND pozycja > od ORDER BY pozycja LIMIT n: jeden skan indeksu, bez sortowania. Kursorem strony jest pozycja, co naprawia dzisiejsze stronicowanie po nr. Rozmiar (górne granice przed odsiewem): około 3,3 mln wierszy bez powołań ze skanu treści (warstwa 1 około 125 tys., warstwa 2 do 1,94 mln, warstwa 3 do 1,19 mln), około 14,7 mln z nimi.
* PRZEŁĄCZANIE BEZ DDL. Aktywne pokolenie wskazuje wiersz w wspolne.pokolenie_aktywne, a usługa czyta go z buforem 60 s. Przełączenie i cofnięcie to UPDATE jednego wiersza, bez RENAME i bez DDL na tabelach, z których czyta produkcja. Poprzednie pokolenie zostaje do odbioru następnego, co najmniej 7 dni.
* TEZY W ODPOWIEDZI. Jedno zapytanie na stronę (orzeczenie_nr = ANY(...)) po pismiennictwo.teza i pismiennictwo.autoteza z LEFT JOIN do norma_tezy. Każda teza jest obiektem {norma, akt, jednostka, teza (pełna), pochodzenie, pasuje_do_przepisu}. Najpierw idą tezy z normą J, potem pozostałe tezy orzeczenia. Fragmenty uzasadnienia (decyzja 43) i duplikaty Portalu są wyłączone. Norma zawsze stoi przed tezą, a gdy źródło jej nie ma, pole ma norma=null i powód. Dla zgodności agentów pole tezy_tekst (lista napisów jak dziś) zostaje przez jedno wydanie.
* WEKTOR TEZY. Nowa kolekcja Qdrant lex_tezy: 1024 wymiary, Cosine, HNSW m=16 i ef_construct=100 jak lex_przepisy, ładunek na dysku. Etykieta „{Art. N § M} · {nazwa aktu} · {teza}”. Człon 1 pochodzi z jednostki rozwiązanej, z dopiskiem z normy. Człon 2 daje nazwa_aktu() identyczna jak w lex_przepisy, bez cięcia (decyzja 38). Człon 3 to teza przycięta skroc(…,150) na granicy wyrazu (wariant B, decyzja 37): średnio 49,6 tokena, w oknie 128 ucięte 270 etykiet. Pełna teza jest tylko w PostgreSQL. Punkt przypada na unikalną etykietę (158 187 tez daje około 120 350 punktów). Ładunek: teza_ref[], orzeczenia_nr[], jednostka_id (wiodąca), jednostki_id[] (wszystkie z normy złożonej), eli, organ, data, zrodlo_normy; indeksy ładunku na jednostki_id, jednostka_id i orzeczenia_nr. Pamięć około 0,5–0,65 GB float32. Identyfikator punktu z tabeli pismiennictwo.wektor_tezy, żeby nie powtórzyć rozjazdu id z lex_przepisy. Układ uzgodnić z równoległą sesją, która buduje wektory nazwane (kolekcja_rozczlonkowana.py).
* UŻYCIE WEKTORA W USŁUDZE. Zapytanie adresowe („art. 415 kc”) idzie torem dosłownym do jednostki i warstwą 1 z PostgreSQL, bez cosinusa. Zapytanie opisowe liczy wektor raz, tak jak dziś dla lex_przepisy, i pyta nim także lex_tezy (top 40). Trafienia oddają głosy na jednostka_id z wagą 1/(10+pozycja) jako dodatkowy tor RRF przepisów — to jest droga „fraza → przepis przez normę tezy”. Znaleziony przepis dostaje potem złożenie z warstwami 1–3. Koszt to jedno wyszukiwanie w Qdrant (rząd 2 ms), bez drugiego zanurzenia.
* WDROŻENIE BEZ ZAMYKANIA TABEL. Tylko CREATE TABLE nowych tabel. Klucze obce biorą na teza, autoteza i jednostka zamek SHARE ROW EXCLUSIVE, który blokuje zapis, nie odczyt; lock_timeout 5 s z ponowieniem jak w baza/naprawy/10_budzet_zlozenia.py. Dane idą przez COPY i INSERT do nowych tabel, indeksy przez CREATE INDEX CONCURRENTLY. Zero ALTER TABLE i zero UPDATE na tabelach produkcyjnych. Nową wersję usługi najpierw uruchomić jako drugą instancję na 127.0.0.1:8714 z osobnym dziennikiem czasów, porównać z :8713, potem przełączyć flagą LEX_ZLOZENIE=norma. Ustawienie LEX_ZLOZENIE=przepis-glowny wraca do obecnej ścieżki bez zmiany danych.
* KOPIA I COFNIĘCIE. Przed etapem 2 zrzut pg_dump -Fd tabel pismiennictwo.teza, pismiennictwo.autoteza i orzecznictwo.orzeczenie do nowego pokolenia w /danaco/kopie/danaco-lex/, z SUMY.sha256. Każdy wiersz nowych tabel ma bieg, więc DELETE … WHERE bieg = X cofa jeden bieg. Pokolenia wyniku przełącza wskaźnik. Kolekcja lex_tezy dostaje migawkę po zbudowaniu; cofnięcie to usunięcie kolekcji i powrót flagi. Jeśli Operator zechce mieć normę Portalu także w pismiennictwo.teza.norma, to tylko UPDATE partiami po zakresach id, po wcześniejszym COPY (id, norma) do pliku kopii. Domyślnie projekt tego nie robi.
* HARMONOGRAM ŁĄCZNIE. Około 8–9 dni pracy i 4–6 h biegów maszynowych. Etapy 1 i 7 (przygotowanie etykiet) mogą iść równolegle. Etap 4 może wejść po etapie 6 z przebudową pokolenia. Wymaganie „orzeczenie musi się pojawić” spełnia już etap 6, a etapy 7–8 dokładają wektor z normą i drogę opisową.

## Etapy

### Etap 0 — zabezpieczenie pomiarów, kopia, stan wyjściowy

**Czas:** praca 3–4 h; zrzut 10–30 min

1. Przenieść wyniki czterech badań z /tmp (katalog nietrwały) do repozytorium. 2. Zapisać rewizję kodu usługi zgodną z działającym procesem: tory.py i rozbior.py zmieniono na dysku o 12:16 bez restartu, trzeba to uzgodnić z równoległą sesją. 3. Zrzucić kopię tabel pismiennictwo.teza, pismiennictwo.autoteza i orzecznictwo.orzeczenie. 4. Zbudować zestaw kontrolny wymagania. Wzorzec dla jednostki to zbiór orzeczeń z publikowalną tezą o normie tej jednostki, liczony niezależnym parserem z /tmp/orz_norma. Próba: 10 artykułów z pomiaru plus 200 jednostek losowanych warstwowo po liczbie tez (ziarno 20260915). Do tego 144 zapytania starego zestawu i nowa kategoria „artykuł → orzeczenie według normy” w czterech zapisach: „art. 415 k.c.”, „415 kc”, „kc 415”, „art. 415 Kodeksu cywilnego”. 5. Zmierzyć stan wyjściowy na :8713.

**Sprawdzenie:** Zrzut: pg_restore --list zawiera 3 tabele; po odtworzeniu na bazie próbnej count(*) każdej tabeli równy produkcji w tej samej migawce; sumy sha256 zgodne. Stan wyjściowy odtwarza pomiar: 10 artykułów → 13 861 orzeczeń z normą (±1 %, różnica parsera 0–3 tezy), na stronach 1 jest 12, pokazana teza z tą normą 4/200, nieosiągalnych 4 670. Zestaw 144: P@5 i MRR zapisane jako próg nieregresji.

**Pliki:** `baza/dane-posrednie/normy-tez/pomiar-20260915/ (kopia /tmp/normy, /tmp/orz_norma, /tmp/tezy_wektor, /tmp/stara-baza-analiza)`, `uslugi/zapytania/kontrola/norma_wzorzec.py (nowy)`, `uslugi/zapytania/kontrola/zestaw-norma.tsv (nowy)`, `/danaco/projekty/danaco-core/baza-lex-data/dane/zestaw-kontrolny/zestaw.tsv (odczyt)`, `baza/kopia/kopia_zapasowa.sh (etap baza z listą tabel)`, `dzienniki/METRYKA-normy-tez-stan-wyjsciowy.json`

### Etap 1 — produkcyjny rozbiór normy

**Czas:** praca 1–1,5 dnia; bieg na 158 634 normach kilka minut; ocena ręczna 400 członów 2–3 h

Przenieść reguły R2 z /tmp/normy/rozwiaz.py do modułu produkcyjnego. Zakres: wszystkie człony, wyliczenia, dziedziczenie aktu z sąsiedniego członu, dopełniacz „Kodeksu/Prawa/Konstytucji”, „[1]”, „477 9 §”, numer bez „art”, dopisek Dz.U., indeks górny spłaszczony (tylko gdy jednoznaczny). Słownik tytułów jest jawny, każdy wiersz ma ELI sprawdzony w akty.akt. Kolejność słowników jest ustalona. Każde rozwiązanie dostaje metodę i pewność. Spisać jednostki, które mają spłaszczony numer_kanon w samej akty.jednostka.

**Sprawdzenie:** Na próbie 3 000 (ziarno 20260915) odsetek rozwiązanych równy R2 z raport.json z tolerancją ±0,5 pp: ai-baza 95,2 %, gpu 90,2 %, autoteza 99,1 %, Portal legalBasis 80,0 %, teza-yaml 98,4 %. Testy zielone: „art. 3989 § 1 k.p.c.” → KPC 398^9; „art. 69 § 1 i 2 kk” → KK 69 bez ogona „2 kk”; „art. 481 § 1 i 2 oraz art. 482 § 1 Kodeksu cywilnego” → KC 481 i KC 482; „art. 822 i 361 k.c.” → 2 jednostki; „778[1]”, „477 9 §”, „415 kc”, „158§3 kk”, akt_prawny z „(Dz.U. Nr 88, poz. 553 ze zm.)”. Ocena ręczna po 100 członów dla metod indeks-gorny-splaszczony, dziedziczenie-aktu, obciecie-litery i slownik-tytulow: metoda z wynikiem poniżej 98/100 nie wchodzi do warstwy 1. Liczba członów trafiających w spłaszczony numer_kanon (np. KPC „39314”) jest wypisana.

**Pliki:** `baza/ladowanie/normy_tez_rozbior.py (nowy; korzysta z baza/ladowanie/wspolne_89.py, uslugi/zapytania/skroty.py, akty.akt_oznaczenie, baza/dane-posrednie/akt_oznaczenie.tsv)`, `baza/dane-posrednie/normy-tez/slownik-tytulow.tsv (nowy)`, `baza/ladowanie/testy/test_normy_tez_rozbior.py (nowy)`, `baza/dane-posrednie/normy-tez/ocena-reczna-metod.tsv (nowy)`

### Etap 2 — tabele norm tez i wczytanie norm z bazy

**Czas:** praca 0,5 dnia; DDL poniżej 1 min; wczytanie 10–20 min; indeksy 1–3 min

1. Założyć pismiennictwo.norma_tezy, pismiennictwo.norma_tezy_jednostka i wspolne.pokolenie_aktywne; DDL z lock_timeout 5 s i ponowieniem. 2. Wczytać COPY-em partiami po 20 000 normy z pismiennictwo.teza (autoteza-ai-baza, autoteza-gpu) i pismiennictwo.autoteza, każdy wiersz z biegiem; najpierw tryb --sucho. 3. Zapisać wszystkie tezy, także nie-przeszla, z oznaczeniem — filtr działa dopiero przy budowie wyniku. 4. Policzyć zgodna_z_powolaniem. 5. Założyć indeksy CONCURRENTLY.

**Sprawdzenie:** Wierszy norma_tezy: ai-baza 89 349, gpu 23 086, autoteza 46 199 (razem 158 634), równo z niepustymi normami w tabelach źródłowych w tej samej migawce. Stan rozwiazana co najmniej: ai-baza 84 474, gpu 20 821, autoteza 45 685. Jednostek na tezę: 0 ≈ 7 654, 1 ≈ 140 447, 2 ≈ 7 863 (±2 %; rozbijane wyliczenia podniosą klasę 2+). Różnych jednostek ≈ 6 611. Orzeczeń z co najmniej jedną rozwiązaną normą 86 270, bez duplikatów 85 195, po bramce i do_publikacji 80 041 (±0,5 %). Jednostka 34374 (art. 398^9 KPC) ≈ 14 054 tez / 11 528 orzeczeń; 34106 (art. 233 KPC) ≈ 8 287 / 8 092. zgodna_z_powolaniem bliska pomiarowi: 415 KC 765/796, 233 KPC 4 608/8 094. W trakcie w pg_locks 0 zapytań usługi czekających na zamek, a mediana czasów usługi w dzienniku nie rośnie.

**Pliki:** `baza/schematy/22_normy_tez.sql (nowy; GRANT SELECT dla lex_odczyt)`, `baza/ladowanie/normy_tez_wczytanie.py (nowy)`, `baza/indeksy/12-normy-tez.sql (nowy, CREATE INDEX CONCURRENTLY)`, `dzienniki/METRYKA-normy-tez.json`

### Etap 3 — norma tez Portalu (legalBasis) i tez korpusu (teza-yaml)

**Czas:** praca 0,5–1 dnia; rozbiór XML 44 661 rekordów 20–40 min; wczytanie poniżej 5 min

1. Z pola szczegoly rekordów portal-ms-tresc wyciągnąć <legalBases>/<legalBasis> dla tez Portalu i dopasować je do pismiennictwo.teza (pochodzenie='portal-orzeczen'), tak jak w pomiarze (42 721 dopasowanych). 2. Rozwiązać normy rozbiorem z etapu 1 i dopisać je jako nowy bieg z zrodlo_normy=portal-legalbasis. References nie są używane. 3. Dla tez bazy zastanej wziąć teza-yaml (powolanie zrodlo='teza-yaml' i nagłówki korpusu). Normę przypiąć do tezy wtedy, gdy nagłówek wskazuje tezę albo orzeczenie ma dokładnie jedną tezę bazy zastanej; resztę odłożyć i policzyć. 4. Dla 252 tez portalms ze starej bazy spróbować dopasowania do legalBasis po sygnaturze i dacie.

**Sprawdzenie:** Portal: 42 721 tez dopasowanych, 33 127 z legalBasis, 9 594 bez (suma 42 721). Rozwiązanych co najmniej 25 956 tez, orzeczeń dołożonych ≈ 25 856 (±1 %). CHECK na zrodlo_normy wyklucza references (0 wierszy). teza-yaml: 3 555 z 3 616 członów rozwiązanych, 2 330 orzeczeń; liczby tez przypiętych jednoznacznie i odłożonych wypisane osobno. Łącznie orzeczeń z co najmniej jedną tezą o normie rozwiązanej ≈ 114 388, bez duplikatów ≈ 113 096. Losowa próba 100 tez Portalu oceniona ręcznie: jednostka zgodna z legalBasis co najmniej 95/100.

**Pliki:** `baza/ladowanie/normy_tez_portal.py (nowy; źródło zrodla/03-orzecznictwo/portal-ms-tresc/*.jsonl, porównanie z baza/dane-posrednie/normy-tez/pomiar-20260915/normy/portal_ref.jsonl)`, `baza/ladowanie/normy_tez_yaml.py (nowy; zrodla/03-orzecznictwo/powiazania/orzeczenie_przepisy.*.jsonl.zst)`, `dzienniki/METRYKA-normy-tez-portal.json`

### Etap 4 — druga runda: słowniki i akt dla norm bez aktu

**Czas:** praca 1 dzień z ręczną kontrolą; bieg poniżej 15 min; po etapie 6 dochodzi przebudowa pokolenia wyniku 30–60 min

Domknąć największe kategorie nierozwiązanych wyłącznie z danych. Słownik tytułów: ustawa o emeryturach i rentach z FUS i jej warianty (ponad 2 000 członów), ustawa o skardze z 17.06.2004, Karta Nauczyciela, zaopatrzenie emerytalne funkcjonariuszy z 18.02.1994. Słownik skrótów: u.o.k.k, uokik, u.s.m, uSN, k.h, d.kpk — tylko gdy akt z jednostkami jest w akty.akt. Normy bez aktu: (a) ten sam numer z aktem rozwiązanym w sąsiedniej tezie tego orzeczenia, metoda akt-z-sasiedniej-tezy; (b) dokładnie jedna jednostka z tym numerem w powołaniach tego orzeczenia o pewności co najmniej 0,95 (teza-yaml, przypisanie*, portalms-xlexlink), metoda akt-z-powolania-jednoznacznego; (c) w pozostałych przypadkach norma zostaje bez aktu. Numeru spoza aktu (błędny akt w źródle) nie podmieniać. Nowy bieg; stary zostaje do porównania.

**Sprawdzenie:** Tabela przed i po dla każdej kategorii z pomiaru. Nierozpoznany tytuł: ai 3 324, gpu 1 290, autoteza 165, Portal 3 168. Skrót: ai 562, gpu 625, autoteza 106, Portal 1 373, teza-yaml 44. Bez aktu: ai 618, gpu 159, Portal 1 360. Każda odzyskana grupa ma próbę 50 ocenioną ręcznie z wynikiem co najmniej 49/50. „Numer spoza aktu” (ai 102, gpu 19, autoteza 34, Portal 59, teza-yaml 16): przyrost 0. Przypisań akt-z-powolania-jednoznacznego przy co najmniej 2 powołaniach z tym numerem: 0.

**Pliki:** `baza/dane-posrednie/normy-tez/slownik-tytulow.tsv`, `baza/dane-posrednie/normy-tez/slownik-skrotow-tez.tsv (nowy)`, `baza/ladowanie/normy_tez_rozbior.py`, `baza/ladowanie/normy_tez_wczytanie.py (--bieg druga-runda)`, `baza/dane-posrednie/normy-tez/nierozwiazane-po-rundzie-2.tsv`

### Etap 5 — pokolenie wyniku przepisu (warstwy 1–3 z pozycją)

**Czas:** praca 1 dzień; budowa 15–45 min, indeks 5–10 min; przy load1 powyżej 20 do 2×

1. Zbudować orzecznictwo.wynik_przepisu_<pokolenie> jednym INSERT … SELECT z row_number() OVER (PARTITION BY jednostka_id ORDER BY warstwa, klucze porządku). Warstwa 1 z norma_tezy_jednostka, z filtrami publikowalności, progiem pewności i duplikat_do orzeczenia; warstwa 2 z przepis_glowny_id; warstwa 3 z powolanie według źródeł z decyzji. Wyrażenia rangi biorę z zlozenie.py (ranga_sql, stan_sql) — jedno źródło prawdy. 2. Założyć unikalny indeks (jednostka_id, pozycja) CONCURRENTLY. 3. Aktywować wskaźnik w wspolne.pokolenie_aktywne dopiero po odbiorze instancji próbnej w etapie 6.

**Sprawdzenie:** (a) Kompletność: antyzłączenie publikowalnych par (jednostka, orzeczenie) z norma_tezy_jednostka do warstwy 1 zwraca 0. (b) Warstwa 1 dla 10 artykułów równa wzorcowi z etapu 0 z różnicą do 1 %. Przed filtrem bramki: 415 KC 796, 233 KPC 8 094, 58 KC 925, 471 KC 611, 7 KPK 1 506, 178a KK 377, 138 KPA 3, 30 KP 178, 5 KC 487, 361 KC 875; po filtrze liczby z wzorca po bramce. Nieosiągalnych 0 zamiast 4 670. (c) Spójność: dla każdej jednostki max(pozycja) = count(*); 0 powtórzonych par (jednostka, orzeczenie); 0 wierszy warstwy 1 za wierszem warstwy 2 lub 3; 0 orzeczeń z duplikat_do. (d) Warstwa 2 = count(przepis_glowny_id = J) minus część wspólna z warstwą 1 i duplikaty. (e) EXPLAIN strony dla jednostki 34106: Index Scan po unikalnym indeksie, bez węzła Sort, poniżej 2 ms.

**Pliki:** `baza/ladowanie/wynik_przepisu_budowa.py (nowy)`, `baza/indeksy/12-normy-tez.sql (indeks pokolenia CONCURRENTLY)`, `baza/schematy/22_normy_tez.sql (wspolne.pokolenie_aktywne)`, `baza/walidacja/walidacja_budowy.py (nowe kontrole)`, `dzienniki/METRYKA-wynik-przepisu.json`

### Etap 6 — złożenie odpowiedzi w usłudze

**Czas:** praca 1,5 dnia; instancja próbna i porównanie 1–2 h; przełączenie to restart usługi (kilka sekund)

1. _orzeczenia_pg czyta aktywne pokolenie po pozycji; stara ścieżka po przepis_glowny_id zostaje za flagą LEX_ZLOZENIE. 2. Nowa funkcja tez strony: jedno zapytanie dla 20 orzeczeń po teza i autoteza z norma_tezy. Norma stoi przed tezą, tezy pasujące do J idą pierwsze, bez fragmentów uzasadnienia i duplikatów, bramka według decyzji. 3. orzeczen_nastepna_strona = pozycja. Dochodzą pola droga i orzeczen_z_norma. 4. POST /zapytanie i GET /akty/{eli}/{jednostka} przyjmują od i orzeczen. Nieznane klucze (np. zloz_rag) są zgłaszane w odpowiedzi zamiast cichego pominięcia. 5. GET /orzeczenia/{nr} zwraca tezy z normą. 6. Skład plikowy dostaje eksport wyniku i tez z normą albo jawne zrodlo_danych. 7. Uruchomić instancję próbną :8714 z osobnym dziennikiem, porównać, przełączyć :8713.

**Sprawdzenie:** Na :8714 dla 10 artykułów przy stronie 20: pozycji z droga=norma-tezy 20/20 dla 9 artykułów i wszystkie istniejące (3) dla art. 138 KPA, razem 183 wobec 12 dziś. Pierwsza teza każdej z tych pozycji ma normę wskazującą ten artykuł: 183/183 wobec 4/200. Pozycji warstwy 1 z tezy = []: 0 (dziś przy 233 KPC 5 297 osiągalnych z pustymi tezami). Fragmentów uzasadnienia wśród tez: 0. Sklejenie stron 1–25 dla 233 KPC daje pozycje 1–500 bez powtórzeń i luk. Czasy: mediana złożenia do 5 ms (dziś 1,5–3,9 ms), p95 do 15 ms, mediana zapytania opisowego do 92,9 ms + 10 %. Zestaw 144: P@5 i MRR nie niższe niż w etapie 0. Po przełączeniu :8713 powtarza wyniki :8714 1:1 na całym zestawie.

**Pliki:** `uslugi/zapytania/zlozenie.py`, `uslugi/zapytania/usluga.py`, `uslugi/zapytania/buduj_indeksy.py`, `uslugi/zapytania/pomiar.py`, `uslugi/zapytania/KONTROLA-ZAPYTAN.md`, `uslugi/zapytania/kontrola/zestaw-norma.tsv`

### Etap 7 — kolekcja wektorów tez lex_tezy

**Czas:** praca 1 dzień; etykiety 5–10 min; wektory: pody L40S około 1 min liczenia albo procesor 62–82 min przy 12 wątkach i load1 poniżej 10 (do 2× przy równoległej sesji); zasilenie i HNSW 10–20 min; migawka 2–3 min

1. Zbudować etykiety w wariancie wybranym przez Operatora (rekomendacja B): „{Art. N § M} · {nazwa_aktu()} · {skroc(teza,150)}”. Tylko tezy publikowalne z rozwiązaną normą wiodącą; deduplikacja po etykiecie z listą teza_ref. 2. Policzyć wektory BGE-M3 (okno 128, sentence_embedding, normalizacja) — na podach według decyzji 17 albo na procesorze. 3. Utworzyć lex_tezy, zasilić, założyć indeksy ładunku i tabelę mapującą pismiennictwo.wektor_tezy. 4. Zrobić migawkę kolekcji. 5. Układ uzgodnić z sesją budującą lex_przepisy_rozczl.

**Sprawdzenie:** Wierszy etykiet = points_count lex_tezy = różnych punkt_id w pismiennictwo.wektor_tezy; dla samych tez z bazy B ≈ 120 350 z 158 187, z Portalem więcej (liczba z etapu 3). indexed_vectors_count = points_count, 0 segmentów bez HNSW. Etykiet z członem 1 różnym od numer_kanon jednostki (spłaszczonych): 0. Etykiet powyżej 128 tokenów: do 0,3 % (pomiar 270 z 158 187). Filtr jednostki_id = 34106 zwraca tyle teza_ref, ile tez ma warstwa 1 dla art. 233 KPC. lex_przepisy i lex_akty bez zmian: 90 043 i 155 039 punktów. pomiar_trudny.py na prawdziwej kolekcji: zapytanie adresowe MRR co najmniej 0,80 i traf@10 co najmniej 29/30, zapytanie tytułem MRR co najmniej 0,75 (pomiar B: 0,830 i 0,787). Migawka z sumą sha256 w pokoleniu kopii.

**Pliki:** `katalogowanie/buduj_etykiety_tez.py (nowy; nazwa_aktu() i skroc() z katalogowanie/buduj_etykiety_v2.py)`, `katalogowanie/licz_wektory_onnx.py (bez zmian)`, `katalogowanie/zasil_qdrant_tezy.py (nowy; wzór katalogowanie/zasil_qdrant.py)`, `baza/schematy/22_normy_tez.sql (pismiennictwo.wektor_tezy)`, `zrodla/wyciag/wektory/etykiety-tezy-v1.jsonl`, `zrodla/wyciag/wektory/KONTROLA-ETYKIETY-TEZ.md`

### Etap 8 — tor tez w zapytaniach opisowych

**Czas:** praca 1 dzień; pomiar 1–2 h

1. TorWektorowy pyta lex_tezy tym samym wektorem zapytania (top 40); trafienia oddają głosy na jednostka_id z wagą 1/(10+pozycja), z progiem. Wynik wchodzi do RRF jako tor tezy-norma. 2. Opcjonalnie, jeśli Operator zdecyduje: czoło warstwy 1 dla zapytania opisowego z Qdrant z filtrem jednostki_id. 3. Poprawić opis toru pełnotekstowego, który w tory.py:417–419 obiecuje tezy, a pyta tylko brzmienia. 4. Zaktualizować kontrolę zapytań.

**Sprawdzenie:** Zestaw opisowy co najmniej 60 zapytań (tytuły jednostek i potoczne z zestawu 144, np. „swobodna ocena dowodów”). Przepis wzorcowy w top 5 nie rzadziej niż bez toru tez; przy potocznych cel co najmniej +5 pp. Dla przepisu na pozycji 1 strona orzeczeń zaczyna się od droga=norma-tezy w 100 % przypadków z niepustą warstwą 1. Adresowe bez regresji: klucz-przepis 14/14. Mediana zapytania opisowego rośnie najwyżej o 5 ms. Pozycji orzeczeń spoza trzech dróg (przyjętych samym cosinusem): 0.

**Pliki:** `uslugi/zapytania/tory.py`, `uslugi/zapytania/rrf.py`, `uslugi/zapytania/zlozenie.py`, `uslugi/zapytania/pomiar.py`, `uslugi/zapytania/KONTROLA-ZAPYTAN.md`, `uslugi/zapytania/kontrola/zestaw-norma.tsv`

### Etap 9 — odbiór, dokumentacja, kopia pokolenia

**Czas:** praca 0,5 dnia; kopia 30–60 min

1. Wpisać rozstrzygnięcia Operatora jako nową decyzję. 2. Zaktualizować plan: rozdz. 8.1 (norma tezy), 12 (kolekcja tez obok przepisów) i 13.2 (trzy warstwy). 3. Dołożyć stałe kontrole do walidacji budowy, w tym „tezy z normą bez wiersza w norma_tezy = 0” na wypadek dopisania tez przez naprawy po biegu. 4. Zrobić pokolenie kopii z nowymi tabelami i migawką lex_tezy.

**Sprawdzenie:** walidacja_budowy.py: kontrole z etapów 2, 5 i 7 zielone, w tym tez z normą bez norma_tezy = 0. KOPIA.json nowego pokolenia zawiera norma_tezy, norma_tezy_jednostka, aktywne wynik_przepisu i migawkę lex_tezy; sumy zgodne. sprawdz_odtworzenie.sh: liczby wierszy równe produkcji. Poprzednie pokolenie wyniku usunięte dopiero po 7 dniach bez cofnięcia.

**Pliki:** `dokumentacja/DECYZJE-OPERATORA.md`, `dokumentacja/PLAN-BUDOWY-I-INDEKSACJI.md`, `dokumentacja/STAN-BUDOWY.md`, `dokumentacja/KOPIA-ZAPASOWA.md`, `dokumentacja/SRODOWISKO-PRODUKCYJNE.md`, `baza/kopia/kopia_zapasowa.sh`, `baza/walidacja/walidacja_budowy.py`

## Luki danych

* TEZY PORTALU BEZ NORMY W ŹRÓDLE: 9 594 z 42 721 w bazie (brak legalBasis). Normy na poziomie tezy nie ma skąd wziąć, bo references to przepisy całego orzeczenia (27 213 tez Portalu miałoby 6 i więcej jednostek). Propozycja: te orzeczenia idą warstwą 2/3. Wcześniej sprawdzić niewczytany katalog zrodla/03-orzecznictwo/portal-ms-brakujace (pole odwolania: ISAP, artykuł, paragraf). Użycie references przy dokładnie jednej jednostce to decyzja Operatora i najpierw wymaga policzenia.
* TEZY PORTALU Z NIEROZWIĄZANYM legalBasis: 7 171 z 33 127. Przyczyny: tytuł 3 168 (FUS ponad 1 000 wariantów), skrót 1 373 („ustawy o FUS” 230, „kk i in” 73, „TUE” 50), bez aktu 1 360, bez artykułu 858, sam § 139, wyliczenia 125, unijne 79, numer spoza aktu 59. Odzysk: słowniki tytułów i skrótów (etap 4). Dla braku aktu: sąsiednia teza albo jednoznaczne powołanie tego orzeczenia. Norma bez artykułu i unijna zostaje tekstem, bez jednostki.
* AUTOTEZY ai-baza NIEROZWIĄZANE: 4 875 z 89 349, plus 11 bez normy. Przyczyny: tytuł 3 324 (FUS 890, skarga z 2004 r. ok. 305, „ustawy emerytalnej” 101, Karta Nauczyciela 57), bez aktu 618, skrót 562 („n. uSN” 31, „u.o.k.k” 30, „u.s.m” 29, „uokik” 21), unijne 125, numer spoza aktu 102, § rozporządzenia 96, akt bez jednostek 12, ogólnikowe „ustawy/dekretu” 10, puste 11. Plik źródłowy nie ma akt_prawny, więc dla 618 norm bez aktu jedyne źródła to sąsiednia teza lub jednoznaczne powołanie. Tam, gdzie oba zawodzą, norma zostaje nierozwiązana.
* AUTOTEZY gpu NIEROZWIĄZANE: 2 265 z 23 086, plus 2 bez normy. Przyczyny: tytuł 1 290 (FUS 258), skrót 625 („k.h” 79, „kpk z 1969 r” 37, „ustawy o FUS” 34, „kk z 1969 r” 23, „d.kpk” 18), bez aktu 159, unijne 75, § 48, akt bez jednostek 32 (dekrety z 1946 r., ustawy z 1957–1958 r.), numer spoza aktu 19. Kodeksy historyczne rozwiązywać tylko wtedy, gdy akt z jednostkami jest w akty.akt — najpierw to sprawdzić; akty bez jednostek zostają nierozwiązane z powodem.
* AUTOTEZY PANA PARAGRAFA (pismiennictwo.autoteza): 514 nierozwiązanych z 46 199 i 768 pustych (763 blad-formatu). Przyczyny: tytuł 165 (zaopatrzenie emerytalne funkcjonariuszy z 18.02.1994, skarga z 17.06.2004), unijne 145 (883/2004, 261/2004, TFUE), skrót lub akt_prawny 106, § 45, numer spoza aktu 34 (np. „art. 385^1 § 1 | KPC”), akt bez jednostek 16. Dla 768 pustych nie ma źródła normy — orzeczenia idą warstwami 2/3.
* TEZY BAZY ZASTANEJ: 4 767. teza-yaml daje normę tylko tezom 2 330 orzeczeń (3 616 członów, 61 nierozwiązanych: skrót 44 — „k.c. k”, „u.s.u.s” — i numer spoza aktu 16). Pozostałe, m.in. portalms 252 i sn 213, normy tezy nie mają. Portalms: dopasowanie do legalBasis po sygnaturze i dacie. sn i korpus-md bez nagłówka: brak źródła, zostają bez normy w warstwach 2/3. Artykułu z treści tezy nie wydobywamy. Przy orzeczeniach z kilkoma tezami bez rozstrzygnięcia z nagłówka liczba odłożonych wychodzi w etapie 3.
* FRAGMENTY UZASADNIENIA: 747 362. Nie są tezami (decyzja 43) i nie wchodzą do warstwy 1. Ich orzeczenia (przypisanie* dla 214 458) wchodzą warstwą 3 z pewnością 1,0 i nie są pokazywane jako tezy.
* ZIARNISTOŚĆ: akty.jednostka ma tylko poziomy art i par, więc § i ust. z normy nie mają własnej jednostki. Dopisek zostaje w norma_tezy_jednostka.dopisek. „art. 233 § 2 k.p.c.” da wszystkie tezy do art. 233; zawężenie po § jest możliwe tylko w porządku (decyzja), a dokładne dopiero po dodaniu poziomu paragrafu w jednostkach (poza zakresem).
* WIARYGODNOŚĆ PRZYPIĘCIA (ryzyko fałszywych trafień). Tylko przez spłaszczony indeks górny rozwiązano 8 737 członów ai-baza, 2 597 gpu i 365 teza-yaml. Część numer_kanon w akty.jednostka też jest spłaszczona (KPC „39314”, „3933”, „4241”, „69313”). Dziedziczenie aktu dotyczy 3 305 członów, obcięcie litery 172. Błędny akt w źródle daje ciche trafienie. Sygnałem jest zgodna_z_powolaniem=false: przy 233 KPC zgodnych jest tylko 4 608 z 8 094. Ręczna kontrola 72 norm to za mała próba — etap 1 ocenia 400 członów.
* BRAK ODCZYTU, NIE BRAK NORMY: 37 020 orzeczeń z-autoteza ma autotezę wyłącznie w pismiennictwo.autoteza (dziś tezy []). 33 840 tez ma bramkę nie-przeszla (28 122 ai + 5 718 gpu), a 1 166 to duplikaty Portalu. Naprawia to etap 6 bez zmian danych.
* BŁĘDNE PRZEPISY GŁÓWNE: na stronach 1 są sprawy cywilne pod art. 7 KPK (III CSK 173/13 z powolanie-teza-yaml) i powtórzone sygnatury bez duplikat_do (III KK 432/14, Ts 103/09). Warstwa 1 nie opiera się na przepisie głównym, ale warstwa 2 odziedziczy te błędy. Liczbę par (sygnatura_norm, data) usuniętych odsiewem wypisać w etapie 5.

## Decyzje dla Operatora

* BRAMKA. Czy tezy z bramka='nie-przeszla' (33 840) liczą się jako „pełne tezy” w warstwie 1 i w wyświetleniu? Bez filtra warstwa 1 z danych bazy obejmuje 86 270 orzeczeń, z filtrem 80 041. Rekomendacja: z filtrem, bo w schemacie bramka „kieruje do przeglądu”. Tezy nie-przeszla zostają widoczne jako tezy dalsze, z oznaczeniem.
* WARIANT ETYKIETY WEKTORA. B: teza do 150 znaków, zgodny z decyzją 37; adresowe MRR 0,830, zapytanie tytułem 0,787; liczenie 62–82 min na procesorze. A: cała teza w oknie 128; ucina 42,5 % etykiet, MRR 0,773/0,781, sprzeczny z „dłuższych wektorów się nie tworzy”. C: z tytułem jednostki; MRR 0,919, ale wykracza poza dosłowne brzmienie wymogu i ma wynik zawyżony. Rekomendacja: B.
* NORMY ZŁOŻONE W WEKTORZE. Jeden punkt na tezę z normą wiodącą w członie 1, a normy poboczne w ładunku i dokładnie w warstwie 1 (rekomendowane). Albo punkt na każdą parę (teza, jednostka), około 9 % punktów więcej.
* PORZĄDEK W WARSTWIE 1. (a) Czy norma wiodąca idzie przed poboczną? (b) Czy zapytanie z § podnosi tezy z tym samym dopiskiem? (c) Czy tezy szablonowe o identycznej treści spychać za unikalne? Szablon art. 233 § 1 KPC powtarza się 5 323 razy, art. 398^9 KPC ma 14 054 tez. (d) Czy przy zapytaniu opisowym pierwsze 5 pozycji warstwy 1 układać podobieństwem tezy do zapytania zamiast rangą organu?
* WARSTWA 3. Czy wchodzą powołania ze skanu treści (zrodlo=tekst, pewność 0,8; 11,47 mln wierszy; przy 233 KPC 120 382 orzeczeń), czy tylko teza-yaml, przypisanie, przypisanie-sekcja i portalms-xlexlink? Tabela wyniku ma około 3,3 mln wierszy bez tekstu i 14,7 mln z tekstem. Rekomendacja: bez tekstu albo tekst tylko wtedy, gdy warstwy 1–2 dają mniej niż 20 orzeczeń.
* PORTAL REFERENCES JAKO NORMA ZASTĘPCZA dla 9 594 tez bez legalBasis, tylko gdy references zawiera jedną jednostkę: tak czy nie? Rekomendacja: nie, bo to norma orzeczenia, nie tezy.
* teza-yaml jako norma tez bazy zastanej (2 330 orzeczeń) — przyjąć jako normę redakcyjną tezy? Rekomendacja: tak.
* PRÓG METOD HEURYSTYCZNYCH. Dotyczy spłaszczonego indeksu górnego (ok. 11 700 członów), dziedziczenia aktu (3 305), obcięcia litery (172), aktu z sąsiedniej tezy i z jednoznacznego powołania. Proponowany próg wejścia do warstwy 1: co najmniej 98/100 w ocenie ręcznej. Metoda poniżej progu nie wchodzi do warstwy 1.
* AKTY HISTORYCZNE. Czy samo „k.k.” lub „k.p.k.” w orzeczeniu sprzed wejścia w życie kodeksów z 1997 r. wiązać z kodeksem z 1969 r. po dacie orzeczenia? Czy tylko przy jawnym „z 1969 r.” lub „d.k.k.”? Rekomendacja: tylko jawne, bo data orzeczenia nie przesądza stosowanej ustawy.
* ŚWIADOMY ZAKRES. Akty unijne i międzynarodowe (125 + 75 + 145 + 79 członów, poza korpusem DU/MP), normy bez artykułu (858 w Portalu) i akty bez jednostek (12 + 32 + 16): norma pokazywana tekstem, orzeczenie nie trafia pod żaden przepis po normie. Zapis jak w decyzjach 40–42.
* ZMIANA KONTRAKTU ODPOWIEDZI. Tezy stają się obiektami {norma, akt, jednostka, teza, pochodzenie, pasuje_do_przepisu}, dochodzą pola droga i orzeczen_z_norma, a stronicowanie idzie po pozycji. tezy_tekst zostaje przez jedno wydanie. Potrzebna zgoda na zmianę dla agentów korzystających z usługi.
* ODEJŚCIE OD PLANU. Rozdz. 12 mówi „jeden punkt w Qdrant na jednostkę, nie na orzeczenie”, a rozdz. 13.2 przewiduje jedną drogę po przepisie głównym. Projekt od tego odchodzi — zatwierdzić to nową decyzją. Druga sprawa: czy zapisywać normę Portalu także w pismiennictwo.teza.norma (UPDATE partiami z kopią). Rekomendacja: nie; norma żyje w norma_tezy.
* WEKTORY: liczyć na podach L40S (decyzja 17, około 1 min liczenia) czy na procesorze serwera (62–82 min, do 2× przy równoległej sesji)?

## Decyzje Operatora dopięte w trakcie budowy (15.09)

- **Tezy z negatywną kontrolą cytatu wchodzą do warstwy 1.** „Lepiej kiepska teza niż żadna.”
  Dotyczy 33 840 tez (`bramka = 'nie-przeszla'`), z których 33 828 ma normę, dla 17 032 orzeczeń.
  Wchodzą do warstwy 1 na równi z pozostałymi, oznaczone flagą `kontrola-cytatu`, żeby dało się je
  odróżnić w wyświetleniu. Zdejmuje to wcześniejsze założenie robocze `bramka <> 'nie-przeszla'`.
- **Zgoda na przełączenie produkcji** po przejściu weryfikacji na instancji próbnej :8714.

## Etap 1 zrobiony (15.09) — produkcyjny rozbiór normy

Moduł `baza/ladowanie/normy_tez.py` (zamiast roboczej nazwy `normy_tez_rozbior.py`), słownik jawny
`baza/ladowanie/normy_tez_slownik.tsv` (395 wierszy, ELI każdego sprawdzany w `akty.akt` przy
wczytaniu), testy `baza/ladowanie/test_normy_tez.py` (25, zielone), pomiar
`kontrola/orzeczenia-po-normie/etap1/pomiar.py` → `etap1/raport.json`, próba tej samej treści co
w R2: `etap1/probka-3000-R2.json`. Wyciąg `<legalBasis>` z XML Portalu przeniesiony do modułu
(`legal_basis_portalu`) — odtwarza pomiar R2 co do wiersza (42 721 tez, 33 127 z podstawą prawną).

**Odsetek norm rozwiązanych** (≥ 1 jednostka; próba 3 000 z ziarnem 20260915, te same klucze co R2):

| źródło | R2 | teraz, przed słownikiem tytułów | teraz, po | pełny zbiór po |
|---|---:|---:|---:|---:|
| autoteza-ai-baza | 95,2 % | 95,6 % | **97,5 %** | 97,1 % (86 746 / 89 349) |
| autoteza-gpu | 90,2 % | 90,7 % | **93,5 %** | 93,3 % (21 537 / 23 086) |
| pismiennictwo.autoteza | 99,1 % | 99,1 % | **99,4 %** | 99,2 % (45 816 / 46 199) |
| Portal legalBasis | 80,0 % | 86,1 % | **90,8 %** | 90,1 % (29 845 / 33 127) |
| baza zastana teza-yaml | 98,4 % | 99,0 % | **99,1 %** | 99,1 % (3 583 / 3 616) |

Żadne źródło nie spadło poniżej R2 ani przed dołożeniem słowników etapu 4, ani po. Na 15 000 norm
próby przybyło 525 rozwiązanych, ubyło 5 (wszystkie z powodu `rok-aktu-niezgodny`, czyli tam, gdzie
R2 przypinał akt z innego rocznika). Przypięć jednostek: +1 085, −158 — ubytki to w większości
poprawki (R2 wiązał „art. 4 ust. 3 TUE” z ustawą o SN, „art. 31 USUS” z Ordynacją podatkową,
„art. 116 ordynacji podatkowej” z ordynacją z 1934 r.).

**Różnice wobec R2 wprowadzone świadomie** (opisane w module):
1. **wyliczenia numerów** — „art. 822 i 361 k.c.” daje dwie jednostki (metoda `wyliczenie`);
2. **rok aktu** — rok zapisany wprost musi się zgadzać z aktem; gdy słownik wskazał inny rocznik,
   akt szukany jest po tytule **i** roku wprost w `akty.akt` (droga `tytul-z-rokiem`), a gdy takiego
   aktu nie ma, norma zostaje nierozwiązana z powodem `rok-aktu-niezgodny` (167 członów w całości
   zbiorów) zamiast cichego przypięcia do cudzego aktu;
3. **dziedziczenie aktu tylko dla członu bez własnego oznaczenia** — R2 dziedziczył także przy
   nierozpoznanym skrócie i dawał fałszywe trafienia („art. 31 USUS” → Ordynacja podatkowa);
4. **litera numeru** — „art. 224 b k.k.” to art. 224b, nie art. 224; gdy numeru z literą nie ma
   w akcie, zostaje metoda `obciecie_litery` do ręcznej oceny;
5. **łączniki** „w zb. z”, nawiasy kwadratowe („art. 386 § 1 [kpc]”), „k. c.” z odstępem,
   „417^1^§2kc”, „47714par. 1” — zapisy, na których R2 gubił człon.

**Metody przypięcia** (całość zbiorów, 220 tys. przypięć): `dokladny` 191 658, `splaszczony_indeks`
11 556, `dziedziczony_akt` 5 452, `slownik_tytulow` 4 681, `numer_bez_art` 3 588, `wyliczenie` 1 907,
`obciecie_litery` 185, `tytul_z_rokiem` 96, `akt_zastepczy` 136 (plus połączenia). Do weryfikacji
ręcznej: `kontrola/orzeczenia-po-normie/probka-przypiec.jsonl` — 1 386 przypięć, po 100 z każdej
metody (albo wszystkie, gdy mniej), z normą, dopiskiem, tytułem aktu, początkiem obowiązującego
brzmienia jednostki i początkiem tezy; kolumny `ocena` i `uwaga` czekają na oceniającego.
Próg wejścia metody heurystycznej do warstwy 1 (≥ 98/100) rozstrzyga się po tej ocenie.

Jednostek ze spłaszczonym `numer_kanon` w samej `akty.jednostka` (szacunek: KPC „39314”, „4241”):
**779**; trafiają w nie 541 członów (ai-baza 172, gpu 335, autoteza 12, Portal 12, teza-yaml 10).

### Założenia robocze etapu 1 (do potwierdzenia przez Operatora)

Zapisane w kodzie jako `normy_tez.ZALOZENIA_DO_POTWIERDZENIA`:

- warstwa 1 bierze tezy `postac='teza'` i `duplikat_do IS NULL`; **bramka nie odsiewa** (decyzja
  Operatora z 15.09 wyżej — tezy `nie-przeszla` idą z flagą `kontrola-cytatu`); autotezy
  z `pismiennictwo.autoteza` tylko `do_publikacji`; tezy odfiltrowane zostają w tabelach norm
  z oznaczeniem;
- norma z teza-yaml jest normą tezy bazy zastanej; Portal `<references>` **nie** jest normą tezy;
- akty historyczne („k.k. z 1969 r.”, „d.k.p.k.”) tylko przy jawnym zapisie — data orzeczenia
  aktu nie wybiera;
- metoda heurystyczna wchodzi do warstwy 1 dopiero po ≥ 98 % trafnych przypięć w ocenie próby;
- warstwa 2 to `przepis_glowny_id`, warstwa 3 to `orzecznictwo.powolanie` bez `zrodlo='tekst'`;
- w warstwie 1 norma wiodąca (pierwszy człon normy) idzie przed poboczną;
- skróty `u.o.k.k.`/`uokik` bez roku wiążemy z ustawą z 16.02.2007 (DU/2007/331); „art. 8 uokik”
  w znaczeniu ustawy z 2000 r. da przypięcie błędne — to najsłabszy wiersz słownika etapu 4;
- `k.h.` (Kodeks handlowy, DU/1934/502) zostaje nierozwiązany: akt jest w `akty.akt` bez jednostek.

## Weryfikacja rozbioru i poprawki (15.09, przed etapem 2)

Niezależna ocena prawna próbki `probka-przypiec.jsonl` (1 386 przypięć, 29 metod) dała
1 250 trafnych, 136 błędnych — trafność łączna 90,2 %. Wynik wszedł do kodu tak:

**Metoda wycofana z rozbioru.** `obciecie_litery` — 0/118 trafnych. Obcięcie litery
z numeru artykułu zawsze wskazuje **inny** przepis niż norma („art. 183a KP” → art. 183,
„art. 209a § 1 k.k.” → art. 209, „art. 198a PZP” → art. 198 ustawy z 2019 r.). Ścieżka
usunięta z `normy_tez._znajdz_numer`; numer z literą, którego w akcie nie ma, zostaje
nierozwiązany. Przy okazji „art. 183a KP” trafia teraz poprawnie w art. 18^3a Kodeksu
pracy (zasada niedyskryminacji) drogą `splaszczony_indeks`.

**Zły kodeks przy skrócie historycznym.** „art. 4 d.kpk”, „art. 128 d.u.s.p.” były
tokenizowane jako numer „4 d” / „128 d”, po czym litera lądowała pod obcięciem, a aktem
zostawał kodeks bieżący. Litera numeru oddzielona spacją jest teraz rozpoznawana tylko
przed spacją, przecinkiem i średnikiem — nigdy przed kropką skrótu. Człon idzie drogą
słownikową, która akty historyczne obsługuje poprawnie (k.p.k. z 1969 r.).

**Granica numeru i paragrafu w wyliczeniu bez „§”.** „art. 58 1 i 3 k.c.” trafiało
w art. 3 k.c., „art. 437 1 i 2 kpk” w art. 2 k.p.k. Pierwsza liczba po numerze artykułu
jest paragrafem, więc i następne liczby wyliczenia są paragrafami, nie artykułami.

**Ustawa nowelizująca nie zastępuje nowelizowanej.** Skrócony tytuł („u.KSSiP”) mógł
trafić w ustawę „o zmianie ustawy o …”. Akt nowelizujący zostaje w `tytul_rok` wyłącznie
pod kluczem, który sam mówi o zmianie.

**Metoda poniżej progu, zostawiona w tabeli z oznaczeniem.** `dziedziczony_akt` —
92,1 % trafnych (dziedziczenie aktu bierze go z niewłaściwej strony wyliczenia:
„art. 174 ustawy o FUS, art. 7, 15, 24, art. 233 kpc” daje art. 7 pod k.p.c.). Zgodnie
z progiem ≥ 98 % ta metoda **i każde jej złożenie** nie wchodzą do warstwy 1: wiersze są
w `norma_tezy_jednostka` z `do_warstwy_1 = false`. Rozstrzyga o tym jedna funkcja
`normy_tez.do_warstwy_1()` i stała `METODY_PONIZEJ_PROGU`, żeby nie było dwóch prawd.
Naprawa samego dziedziczenia (wybór strony wyliczenia) to praca na osobny etap.

`wyliczenie` miało 98,0 % dokładnie na progu; po poprawce granicy numeru i paragrafu
oba błędy z próbki znikają, więc metoda wchodzi do warstwy 1.

Testy: `baza/ladowanie/test_normy_tez.py`, 33 przypadki, zielone.

## Etapy 2 i 3 zrobione (15.09) — tabele norm tez i wczytanie

Tabele (`baza/schematy/22_normy_tez.sql`, wyłącznie CREATE TABLE):

- `pismiennictwo.norma_tezy` — wiersz na tezę albo autotezę z normą; `teza_id`
  i `autoteza_id` z CHECK-iem „dokładnie jedno”; `orzeczenie_nr`, `norma_tekst` (napis do
  wyświetlenia), `akt_prawny`, `zrodlo_normy`, `stan`, `powod`, `flagi`, `publikowalna`,
  `zgodna_z_powolaniem`, `bieg`. CHECK na `zrodlo_normy` wyklucza Portal `<references>`
  na trwałe, a nie tylko w kodzie ładowacza;
- `pismiennictwo.norma_tezy_jednostka` — `norma_tezy_id`, `jednostka_id`, `eli`,
  `numer_kanon`, `dopisek`, `metoda`, `droga_aktu`, `czlon`, `czlon_wiodacy`,
  `do_warstwy_1`, `bieg`;
- `wspolne.pokolenie_aktywne` — `(obszar, bieg, aktywne)` z indeksem unikalnym na jedno
  aktywne pokolenie w obszarze.

Ładowacz `baza/ladowanie/normy_tez_wczytaj.py`: tryb `--na-sucho`, partie po 20 000,
`--cofnij-bieg` (jeden DELETE na nowej tabeli), `--indeksy` (CONCURRENTLY, poza
transakcją), `--sprawdzenia` (liczby z tego dokumentu, wynik do
`dzienniki/METRYKA-normy-tez.json`). Tezy odfiltrowane **są** w tabeli, z
`publikowalna = false` — filtr działa dopiero przy budowie wyniku.
