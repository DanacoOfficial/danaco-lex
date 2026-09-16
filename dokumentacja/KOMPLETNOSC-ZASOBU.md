# Kompletność zasobu aktów prawnych Danaco LEX

Stan pomiaru: **2026-09-16, ok. 14:45 UTC**. Autor pomiaru: sesja rozpoznawcza (wyłącznie odczyt).
Wszystkie liczby oznaczone jako **pomiar** pochodzą z zapytań do bazy `lex` albo z realnych żądań HTTP
wykonanych tego dnia. Liczby oznaczone jako **oszacowanie** mają podaną podstawę.

> Uwaga: w chwili pomiaru trwało równoległe wczytywanie prawa miejscowego. Liczba aktów miejscowych
> w bazie rosła w trakcie pracy (260 805 → 608 775 w ciągu kilkudziesięciu minut). Każda liczba
> dotycząca prawa miejscowego jest migawką, nie stanem docelowym.

---

## 1. Wniosek w jednym zdaniu

Akty centralne (Dz.U. i M.P.) mamy **kompletne** — brakuje 11 pozycji z 164 445. „Rząd wielkości",
o którym mówi Operator, leży w trzech miejscach: **prawie 1,2 mln aktów prawa miejscowego**,
**całe prawo Unii Europejskiej (zero pozycji)** i **całe dzienniki urzędowe ministrów oraz urzędów
centralnych (zero pozycji)**. Osobna, równie duża dziura to **teksty**: z 164 434 aktów centralnych
tylko 97 525 ma w bazie treść.

---

## 2. Dziennik Ustaw i Monitor Polski — domknięte

Źródło odniesienia: API ELI Sejmu, `https://api.sejm.gov.pl/eli/acts/<DU|MP>/<rok>`, pole `count`.
Odpytano **wszystkie 197 roczników** (Dz.U. 1918–2026, M.P. 1930–2026) — pomiar, nie próbka.

| Publikator | Wydano wg ELI | Mamy w `akty.akt` | Różnica |
|---|---|---|---|
| Dziennik Ustaw | 97 799 | 97 788 | **11** |
| Monitor Polski | 66 646 | 66 646 | **0** |
| **Razem** | **164 445** | **164 434** | **11** |

**Rocznik po roczniku: w 196 rocznikach na 197 zgadza się co do sztuki.** Jedyna różnica to
Dz.U. 2026 — ELI podaje 1213, mamy 1202. To pozycje ogłoszone po zrobieniu migawki rejestru
(`zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-20260915.json`), nie błąd pobierania.

Nie ma tu żadnej dziury do zasypania. Ten front jest zamknięty.

### 2.1 Ale teksty są dziurawe

| Miara | Liczba | Udział |
|---|---|---|
| Akty centralne w bazie | 164 434 | 100 % |
| Akty z treścią w `akty.akt_tekst` | 97 525 | 59,3 % |
| **Akty bez treści** | **66 909** | **40,7 %** |
| Akty oznaczone jako obowiązujące (`w_mocy`) | 80 031 | 48,7 % |

To jest brak, którego nie widać w liczbie rekordów: metryki mamy komplet, treści nie mamy do
czterech aktów na dziesięć. Powody są już opisane w kolumnie `brak_tekstu_powod`
(`tylko-skan`, `brak-w-eli`, `ocr-nieuzyteczny`, `nie-wczytano`, `tylko-brzmienie-oglaszane`).

---

## 3. Dzienniki urzędowe województw — największy pojedynczy brak

Źródło odniesienia: API ELI dzienników wojewódzkich (`https://<domena>/api/eli/acts/<kod>/<rok>`,
pole `totalCount`). Zsumowano **wszystkie dostępne roczniki dla 14 województw** — pomiar.
Dla kujawsko-pomorskiego zmierzono zbiorczy `count` z `/api/eli/acts` (przez VPS `danaco-system`;
z pozostałych adresów serwis odrzuca połączenie). Dla mazowieckiego przyjęto liczbę udokumentowaną
w `pozyskiwanie/akty-lokalne/ZRODLA.md` — serwis zasłonięty WAF-em, odpowiada wyłącznie przeglądarce.

| Województwo | Deklaruje serwis | Mamy w bazie | Brak |
|---|---|---|---|
| małopolskie | 193 723 | 49 365 | **144 358** |
| śląskie | 152 690 | 52 028 | **100 662** |
| wielkopolskie | 150 457 | 55 081 | **95 376** |
| opolskie | 76 815 | 17 556 | **59 259** |
| zachodniopomorskie | 93 979 | 35 396 | **58 583** |
| dolnośląskie | 107 885 | 50 160 | **57 725** |
| pomorskie | 97 378 | 40 032 | **57 346** |
| warmińsko-mazurskie | 84 243 | 27 012 | **57 231** |
| podkarpackie | 96 245 | 39 226 | **57 019** |
| lubelskie | 90 398 | 33 577 | **56 821** |
| łódzkie | 122 027 | 75 312 | **46 715** |
| podlaskie | 90 345 | 48 040 | **42 305** |
| świętokrzyskie | 79 895 | 41 800 | **38 095** |
| lubuskie | 51 684 | 22 049 | **29 635** |
| kujawsko-pomorskie | 100 175 | 16 455 | **83 720** |
| mazowieckie | 215 554 | 5 033 | **210 521** |
| **Razem** | **1 803 493** | **608 775** | **≈ 1 194 718** |

Kolumna „mamy" to migawka sprzed kilkunastu minut, sumująca się do 608 122; łączna liczba w bazie
w chwili zamykania dokumentu to 608 775 i rośnie. Brak należy czytać jako **rząd 1,1–1,2 mln**.

### 3.1 Gdzie dokładnie jest dziura: roczniki

W bazie są wyłącznie roczniki **2016–2026**:

| Rok | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Aktów | 762 | 6 736 | 19 628 | 40 250 | 69 912 | 84 197 | 91 126 | 39 799 | 92 059 | 96 361 | 67 292 |

Serwisy sięgają znacznie głębiej: małopolskie od **1999**, opolskie i pomorskie od **2001**,
podkarpackie i śląskie od **2005**, pozostałe od **2009–2010**. Roczniki **1999–2015 są w bazie
nieobecne w całości** — i to one, razem z niedociągniętymi 2023 i mazowieckiem, tworzą
ten milion z okładem.

### 3.2 Część materiału już leży na dysku

Skład `zrodla/00-tekst-jednolity/DzUrzWoj` zawiera **599 383 plików** (pomiar: `find`).
Baza ma 608 775 rekordów, więc skład i baza są mniej więcej w równowadze — ale oba są o połowę
mniejsze od tego, co deklarują serwisy. Dociągnięcie roczników 1999–2015 to praca pobierania,
nie samego wczytywania.

### 3.3 Struktura: czyje to akty

| Poziom | Aktów | Udział |
|---|---|---|
| gmina | 193 425 | 74 % |
| powiat | 20 456 | 8 % |
| województwo | 14 802 | 6 % |
| nieustalony | 32 122 | 12 % |

(migawka z wczesnej fazy wczytywania, przy 260 805 rekordach — proporcje, nie liczby bezwzględne)

Odpowiedź na pytanie, czy akty powiatów i gmin publikowane są poza dziennikami wojewódzkimi:
**nie, prawo miejscowe powszechnie obowiązujące wchodzi w życie dopiero po ogłoszeniu w dzienniku
wojewódzkim** (art. 88 ust. 1 Konstytucji, ustawa o ogłaszaniu aktów normatywnych). Dziennik
wojewódzki jest więc zbiorem kompletnym dla tej kategorii. Poza nim, w BIP-ach gmin, zostają
akty kierownictwa wewnętrznego i uchwały nienormatywne — nie są źródłem prawa powszechnie
obowiązującego i nie tworzą braku w rozumieniu tego zestawienia.

### 3.4 Teksty prawa miejscowego

Tu jest odwrotnie niż przy aktach centralnych: **każdy wczytany akt miejscowy ma treść**
(pomiar: 260 805 rekordów, 260 805 z tekstem w `prawo_miejscowe_budowa.tekst_aktu`).

---

## 4. Prawo Unii Europejskiej — zero

**Pomiar: gałąź składu `zrodla/00-tekst-jednolity/DzUrzUE` zawiera 0 plików.**
W bazie nie ma żadnej tabeli na prawodawstwo UE. To obszar nietknięty w całości.

Skala tego, czego nie mamy, jest widoczna od środka bazy. W rejestrze ELI
(`zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-20260915.json`, pole `directives`) — pomiar `jq`:

| Miara | Liczba |
|---|---|
| Polskich aktów odsyłających do dyrektyw UE | **10 375** |
| Odesłań łącznie | **42 956** |
| Różnych dyrektyw, do których odsyłamy | **4 572** |

Czyli: **4 572 aktów prawa UE jest wprost powołanych w polskich aktach, które mamy, i żadnego
z nich nie mamy.** Każde takie odesłanie jest w usłudze zapytań ślepym linkiem.

Pełny zasób prawodawstwa UE po polsku, drogę pobrania (CELLAR/SPARQL, `Accept-Language: pol`),
objętość i licencję ustala równolegle osobny agent. Droga jest znana i sprawdzona — projekt
pobrał już tą drogą 14 094 orzeczenia TSUE (`zrodla/03-orzecznictwo/tsue-cellar`), więc ryzyko
techniczne jest małe.

**Oszacowanie rzędu wielkości** (podstawa: dorobek prawny UE obowiązujący od 2004 r. jest
publikowany po polsku w całości, a Dziennik Urzędowy UE seria L wydaje rzędu kilku tysięcy
aktów rocznie): prawodawstwo UE po polsku to **rząd 100–200 tys. dokumentów**, wersje
skonsolidowane osobno. Liczba do potwierdzenia pomiarem SPARQL.

---

## 5. Prawo międzynarodowe — mamy metryki, nie mamy tekstów

Umowy międzynarodowe wiążące Polskę są ogłaszane w Dz.U., więc częściowo **są** w zasobie.
Pomiar na `akty.akt`:

| Typ aktu | Mamy | Z tekstem | Udział tekstów |
|---|---|---|---|
| Oświadczenie rządowe | 6 534 | 1 432 | 22 % |
| Umowa międzynarodowa | 1 778 | 905 | 51 % |
| Konwencja | 656 | 83 | 13 % |
| Porozumienie | 280 | 162 | 58 % |
| Protokół | 266 | 89 | 33 % |
| Układ | 122 | 1 | 1 % |
| Traktat | 82 | — | — |
| Deklaracja | 12 | — | — |
| Dokument wypowiedzenia | 29 | — | — |
| **Razem (wszystkie typy traktatowe)** | **9 759** | **≈ 2 672** | **≈ 27 %** |

**Braku pozycji tu nie ma — brak jest treści.** Trzy czwarte aktów traktatowych to w bazie sam
tytuł. Szczególnie boli kategoria „Układ" (1 tekst na 122) i „Konwencja" (83 na 656) — to są
akty, których treść ma realne znaczenie w praktyce.

Osobne, urzędowe zbiory umów międzynarodowych (baza traktatowa MSZ, ISAP, UNTS ONZ, baza
traktatów Rady Europy, ILO NORMLEX, WIPO Lex, HUDOC) bada równolegle osobny agent — ich
dostępność maszynowa, zasób i licencje trafią do tego dokumentu po jego raporcie.

---

## 6. Obszary nietknięte w całości

| Obszar | Stan w bazie | Uwagi |
|---|---|---|
| Dzienniki urzędowe ministrów i urzędów centralnych | **brak** | Dz.Urz. MF, MON, NBP, KNF, UOKiK, GUS, Min. Zdrowia i kilkadziesiąt innych. Rozpoznanie zasobu prowadzi osobny agent. |
| Prawo Unii Europejskiej | **brak** | patrz pkt 4 |
| Interpretacje podatkowe | **schemat `interpretacje` nie ma ani jednej tabeli** | 29 236 plików (910 MB) leży poza bazą w `zrodla/90-poza-baza/interpretacje`, w tym wykazy z systemu EUREKA MF. Materiał jest — brakuje schematu i wczytania. |
| Schemat `instytucje` | **nie ma ani jednej tabeli** | pusty od założenia |
| Prawo korporacji zawodowych | **brak** | uchwały NRA, KIRP, NRL, KRN i pozostałych samorządów — rozpoznanie u osobnego agenta |
| Akty kościelne o skutkach cywilnych | **brak** | konkordat jest w Dz.U.; reszta poza zasobem |
| Prawo wewnętrzne organów | **częściowo** | zarządzenia i uchwały RM ogłaszane w M.P. mamy w komplecie; niepublikowane w M.P. — nie |

Dla porównania, obszary, które **stoją dobrze** (pomiar `pg_stat_user_tables`):
orzecznictwo 2 875 140 orzeczeń, tezy 918 622, linie orzecznicze 553 466, powołania 12 661 208,
komentarze 8 049.

---

## 7. Zestawienie końcowe — braki wedle wielkości

| # | Obszar | Powinno być | Mamy | Brak | Skąd pobrać | Co blokuje |
|---|---|---|---|---|---|---|
| 1 | Dzienniki urzędowe województw | **1 803 493** (pomiar) | 608 775 | **≈ 1 194 718** | API ELI 16 dzienników, `pozyskiwanie/akty-lokalne/pobierz.py` | Roczniki 1999–2015 nigdy nie pobierane. Mazowieckie odpowiada tylko przeglądarce (WAF), kujawsko-pomorskie tylko z VPS `danaco-system`. Czas i miejsce na dysku. |
| 2 | Prawo Unii Europejskiej | rząd **100–200 tys.** (oszacowanie) | **0** | **wszystko** | CELLAR/SPARQL, droga sprawdzona na TSUE | Nic technicznie. Brak schematu w bazie i decyzji o zakresie. 4 572 dyrektyw jest już powołanych w naszych aktach. |
| 3 | Teksty aktów centralnych | 164 434 | 97 525 | **66 909** | ELI Sejmu (PDF/HTML), OCR dla starych roczników | Część to wyłącznie skany sprzed 2002 — potrzebny OCR, nie pobieranie. |
| 4 | Dzienniki urzędowe resortów | **do ustalenia** | **0** | **wszystko** | BIP resortów, część przez ELI | Brak rozpoznania (w toku). Rozproszone po kilkudziesięciu serwisach, bez jednego API. |
| 5 | Interpretacje podatkowe | ok. **29 236** już na dysku, pełny zasób EUREKA większy | **0 w bazie** | ≥ 29 236 | `zrodla/90-poza-baza/interpretacje`, dalej EUREKA MF | Brak schematu `interpretacje` i ładowacza. Materiał leży gotowy. |
| 6 | Teksty aktów traktatowych | 9 759 | 2 672 | **7 087** | Dz.U. przez ELI; uzupełniająco UNTS, CoE, ILO, WIPO | Te same skany co w poz. 3 plus teksty obcojęzyczne bez wersji polskiej. |
| 7 | Prawo korporacji zawodowych | do ustalenia | **0** | **wszystko** | serwisy NRA, KIRP, NRL, KRN | Brak rozpoznania (w toku). Brak jednolitych licencji. |
| 8 | Akty kościelne o skutkach cywilnych | niewielkie | **0** | **wszystko** | — | Brak urzędowego zbioru maszynowego. Niski priorytet. |
| 9 | Dziennik Ustaw i Monitor Polski | 164 445 | 164 434 | **11** | API ELI Sejmu | Nic. Bieżące uzupełnienie rocznika 2026. |

---

## 8. Co z tego wynika

1. **Operator ma rację co do rzędu wielkości, ale nie co do miejsca.** Akty centralne są
   kompletne. Milion z okładem brakujących aktów to prawo miejscowe z lat 1999–2015 plus
   mazowieckie.
2. **Drugi rząd wielkości to prawo UE — i tam mamy dokładnie zero.** To jedyny obszar, gdzie
   brak jest stuprocentowy, a jednocześnie 4 572 aktów UE jest już powołanych w naszych
   własnych tekstach.
3. **Trzecia dziura nie jest dziurą w liczbie aktów, tylko w treści.** 66 909 aktów centralnych
   bez tekstu i 7 087 aktów traktatowych bez tekstu to zasób, który wygląda na obecny,
   a w praktyce jest nieużyteczny.
4. **Najtańsza robota do odrobienia:** interpretacje podatkowe — 29 236 plików już leży na
   dysku, brakuje wyłącznie schematu i ładowacza.

---

## 9. Metoda pomiaru — do powtórzenia

- Roczniki ELI: `curl https://api.sejm.gov.pl/eli/acts/{DU,MP}` → lista lat, potem
  `…/acts/<pub>/<rok>?limit=1` → pole `count`. 197 żądań.
- Stan bazy: `SELECT publikator, rok, count(*) FROM akty.akt GROUP BY 1,2`.
- Dzienniki wojewódzkie: `https://<domena>/api/eli/acts` → kod i lista lat,
  potem `…/api/eli/acts/<kod>/<rok>` → `totalCount`. Domeny w `pozyskiwanie/akty-lokalne/pobierz.py`.
  Odpowiedzi części serwisów są w PascalCase — wymagają normalizacji kluczy.
- Odesłania do dyrektyw: `jq` po polu `directives` w rejestrze ELI.
- Pliki składu: `find <katalog> -type f | wc -l`.

Pliki robocze pomiaru (poza repozytorium, w katalogu podręcznym sesji):
`eli_roczniki.tsv`, `baza_roczniki.tsv`, `woj_live.tsv`, `woj_deklarowane.tsv`, `baza_woj.tsv`.

---

## Aktualizacja stanu — 16.09.2026, godz. 14:50

Pomiar powyżej powstawał w trakcie biegów, które od tego czasu domknęły część opisanych dziur.
Stan bieżący zawsze w `zrodla/METRYKA-BAZY.md`; poniżej zmiany wobec pomiaru.

| Obszar | W pomiarze | Teraz | Uwaga |
|---|---:|---:|---|
| Prawo miejscowe w bazie | 608 775 | rośnie | pętla ładowania i segmentacji pracuje |
| Teksty aktów centralnych | 97 525 | 142 728 | dociąg z API ELI i ze składu |
| Prawo traktatowe z tekstem | 2 672 z 9 759 | 9 538 z 9 636 | dziura praktycznie zamknięta |
| Prawo UE w bazie | 0 | 5 500 aktów, 20 033 powiązania | schemat `prawo_ue_budowa`, pobieranie trwa |
| Odesłania polskich aktów do dyrektyw | — | 42 936 | wczytane z rejestru ELI |
| Dzienniki resortowe | 0 | 2 650 plików | gałąź `DzUrzMin/`, pobieranie trwa |
| Dzienniki urzędów centralnych | 0 | 51 plików | gałąź `DzUrzCentr/` |
| Interpretacje podatkowe | 0 tabel | 29 176 pozycji | schemat `interpretacje_budowa` |
| Orzeczenia bez treści | 20 632 | 19 274 | dociąg trwa |

Niezmienione pozostaje główne ustalenie: **największa dziura to roczniki 1999–2015 prawa
miejscowego**, ok. 1,19 mln aktów, których nie ma wcale. Pobieranie idzie z czterech adresów,
rocznik po roczniku wstecz.

---

## Jak sprawdzać kompletność — reguła dnia 16.09.2026

**Sprawdzianem jest porównanie deklarowanego z pobranym i składu z bazą, nie brak komunikatu
o błędzie.** Bieg, który kończy się bez wyjątku, nie dowodzi niczego — tego dnia cztery razy
okazało się, że narzędzie melduje sukces, nie zrobiwszy tego, co miało.

Cztery przypadki z jednego dnia, dla przykładu:

* Ładowacz samorządów zawodowych wstawił **7 690 aktów bez wiersza w `wspolne.indeks`**.
  Wpis do rejestru robi się z `ON CONFLICT DO NOTHING`, bo to chroni przy wznowieniu; przy
  dwóch biegach naraz ta sama klauzula przemilczała zajęty adres trwały. Akty nie miały numeru
  DanacoLex i były niewyszukiwalne, a bieg zameldował sukces. Wyszło z porównania liczby
  wierszy w tabeli z liczbą plików w składzie.
* OCR skanów NIL zameldował **8 177 aktów „do przeglądu"**, nie przerobiwszy żadnego: ścieżki
  skanów nie było tam, gdzie jej szukał, OCR dostawał pusty plik, a bramka jakości uczciwie
  odrzucała pustkę. Wyłapało to **tempo 211 plików na sekundę** — niemożliwe dla OCR.
  Liczba zbyt dobra jest sygnałem tak samo jak liczba zbyt zła.
* Bieg OCR prawa miejscowego **milczał dwadzieścia minut**, choć zapisał w tym czasie 10 104
  pliki: `ProcessPoolExecutor.map` oddaje wyniki w kolejności zgłoszenia, więc jeden akt na
  68 stron wstrzymał meldunki o wszystkich gotowych po nim. Postęp mierzy się liczbą plików
  na dysku, nie ostatnią linią dziennika.
* Wykaz braków prawa miejscowego pokazywał jako „nie pobrane" **2 285 aktów, których pobierać
  nie ma czego** — PDF jest obrazem, `pdftotext` zwraca zero znaków. Braku nie da się ocenić
  bez zajrzenia w treść.

### Kolejka to nie ubytek

Dwa stany wyglądają tak samo w prostym zliczeniu, a znaczą co innego:

| stan | rozpoznanie | co to znaczy |
|---|---|---|
| **kolejka** | akt ma pustą kolumnę numeru | ładowacz jeszcze pracuje, przebieg numerujący to domknie — **nie jest to ubytek** |
| **ubytek** | akt ma numer, ale nie ma wiersza w `wspolne.indeks` | adres trwały zajął inny wiersz, akt jest niewyszukiwalny |

Pomylenie ich kosztowało tego dnia dwie pomyłki w przeciwne strony: raz wzięto kolejkę za
ubytek (508 aktów resortowych, które po chwili same się ponumerowały), raz ubytek za sukces
(te 7 690). Rozróżnia je `wspolne.rozjazd_numerowania`, a `wspolne.opisz_rozjazd` pisze
komunikat mówiący wprost, który stan zaszedł.

**Pomiar w trakcie biegu jest migawką.** Liczba aktów miejscowych bez wpisu w rejestrze wynosiła
119 w chwili, gdy ładowacz wstawiał kolejną partię, i zero minutę później. Każdy pomiar robiony
przy pracującym biegu trzeba oznaczyć godziną albo powtórzyć po jego zakończeniu.

### Gdzie stoją kontrole

* `baza/ladowanie/wspolne.sprawdz_indeks` — w ładowaczach, które **same** piszą do rejestru
  (`samorzady_wczytaj`, `interpretacje_wczytaj`, `prawo_ue_wczytaj`). Rozjazd po partii przerywa
  bieg i podaje adres trwały konfliktu.
* `baza/ladowanie/wspolne.rozjazd_numerowania` — w przebiegach numerujących
  (`baza/indeksy/prawo_miejscowe_indeks.py`, `baza/indeksy/dzienniki_resortowe_nr.py`).
  Ładowacze `prawo_miejscowe_wczytaj` i `dzienniki_resortowe_wczytaj` do rejestru **nie piszą** —
  wstawienie kontroli do nich zgłaszałoby rozjazd przy każdej partii.
* `kontrola/kontrola_skladu.py` — reguły składu; jego próg 200 bajtów przepuszcza pliki z samą
  żywą paginą, więc obok potrzebny jest sprawdzian treści, nie tylko rozmiaru.
