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
