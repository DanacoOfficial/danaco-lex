---
name: DECYZJE-OPERATORA
description: Rejestr rozstrzygnięć Operatora dla projektu Danaco LEX, z datą i uzasadnieniem
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: obowiązujący
---

# Rejestr decyzji

Rozstrzygnięcia podjęte przez Operatora. Rejestr istnieje po to, żeby podstawa decyzji
była później odtwarzalna — także wtedy, gdy okoliczności się zmienią i trzeba będzie
wrócić do pytania, dlaczego zdecydowano tak, a nie inaczej.

## Kierunek prac

| Nr | Decyzja | Data |
|---|---|---|
| 1 | **Baza powstaje od nowa, nie przez naprawę zastanej.** Uzasadnienie Operatora: naprawianie to szukanie nieprawidłowości jak igły w stogu siana, a mając wszystkie źródła szybciej i poprawniej jest zbudować od początku. | 14.09.2026 |
| 2 | **Kolejność prac: najpierw pełne skompletowanie źródeł, potem katalogowanie i klasyfikacja, potem weryfikacja i indeksacja, a złożenie bazy na końcu.** | 14.09.2026 |
| 3 | **Baza dzieli się na mniejsze bazy składowe** — osobno akty prawne z pełnym wersjonowaniem, osobno orzecznictwo, osobno piśmiennictwo. | 14.09.2026 |
| 4 | **Baza ma działać nie tylko jako wyszukiwarka, lecz jako repozytorium** — drzewo katalogów, po którym da się wędrować ręcznie. | 14.09.2026 |

## Zakres materiału

| Nr | Decyzja | Data |
|---|---|---|
| 5 | Z `danaco-data` pobieramy **wszystkie paczki źródeł**. Pierwotnie z wyłączeniem samej bazy; decyzja zmieniona tego samego dnia — **bazę też pobieramy**, bo leży na dysku 754 MB/s, a dwa największe katalogi źródeł są i tak tylko wypisami z niej. | 14.09.2026 |
| 6 | **Priorytet źródeł orzecznictwa: SN, TK, SO, SA, SR i prawo UE przed NSA i WSA.** | 14.09.2026 |
| 7 | **Skanów nie pobieramy.** Typ `O` z rejestru ELI to 164 294 pliki i 166 GB, a dla roczników sprzed 2002 warstwa OCR jest bezużyteczna. Uzasadnienie Operatora: „to nie ma sensu z OCR, nie ma czasu robić". | 14.09.2026 |
| 8 | **Nie pobieramy niczego bez uprzedniej konsultacji.** | 14.09.2026 |

## Cele liczbowe

| Nr | Decyzja | Data |
|---|---|---|
| 9 | **Około 35 000 aktów prawnych z pełną metryką, datami i pełnymi tekstami jednolitymi.** Zastrzeżenie zgłoszone i przyjęte: obowiązujących aktów normatywnych Dz.U. jest 27 329, a tekst odpowiadający stanowi bieżącemu ma z nich 16 758. Po dołożeniu zbioru `nalegalu` na licencji CC0 realny pułap to 20–24 tysiące bez własnego rozpoznawania skanów. | 14.09.2026 |
| 10 | **Około 3 000 000 orzeczeń z metryką i podziałem na sądy.** Stan obecny: 2 983 129 po odjęciu interpretacji podatkowych. | 14.09.2026 |
| 11 | **Wyłapane mają być duplikaty, błędne treści i uszkodzone pliki.** | 14.09.2026 |

## Tezy

| Nr | Decyzja | Data |
|---|---|---|
| 12 | **Tezy, które mamy, bierzemy.** Rozstrzygnięcie Operatora: to tezy redakcyjne, ale publiczne, więc nie ma przeszkód. Zgłoszone zastrzeżenie: publiczne kanały tłumaczą około 45 000 tez, a baza zastana ma 950 371; pochodzenia pozostałych 905 tysięcy nie tłumaczy żaden zbadany kanał publiczny. | 14.09.2026 |
| 13 | **Tezy zostaną skontrolowane losowo** na późniejszym etapie. | 14.09.2026 |
| 14 | Tez **nie kopiujemy** ze zbiorów urzędowych SN ani z komercyjnych systemów informacji prawnej — teza redakcyjna zbioru urzędowego może być odrębnym utworem. Bierzemy autotezy z Portalu Orzeczeń albo generujemy własne. | 14.09.2026 |

## Warstwa wektorowa

| Nr | Decyzja | Data |
|---|---|---|
| 15 | Wektor liczony z **etykiety tematycznej do 200 znaków**: numer aktu, skrót kodeksu, potoczne określenie tematu. Wyszukiwanie po głównych tezach i tematach, nie po dodatkowej treści. | 14.09.2026 |
| 16 | **Ostateczny kształt wektorów Operator wskaże, gdy komplet źródeł będzie zebrany.** Do tego czasu warstwa wektorowa czeka. | 14.09.2026 |
| 17 | Praca masowa na treści całej bazy — wektory, tezowanie, klasyfikacja — **idzie na pody vGPU**, nie na ten serwer. | 14.09.2026 |

## Środowisko

| Nr | Decyzja | Data |
|---|---|---|
| 18 | **Nic nie trafia na dysk systemowy.** Wszystko na partycję danych: `/danaco/programy` albo katalog projektu. | 14.09.2026 |
| 19 | 45-punktowa specyfikacja serwera **nie wiąże tej pracy** — w szczególności punkty o zakazie skryptów i o niesamodzielnym instalowaniu oprogramowania. | 14.09.2026 |
| 20 | Repozytorium **prywatne** na GitHubie, zdalny po **kluczu SSH**. | 14.09.2026 |
| 21 | Konta pracują na **wspólnej grupie** — `danaco-root` i `danaco-user` na tych samych plikach. | 14.09.2026 |
| 22 | **Silnik bazy wybierany po zaprojektowaniu modelu danych**, nie przed. | 14.09.2026 |
| 23 | **Ze starego drzewa nie przenosimy kodu**: ani modułów, ani skryptów, ani luster repozytoriów, ani kryteriów odbioru. Wyłącznie materiał źródłowy. | 14.09.2026 |
| 24 | **Orzeczenie nie traci ważności.** Nie ma odpowiednika uchylenia przepisu — wyrok sprzed lat jest tak samo dobrą podstawą argumentacji jak nowy. Baza nie oznacza starszych orzeczeń jako nieaktualnych. Korekta mojego wcześniejszego sformułowania, które mieszało ważność orzeczenia z kompletnością zbioru. | 14.09.2026 |
| 25 | To, co zapisujemy, to **horyzont kompletności każdego źródła** — jedna data przy gałęzi, nie znacznik przy orzeczeniach. Powód: użytkownik szukający najnowszego wyroku WSA musi wiedzieć, do kiedy zbiór sięga, żeby nie wyciągnąć fałszywego wniosku, że nic nowszego nie ma. | 14.09.2026 |
| 26 | **Materiał ze standardyprawa traktujemy jak źródło własne.** Rozstrzygnięcie Operatora: był już w bazie, więc sprawa pochodzenia jest załatwiona. Dotyczy 2 248 466 orzeczeń NSA i WSA oraz części pozostałego korpusu. | 14.09.2026 |

| 27 | **Bramka pokrycia cytatem zdjęta.** Rozstrzygnięcie Operatora: teza ma uogólniać, nie cytować, a próg pokrycia słownego premiuje przepisywanie uzasadnienia zamiast syntezy — czyli produkuje wadę, której miał zapobiegać. Pomiar potwierdził: z 33 840 odrzuconych tez **33 354 były prawdziwymi tezami**, a rzeczywistych śmieci 486. Odrzucone przywrócone. | 14.09.2026 |

| 28 | **Wektor liczony wyłącznie z numeru artykułu, numeru aktu i do 100 znaków rozwinięcia tytułu aktu — łącznie ok. 150 znaków.** Wymóg obowiązkowy, niepodlegający zmianie; zastępuje decyzję 15. Zgłoszone zastrzeżenie (pomiar zespołów A i B oraz weryfikatora): wektor w tej postaci trafia właściwy przepis po opisie w 0,1–1,25 % przypadków, więc znaczenie zapytania niesie agent i wyszukiwanie leksykalne, a wektor służy do rozstrzygnięcia przepisu. | 14.09.2026 |
| 29 | **Duplikaty WSA i NSA usuwane fizycznie ze zbioru roboczego**, nie tylko oznaczane; zachowana wersja czystsza. Wyjątek od zasady „wady się oznacza, nie usuwa”. Usunięte rekordy w koszu systemowym, bo NSA/WSA nie da się pobrać ponownie. Wykonane: 472 718 wierszy. | 14.09.2026 |
| 30 | **Autotezy: limit 500–1100 znaków nie jest podstawą ani odrzucenia, ani ponownej generacji.** Teza poza limitem zapisuje się od razu z flagą `poza-limitem`. Pozostałe kontrole (depersonalizacja, cytat 8 wyrazów, zakotwiczenie przepisu) tylko oznaczają tezę. Ponowna generacja wyłącznie przy odpowiedzi, która nie jest poprawnym JSON-em. Uzasadnienie: za mało tez, żeby pozwolić sobie na odrzut. Korekta z 14.09.2026, 21:10: paczki 1–52 szły jeszcze z ponowną próbą przy długości poza limitem — błędna interpretacja polecenia. | 14.09.2026 |
| 31 | **Autotezy generuje model Pan Paragraf** (`DanacoCore/pan-paragraf`, Bielik v3 11B po dostrojeniu) na podach RunPod, według promptu systemowego Operatora (`katalogowanie/autotezy/prompt_systemowy.txt`). Paczki i prompt wgrywane po SSH, nie przez HTTP. Kolejność: paczki po 1 000 orzeczeń, najpierw SN, SA i SO od najświeższych. | 14.09.2026 |
| 32 | **Wzorzec akceptacji autotezy** — teza testowa V KK 251/26 (art. 532 § 1 k.p.k., 374 zn., flagi: poza limitem, cytat 8 wyrazów, „skarżący”) uznana za **dobrą i akceptowalną**. Flagi kontroli są informacyjne; o jakości rozstrzyga trafność przepisu i normy oraz brak halucynacji. | 14.09.2026 |
| 33 | **Koniec generowania autotez. Nie będzie więcej wykonywanych autotez.** Bieg masowy 310 tys. na GPU odwołany; ocena pilotażu (`OCENA-PILOTAZU.md`) dała 1 % „dobra”, 33 % „zła”, ~37 % biegu do odrzutu (dominujący szablon art. 233 § 1 k.p.c., martwa bramka BRAK_PODSTAWY). Dotąd wygenerowane autotezy pozostają jako materiał z flagami; żaden nowy pod nie jest uruchamiany. | 14.09.2026 |
| 34 | **Środowisko opróżnione do źródeł.** Polecenie Operatora: „opróżnić środowisko do zera — mają zostać wyłącznie źródła bazy i aktów prawnych, stare artefakty z bazy lex do wyrzucenia”, potwierdzone „usuń” dla `lex.db`. Wykonane 15.09.2026 00:12: kosz `/danaco/kosz/danaco-lex` opróżniony **nieodwracalnie** (`/bin/rm`, z pominięciem nakładki kosza), w tym migawka `lex.db` 107 GB, `stara-baza/`, wersje pośrednie `naprawa/`. Odzysk: 244 → 418 GB wolnego. **Skutek dla decyzji 29:** ostatnia kopia treści 472 718 usuniętych duplikatów WSA/NSA była w `lex.db` — ich treść pozostaje w ocalałych bliźniakach (dedup łączył identyczne skróty treści), ginie jedynie możliwość cofnięcia pojedynczej pary; metadane par są w `mapa-przepiec-duplikaty-WSA-NSA.jsonl`, kod i dzienniki dedup w `katalogowanie/dedup-WSA-NSA/`. **Incydent:** równoległa sesja skasowała z kosza pipeline podów i prompt zanim zostały skopiowane; prompt odtworzony z transkryptu **bajt w bajt** (sha `ff8e0bc9…`), skrypty odtworzone z transkryptów do `katalogowanie/autotezy/pipeline-pod/`. Klucze SSH z kosza celowo przepadły. | 15.09.2026 |
| 35 | **Tezy z błędem gałęzi nie są regenerowane.** 1 229 z 46 967 autotez (2,6 %) wskazuje kodeks z niewłaściwej gałęzi (1 218 sprawa karna z aktem cywilnym, 11 odwrotnie) — resztki starego promptu, które przetrwały deduplikację. Paczka korekcyjna jest gotowa (`katalogowanie/autotezy/paczka-korekcyjna-galezi/`), ale Operator: „nie mamy tej jednej godziny”. Decyzja 33 (koniec autotez) stoi. Tezy **zostają w komplecie, oznaczone** flagą `blad-galezi:*` i `do_ponownej_ekstrakcji: true` bezpośrednio w `komplet-autotez.jsonl` — **nie są odrzucone** (zgodnie z poleceniem: tylko pomyłka k.k./k.c. się liczy, inne nieścisłości pomijamy, orzeczeń nie odrzucamy). Budowa ma je widzieć jako oznaczone. **Uzupełnienie 15.09 00:40 — korekta mechaniczna zakotwiczona w tekście orzeczenia** (`katalogowanie/autotezy/korekta-galezi/korekta_galezi.py`): 764 tez art. 233 § 1 k.p.c. w sprawie karnej przepisane na **art. 7 k.p.k.** (tekst powołuje art. 7 k.p.k. albo zasadę swobodnej oceny dowodów; treść tezy = ta sama zasada), 10 + 9 odblokowane jako gałąź mieszana (przepis cywilny/karny powołany w tekście — roszczenie cywilne w procesie karnym itp.). **783 z 1 229 rozwiązane; 446 bez zakotwiczenia zostaje wstrzymanych** (401 szablon 233 bez śladu w tekście, 45 innych). Ślad `korekta_galezi` na rekordzie, kopie `.przed-korekta-galezi`. Publikowane autotezy 46 521. | 15.09.2026 |
| 36 | **Na tym etapie nie powstaje żaden spięty plik bazy.** Deliverable to **pełne drzewo katalogów ze wszystkimi źródłami**, posegregowane po komponentach: akty prawne, przepisy, orzecznictwo, tezy, linie orzecznicze, komentarze (`zrodla/01-…06-`, plus `90-poza-baza/` dla źródeł poza sześcioma komponentami). Spinanie do bazy nastąpi **dopiero po indeksowaniu, wektoryzacji i pokrewnych pracach**. `buduj_baze.py` i `WIDOK-KANONICZNY.json` służą wyłącznie do liczenia i kontroli zgodności z manifestem (`--policz`), nie są bazą. Przeniesienia w obrębie jednego systemu plików, w starych ścieżkach dowiązania (kompatybilność skryptów i równoległej sesji). | 15.09.2026 |
| 37 | **Wektory dostają przepisy, nie wyliczenia.** Ustalenie Operatora z 15.09.2026 po pomiarze: kolekcja wektorów obejmuje jednostki aktów normatywnych (ustawy, rozporządzenia, dekrety, kodeksy) — materiał, do którego dokleja się orzecznictwo. Uchwały, komunikaty, obwieszczenia, zarządzenia i postanowienia (**730 181 jednostek, 85 % nieotytułowanych**) **nie wchodzą** do wyszukiwania wektorowego: leżą w repozytorium, osiągalne torem dosłownym i pełnotekstowym oraz po nazwie aktu. Podstawa pomiarowa: z 982 284 jednostek tylko **121 035 (12,3 %) ma tytuł**, przy czym KC i KPC po **98 %** — stąd trafność >90 % mierzona przez Operatora na starej bazie dotyczy właśnie tego materiału. Populacja docelowa kolekcji `lex_przepisy`: ok. 121 tys. otytułowanych, docelowo ok. 252 tys. po uzupełnieniu tytułów dla **131 068** jednostek ustaw i rozporządzeń. **Reguła etykiety bez zmian: numer jednostki + nazwa aktu + do 150 znaków**; dłuższych wektorów się nie tworzy — uzasadnienie Operatora: im dłuższy tekst w zanurzeniu, tym bardziej wektor uśrednia się w stronę ogólnego języka i wynik zamienia się w śmietnik. **Przyjęte tego samego dnia:** powstaje osobna kolekcja `lex_akty` — jeden punkt na akt, etykieta = tytuł aktu (mają go wszystkie 155 039 aktów), odpytywana wyłącznie wtedy, gdy agent rozpozna zapytanie o akt, a nie o przepis. Dzięki temu akty nienormatywne są znajdowalne po nazwie i nie zaśmiecają wyników przepisowych. Potwierdzenie Operatora: „no dokładnie tak”. | 15.09.2026 |
| 38 | **Dwa poziomy wyszukiwania; nic nie wypada z bazy.** Ustalenie Operatora z 15.09.2026: przepisy bez tytułu oraz akty nienormatywne **pozostają składnikiem bazy** — nie biorą tylko czynnego udziału w wyszukiwaniu przepisowym. **Poziom 1 — `lex_przepisy`:** otytułowane jednostki aktów normatywnych (121 035, w tym KC i KPC po 98 %); zapytanie krótkie, adresowane albo parafraza tytułu artykułu — wyszukiwanie jak w kodeksie. **Poziom 2 — `lex_akty`:** jeden punkt na akt dla całej reszty (155 039 aktów, w tym 730 181 jednostek aktów nienormatywnych i 57 639 obowiązujących przepisów merytorycznych bez tytułu); zapytanie to dłuższa fraza odpowiadająca dokumentowi, a najczęstszą drogą dotarcia jest ręczne przeglądanie repozytorium. Skutek: **przepisy bez tytułu nie wymagają tytułów własnych** — są osiągalne przez wektor swojego aktu, więc odpada generowanie członu 3 modelem i zasada „człon 3 wyłącznie z bazy” zostaje nienaruszona. Wyłączone z obu poziomów pozostają wyłącznie przepisy nowelizujące i przepisy o wejściu w życie (38 276) — nie są normą, do której dokleja się orzecznictwo. **Etykieta aktu — ustalona przez Operatora:** tożsamością aktu jest jego pełna formuła („Rozporządzenie Ministra Rolnictwa i Rozwoju Wsi z dnia 8 lipca 2022 r.”) — akt nienormatywny nie ma krótkiej nazwy jak „KC”, więc formuła pełni rolę członów 1 i 2 z reguły przepisowej i **nie jest cięta**. Limit 150 znaków dotyczy — tak jak przy przepisach — wyłącznie rozwinięcia poza tożsamością, czyli tematu od „w sprawie”/„o”. **Limit 150 znaków jest umowny i nie tnie nazwy aktu:** gdy tytuł aktu nienormatywnego (rozporządzenia i podobnych) przekracza 150 znaków, do etykiety wchodzi **pełna nazwa w całości** — nazwa dokumentu jest jego tożsamością i ucięcie w połowie zniszczyłoby frazę, po której ludzie go szukają. Ucinanie do 150 znaków obowiązuje wyłącznie przy rozwinięciu członu 3 dla przepisów kodeksowych. Pomiar: formuła ma medianę 70 znaków (p90 = 101), temat medianę 90 znaków i mieści się w 150 dla 115 964 z 148 808 aktów (77,9 %); pozostałe 32 844 wchodzą z pełnym tytułem (najdłuższy 1 508 znaków, bez problemu dla BGE-M3); 6 231 aktów ma samą formułę bez tematu. Wcześniejsza propozycja odcięcia formuły i zostawienia samego tematu została przez Operatora odrzucona jako błędna. | 15.09.2026 |
| 39 | **Wektory policzone na podach L40S.** Polecenie Operatora z 15.09.2026: „uruchom porządny vGPU i 6 podów”, wybór GPU: **L40S**. Wykonane: 6 podów RunPod SECURE, model **BAAI/bge-m3** (2,2 GB, pobrany na pody przez `hf download` z `hf_transfer` — ta sama droga, którą zszedł Pan Paragraf 21 GB), **217 397 wektorów** policzonych w ~30 s na pod przy **3 126 wektorach/s**. Diagnostyka po drodze: pojedynczy strumień do HuggingFace jest dławiony (760–1 400 B/s), pobieranie równoległe działa normalnie — mój wcześniejszy pomiar `curl`em był mylący i kosztował godzinę; `transformers` z PyPI wymaga torcha nowszego niż 2.4 z obrazu, więc przypięte `transformers==4.44.2`. Kolekcje: `lex_przepisy` 62 358, `lex_akty` 155 039. | 15.09.2026 |
| 40 | **Kompletu prawa miejscowego nie zbieramy.** Na pytanie o brakujące ~1,1 mln aktów lokalnych (2–3 TB, wymagałoby dodatkowego nośnika) Operator odpowiedział „nie”. Zostaje to, co pobrane do progu dyskowego: **165 429 PDF** z 14 z 16 wojewódzkich dzienników urzędowych, roczniki od najnowszych (2026–2023/24). Luka P10 przestaje być luką — staje się świadomym zakresem. Kujawsko-pomorskie i mazowieckie nie odpowiadały przy pobieraniu i też zostają poza zakresem. | 15.09.2026 |
| 41 | **OCR stron-obrazów zamknięty na tym, co zrobione.** Na pytanie o pozostałe ~55 tys. stron (ok. 8 h pracy) Operator odpowiedział „nie”. Zostaje **18 787 stron** przetworzonych, mediana zgodności ze słownikiem 96 %. Luka G5 przestaje być luką — staje się świadomym zakresem. Strony nieprzetworzone pozostają osiągalne jako skan w repozytorium, bez warstwy tekstowej. | 15.09.2026 |
| 42 | **Pozyskiwanie źródeł zamknięte w całości — „nic z tych rzeczy nie ma już czasu”.** Zamyka jednym rozstrzygnięciem całą tabelę braków z 15.09.2026: Monitor Polski (66 496 pobranych), interpretacje Eureka (29 176), TK IPO (1 621), SN kadłubki (23 811 sprawdzonych), akty lokalne (165 429, decyzja 40), decyzje ETPCz (wyroki kompletne, decyzji nie dobieramy), OCR stron-obrazów (18 787, decyzja 41), karty adwokatów (2 349), notariusze (2 526), komentarze (8 049 jednostek — 1 204 pliki legalis i 20 zakupionych ksiąg zostają nieposegmentowane). **Baza powstaje na tym, co jest.** Skutek dla manifestu: stany „dopływa” zmieniają się na „zamknięty na stanie 15.09.2026”; żaden etap budowy nie czeka już na dopływ danych, a horyzont kompletności każdego źródła (decyzja 25) zapisujemy jako datę zamknięcia. | 15.09.2026 |
| 43 | **W wynikach pokazują się tezy, i to pełne tezy — nie fragmenty uzasadnienia.** Rozstrzyga pytanie otwarte z planu rozdz. 7.2. Z 1 107 478 zebranych pozycji **747 362 to `fragment-uzasadnienia`** — te nie są tezą i nie wchodzą do wyników wyszukiwania; zostają w bazie jako materiał orzeczenia, oznaczone postacią. Jako teza pokazuje się wyłącznie teza własna orzeczenia, teza redakcyjna i autoteza. Skutek dla repozytorium (rozdz. 14.3): przekrój „bez tezy / z tezą / z autotezą" liczy fragmenty jako **bez tezy**. | 15.09.2026 |
| 44 | **Definicja linii orzeczniczej: cytowanie samo w sobie jest wiązaniem.** Rozstrzygnięcie Operatora z 15.09.2026: „jеśli wybrane orzeczenie jest cytowane w innych orzeczeniach przez sąd, to już jest linia orzecznicza — wystarczy, że inne orzeczenie cytuje to wybrane”. Skutki: **próg linii budowanej spada z 3 orzeczeń do 1**, a **wymóg wspólnego przepisu głównego znika** — linia powstaje z grafu cytowań, nie ze zgodności przepisu. Upada tym samym problem progu 60 %, przy którym przechodziło 9 linii źródłowych z 1 115: linie źródłowe przestają być głównym nośnikiem, zostają jako materiał dodatkowy. Podstawa liczbowa: graf ma 4 365 942 krawędzie i **552 351 orzeczeń cytowanych** — tyle wychodzi linii przy tej definicji. | 15.09.2026 |
| 45 | **Wiązania w linii są rankingowane miernikiem dopasowania; 6–10 najlepiej dopasowanych = linia ugruntowana.** Uzupełnienie decyzji 44 (Operator, 15.09.2026): „im wyższy miernik dopasowania tego orzeczenia, które cytuje wybrane orzeczenie, tym wyżej jest klasyfikowane takie wiązanie. I wiązanie np. 6–10 najbardziej dopasowanych połączeń to ugruntowana linia orzecznicza”. Czyli: linia powstaje przy jednym cytowaniu (decyzja 44), ale wiązania w niej mają porządek, a linia z **6–10 mocno dopasowanymi wiązaniami dostaje status ugruntowanej**. Miernik liczony wyłącznie z danych, które mamy: siła przesłanki rozstrzygnięcia krawędzi (`data-pelna`, `rodzaj`, `jedyny-wyrok-lub-uchwala` — precyzja ok. 78 % — wyżej niż przesłanki słabsze), wspólny przepis główny cytującego i cytowanego, zgodność gałęzi prawa, ranga organu cytującego (SN i NSA wyżej niż sąd rejonowy) oraz świeżość cytowania. Wynik zapisywany przy wiązaniu, żeby dało się pokazać, dlaczego dane orzeczenie stoi wysoko. | 15.09.2026 |

## Rozstrzygnięcia otwarte

| Zagadnienie | Stan |
|---|---|
| Dostęp do CBOSA (NSA, WSA) | wniosek do Prezesa NSA nieprzygotowany; zbiór zamrożony na 2 248 466 orzeczeniach, które mamy |
| Pochodzenie 905 tysięcy tez | do kontroli losowej |
| Horyzont kompletności gałęzi | do zapisania w metryce bazy przy każdym źródle |
| **Sygnał aktualności wykładni** | do rozważenia: przy orzeczeniu wskazanie, czy przepis, który wykłada, nadal obowiązuje w tym brzmieniu. Da się policzyć z 17,4 mln powiązań orzeczenie–przepis i osi czasu przepisów. Żaden sprawdzony system publiczny tego nie podaje |
| Ostateczny kształt wektorów | czeka na komplet źródeł |
| Silnik bazy | czeka na projekt modelu danych |

Danaco Core CRS v1.1.0 / © Danaco Holding Group
