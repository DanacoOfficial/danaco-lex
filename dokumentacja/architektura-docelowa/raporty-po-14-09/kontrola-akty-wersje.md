ZASTRZEŻENIA

## Co się potwierdziło (policzone samodzielnie na materiale)

Produkty istnieją i mają treść. Przeliczenia własne, strumieniowo, `split("\n")`:

- `akty-wersje.jsonl` — 222 774 wiersze, 0 uszkodzonych, 155 039 łańcuchów. Zgadza się.
- Tożsamość łańcucha odtworzona od zera z `rejestr-164434-aktow.json`: 164 434 wpisy, 9 395 kopii TJ, 155 039 łańcuchów. **0 łańcuchów zgubionych, 0 nadmiarowych** — zbiory identyczne.
- Początek: 135 029 (`entryIntoForce` 135 011 + `validFrom` 18) / 20 003 (`promulgation` 16 903 + `announcementDate` 3 100) / 7 braków. Zgadza się.
- `obowiazuje_do` w 128 952 wersjach, 19 538 łańcuchów wielowersyjnych, najdłuższy 317 = DU/1964/296. Zgadza się.
- Oś aktu spójna: 0 luk między wersjami, 0 nakładek, 0 przypadków `od > do`, numeracja ciągła.
- `przepisy-daty.jsonl` — 204 287 wierszy, 0 uszkodzonych, 1 162 + 203 125, 369 aktów, rozkład pewności co do sztuki.
- Etap porównania brzmień odtworzony od zera z `artykuly_historyczne` + `akty_wersje`: 370 964 / 287 / 47 781 / 203 125 / 155 344 — **wszystkie pięć liczb trafione dokładnie**.
- **Próba 250 jednostek (1 057 rekordów), pole po polu** (`eli_aktu`, `obowiazuje_od`, `obowiazuje_do`, `pewnosc`, `akt_zmieniajacy`): **zero niezgodności**. Kod liczy to, co deklaruje.
- Wszystkie 791 ELI aktów zmieniających istnieje w rejestrze.
- `jednostka`: 0 wartości z polskimi znakami, 0 o nietypowym kształcie.

Wada nie leży w wykonaniu. Leży w metodzie i w tym, co raport przemilcza.

## Ustalenia

**1. Wszystkie 12 593 rekordy „wysokiej pewności" mają okres nachodzący na poprzedni.**
`przepisy_daty_z_wersji.py` zamyka brzmienie N dniem przed datą *następnego tekstu jednolitego*, a otwiera brzmienie N+1 datą *nowelizacji*, która jest wcześniejsza. Liczba par z nakładką = 12 593, i pewność następnego rekordu to w 12 593 przypadkach na 12 593 „wysoka". Przykład: `KPA art. 40` — brzmienie 8 do `2024-04-01`, brzmienie 9 od `2023-05-12` (nowe brzmienie zaczyna się 10 miesięcy przed końcem starego). Dokładnie ten podzbiór, który raport przedstawia jako najlepszy wynik gałęzi, jest wewnętrznie sprzeczny.

**2. 1 943 rekordy mają `obowiazuje_do` wcześniejsze niż `obowiazuje_od`.**
`os_czasu_aktow.py` ma zabezpieczenie (`if do < od: do = od`), `przepisy_daty_z_wersji.py` nie ma. Przykład: `KC art. 221` brzmienie 1 — od `2013-12-17`, do `2013-12-16`.

**3. 1 072 jednostki sklejają dwa różne artykuły w jeden klucz — i to unieważnia punkt 3 „Nierozstrzygniętych".**
Klucz to `(akt_skrot, oznaczenie)`, a w materiale indeks górny jest spłaszczony: `art. 22¹` i `art. 221` KC mają oba `oznaczenie: "art. 221"` i **ten sam `wersja_id`**. Sprawdzone w źródle: `wersja_id 25` (2013-12-17) niesie dwa teksty — „Za konsumenta uważa się…" (art. 22¹) i „Czynności prawne określające zarząd…" (art. 221). Kod je sortuje i melduje naprzemienną „zmianę" przy każdym tekście jednolitym.
Skala: 2 135 zduplikowanych trójek `(akt, jednostka, wersja_id)`, 4 347 rekordów źródłowych, **8 408 wierszy produktu**. Inne przykłady: `KC art. 431`, `art. 331`, `art. 358`, `art. 421`, `art. 10701`, `DU/1982/19 art. 11a`.
Kluczowe: **2 221 z 2 315 wierszy o pewności „niska" (95,9 %) leży w jednostkach z kolizją.** Raport pisze o nich „albo luka rejestru, albo zmiana redakcyjna tekstu jednolitego — wymaga oględzin Operatora". To nie jest luka rejestru. To artefakt własnego klucza i nie wymaga Operatora, tylko poprawki klucza.

**4. Gałąź eli-U nie zwija kopii tekstu jednolitego do aktu macierzystego.**
97 ze 137 aktów (71 %) to obwieszczenia, nie akty. **538 z 1 162 rekordów (46 %)** wisi pod ELI obwieszczenia. W 44 przypadkach ten sam akt występuje pod dwiema tożsamościami naraz — np. `DU/2026/554` obok `DU/1992/86` (UPDOP), `DU/2021/450` obok `DU/1997/602`, `DU/2008/271` obok `DU/2001/1381`. `DU/2010/1190` (193 rekordy) to obwieszczenie tekstu jednolitego Ordynacji wyborczej `DU/1998/602`, która w tym samym pliku figuruje osobno.
`reguly_osi_czasu.zbuduj_mape_lancuchow` istnieje właśnie po to, a komentarz w `przepisy_daty_z_wersji.py` tłumaczy, dlaczego bez tego „dwie trzecie kodeksów trafiłoby na pustą listę nowelizacji". `przypisy_ujednoliconych.py` tej reguły nie stosuje — czyli zaszedł dokładnie ten rozjazd, któremu wspólny moduł miał zapobiec.

**5. Test „wszystkie 791 potwierdzone w rejestrze ELI" nic nie dowodzi; mocniejszy test obala 47 %.**
Istnienie ELI w rejestrze potwierdza tylko, że akt istnieje. Sprawdziłem, czy akt zmieniający stoi na krawędzi `Akty zmieniające` / `Nowelizacje po tekście jednolitym` aktu, do którego jest przypięty: **373 z 791 (47,2 %) — nie stoi**. Krawędź odwrotna (`Akty zmienione`) też nie potwierdza żadnego z tych 373.

**6. 46 rekordów przypisanych do jawnie niewłaściwego aktu: DU/1992/85.**
`eli-U/DU/1992/D19920085Lj.pdf` to obwieszczenie Marszałka Sejmu z 24.11.2017 ogłaszające tekst jednolity **ustawy o podatku dochodowym od osób prawnych**. Rejestr: `DU/1992/85` = „Ustawa z dnia 15 lutego 1992 r. o zmianie ustawy – Prawo budżetowe", `DU/1992/86` = UPDOP. Pod `DU/1992/85` leży 46 rekordów, pod `DU/1992/86` — 1. Przypisane jednostki to `art. 9a ust. 4`, `art. 9b`, `art. 12 ust. 1b`, `art. 15 ust. 1aa` — bezspornie UPDOP. Parser bierze ELI z nazwy pliku i nigdy nie sprawdza, czy treść PDF odpowiada temu ELI ani czy ELI jest aktem, czy obwieszczeniem.

**7. „27 559 aktów ma status wygaszony, a rejestr nie podaje daty końca" — zawyżone około 16-krotnie.**
Liczba 27 559 się zgadza, ale jej skład nie potwierdza zdania. Rozkład statusów w rejestrze:
- 15 042 — status `"bez statusu"`; rejestr nie podaje żadnego statusu, kwalifikacja wyłącznie przez `inForce=NOT_IN_FORCE`. `powod_konca` brzmi „status bez statusu, rejestr bez daty zakończenia" — zdanie, które samo siebie znosi.
- 10 799 — `"akt jednorazowy"`, z czego **10 773 ma w rejestrze `inForce: IN_FORCE`**. Rejestr mówi, że obowiązują; produkt twierdzi, że są wygaszone.
- 5 — `"brak mocy prawnej"` przy `inForce: IN_FORCE`.
- Status faktycznie uchylający/wygaszający ma **1 713** łańcuchów.
Punkt 1 „Nierozstrzygniętych" i wiersz „25 598" w tabeli kompletności są w tym kształcie nieprawdziwe.

**8. 157 wersji ma datę końca, której nie ma w źródle, opatrzoną fałszywym pochodzeniem.**
W rejestrze 160 łańcuchów ma datę końca wcześniejszą niż początek. `os_czasu_aktow.py` cicho podnosi `do` do `od` i mimo to zapisuje `powod_konca: "ELI:repealDate"`, `pewnosc: "wysoka"`. Sprzeczność źródła zostaje wymazana zamiast oznaczona; brak licznika.
- `MP/1993/281`: rejestr `repealDate 1993-05-17`, `entryIntoForce 1993-05-27` → plik `obowiazuje_do: "1993-05-27"`, `powod_konca: "ELI:repealDate"`.
- `DU/2004/2642`: rejestr `2004-12-29` → plik `2005-01-01`.
- `MP/1995/613`: rejestr `expirationDate 1995-10-31` → plik `1995-11-18`, `powod_konca: "ELI:expirationDate"`.
Osobno `DU/1926/646`: rejestr podaje `expirationDate 2933-10-11` (odrzucone przez zakres lat), a powód brzmi „rejestr bez daty zakończenia" — rejestr datę podaje, tylko niemożliwą. Powód kłamie.

**9. Dwie metryki podają dwie różne liczby na to samo, a raport cytuje tę, której nie potwierdzam.**
- `METRYKA-akty-wersje.json`: 109 391 / 45 641 / 7
- `METRYKA-kompletnosc-osi.json` i tabela w raporcie: 109 431 / 45 601 / 7
Moje niezależne liczenie: **109 391 / 45 641 / 7** — czyli pierwsza. Repozytorium: moje 28 998 / 4 969 / 4 wobec opublikowanych 29 009 / 4 958 / 4.
Rozjazd to 40 łańcuchów, wszystkie takie, których koniec pochodzi z krawędzi (`ELI:references:Uchylenia wynikające z` 27, `Akty uchylające` 13). `os_czasu_aktow.py` liczy je jako częściowe (pewność średnia), `raport_kompletnosci.py` jako kompletne (bo data jest). Przykład: `DU/2008/1664`. Trzeba rozstrzygnąć jedną regułę i przeliczyć obie metryki.

**10. 243 odnośniki zniknęły bez śladu.**
`przypisy_ujednoliconych.py`, pętla po `bez_kotwicy`: `if not jednostka: continue`. Z 245 odnośników bez kotwicy rekord dostają 2. Pozostałe 243 nie mają wiersza, identyfikatora ani powodu — istnieją wyłącznie jako liczba w metryce. To jest cicha pustka wprost w kodzie.

**11. 3 rekordy bez jednostki i bez powodu.**
`DU/2016/1479` odn. 1, `DU/2008/1507` odn. 2 i odn. 6. Każdy niesie `data_zmiany` i `akt_zmieniajacy`, ale nie nazywa przepisu i nie podaje, dlaczego. Metryka liczy 15 rekordów bez jednostki; 12 ma powód, 3 nie mają.

**12. Jeden plik eli-U nigdy nie został otwarty i nigdzie tego nie odnotowano.**
Na dysku 6 148 PDF-ów, metryka mówi 6 147. Brakuje `D19830144.pdf` (DU/1983/144) — nazwa bez członu `Lj`, więc `eli_z_nazwy` zwraca `None`, a `if eli:` w `wykaz_plikow()` odrzuca plik bez licznika i bez wpisu do dziennika. Raport sam podaje raz 6 148, raz 6 147, nie zauważając różnicy.

**13. 101 rekordów ignoruje zastrzeżenie o odroczonym stosowaniu, które stoi w tym samym odnośniku.**
`DU/1998/602` odn. 25 (`art. 18 ust. 1a`): odnośnik mówi „ma zastosowanie od kadencji organów jednostek samorządu terytorialnego **następującej po** kadencji, w trakcie której ustawa weszła w życie" — rekord zapisuje `2009-12-24`, czyli dzień wejścia w życie ustawy. Bez `powod`, bez flagi. Tak samo `DU/1998/602` odn. 124 i odn. 23, `DU/1992/85` odn. 50.
Osobno `DU/1982/210` odn. 2 (`art. 108a § 1`): rekord — uchylenie od `2003-01-15`, bez końca. Ten sam odnośnik mówi dalej: „uchylenie utraciło moc z dniem 28 kwietnia 2005 r. na podstawie wyroku TK sygn. akt K 42/02". Przepis odżył; produkt tego nie wie, choć miał to zdanie w ręku.

**14. 149 rekordów ma w `tresc_odnosnika` doklejony tekst aktu.**
Np. `DU/1964/276` odn. 1 — ogon „ Rozdział 2 Przepisy organizacyjne"; `DU/1992/85` odn. 19 — ogon „ 3. W przypadku wyboru metody, o której mowa w ust. 1 pkt 2, podatnicy…". Sprawdziłem, czy to zatruło daty: 0 rekordów ma w treści dwie frazy „weszła w życie z dniem", więc żadna data nie została przejęta z cudzego zdania. Skutek jest na razie prezentacyjny, ale pole nie jest czyste i granica odnośnika nie jest wyznaczana.

**15. Trzy rzeczy, które raport zaciera w tabeli końcowej.**
- `rodzaj_zmiany` jest `null` we wszystkich 203 125 wierszach z porównania brzmień (99,4 % produktu). Pole jest zadeklarowane i puste dla źródła dominującego.
- 47 781 wierszy (23 %) to nie zmiany, tylko „brzmienie zastane w najstarszym dostępnym tekście jednolitym"; `obowiazuje_od` jest tam ograniczeniem górnym, nie datą zmiany. Wchodzą do puli „188 217 średnia" jako daty.
- Ryzyko podstawienia przy odesłaniach raport podaje jako marginalne. Rekordów z `jakosc_publikatora` zawierającym „(przez odesłanie)" jest **784 z 1 162, czyli 67,5 %**, w tym 603 z dopiskiem „publikator bez roku, rok z daty ustawy" — czyli podwójne wnioskowanie (akt znaleziony przez odesłanie, rok publikatora dorobiony z daty ustawy).

## Co trzeba poprawić, w kolejności

1. Poprawić klucz jednostki w `przepisy_daty_z_wersji.py` tak, by rozróżniał `art. 22¹` od `art. 221` (albo — gdy materiał tego nie niesie — wykrywać duplikat trójki `(akt, jednostka, wersja_id)` i oznaczać jednostkę jako nierozstrzygalną, nie budować z niej osi). Przeliczyć 2 315 wierszy „niska" i wycofać punkt 3 „Nierozstrzygniętych".
2. Uzgodnić domknięcie brzmienia z otwarciem następnego — 12 593 nakładki i 1 943 ujemne okresy.
3. Wpiąć `zbuduj_mape_lancuchow` w `przypisy_ujednoliconych.py` i przeliczyć 538 rekordów; sprawdzić ELI wobec treści PDF (przypadek `DU/1992/85`).
4. Rozbić 27 559 na „faktycznie wygaszone bez daty" (1 713) i resztę; poprawić punkt 1 „Nierozstrzygniętych" i wiersz 25 598 w tabeli.
5. Oznaczyć 157 przypadków `koniec < początek` zamiast je zaciskać; odebrać im `pewnosc: wysoka` i `powod_konca` wskazujący pole, z którego wartość nie pochodzi.
6. Uzgodnić jedną regułę kompletności i przeliczyć obie metryki (rozjazd 40 łańcuchów).
7. Zapisywać wiersz z powodem dla 243 odrzuconych odnośników, 3 rekordów bez jednostki i pliku `D19830144.pdf`.
8. Przenieść zastrzeżenie o odroczonym stosowaniu do `powod` w 101 rekordach; obsłużyć przywrócenie przepisu wyrokiem TK.
