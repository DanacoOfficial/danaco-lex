RAPORT — komentarze, linie orzecznicze, tezy, słownik gałęzi

PRODUKTY (wszystkie w `/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/`)
- `pismiennictwo.jsonl` — 4 493 wiersze (3 378 komentarzy + 1 115 linii z zagnieżdżonymi 9 723 powiązaniami)
- `tezy-zebrane.jsonl` — 1 073 638 tez, 1,23 GB
- `tezy-odrzucone.jsonl` — 33 840 tez odrzuconych przez bramkę, 35 MB (nic nie skasowane)
- `taksonomia-galezi-v2.json` — 10 gałęzi, 60 dziedzin
- `METRYKA-pismiennictwo.json` — liczona z gotowych plików, nie z dzienników

Kod: `/danaco/projekty/danaco-lex/weryfikacja/` — `przebieg_orzeczen.py`, `teksty_orzeczen.py`, `pismiennictwo_przypiecie.py`, `tezy_zebranie.py`, `tezy_dowiazanie.py`, `tezy_odrzuty_oznaczenie.py`, `akty_wedlug_galezi.py`, `taksonomia_galezi.py`, `metryka_pismiennictwo.py`.

1. KOMENTARZE — 3 344 z 3 378 przypięte (98,99 %)
- 3 300 z pewnością wysoką, 44 ze średnią (numer wieloznaczny rozstrzygnięty brakiem indeksu górnego: `art. 22¹ KC` i `art. 221 KC` zapisują się w źródle identycznie jako „221”; rozróżnia je pole `numer_druk`, kolizji takich jest 78).
- 26 bez numeru w źródle — 17 dostało kandydatów wyprowadzonych z tytułu i nagłówka (pewność „propozycja”), 9 nie ma w tytule żadnego powołania.
- 8 wskazuje jednostki UoSUS (7a, 33a, 33b, 62b, 93a, 93b, 97a, 116b), których nie ma ani w brzmieniach aktualnych (225 jednostek), ani w historycznych. **Nierozstrzygnięte**: brak w naszym wykazie czy błędne oznaczenie w komentarzu — wymaga decyzji Operatora.
- „261 komentarzy poza tabelą aktów”: dziś takich jest **0**. Wszystkie 18 skrótów (KC 1 017, KPC 586, KK 449, KPK 405, KKW 395, KPA 226, UoSUS 201, USTAWA-O-RACHUNKOWOSCI 51, USPN 23, DU/1999/931 11, reszta pojedynczo) stoją wprost w tabeli aktów; żaden komentarz nie potrzebował aliasu. Tabela `akty_aliasy` pokazuje, że przepisano je wcześniej (USUS, USNP, UODO, PWKK, UDE, UPNO).

2. LINIE ORZECZNICZE — 795 z 1 115 domkniętych w pełni
- Przepis: 969 linii (86,9 %) ma przynajmniej jedną jednostkę redakcyjną, razem 2 820 przypięć. Linia nie ma pola z przepisem — wydobywam je z treści trzema wzorcami: skrót (`art. 6 KC`), forma opisowa (`Ordynacji podatkowej`, `Konstytucji`) i nazwa ustawy (`ustawy o księgach wieczystych i hipotece`). Sama tablica skrótów legalisowych (PostAdmU→PPSA, OrdPU→OP, VATU, PDOFizU, PDOPrU, PrZamPubl→PZP) podniosła wynik z 489 do 673 linii, wzorzec nazwowy do 795.
- 146 linii bez przepisu — powołują akty, których w wykazie nie ma: KH (26 powołań, Kodeks handlowy z 1934 r.), KZ (23, Kodeks zobowiązań z 1933 r.), EKPCz (17) i kilkadziesiąt ustaw powołanych opisowo w formie, której nie da się jednoznacznie odwzorować.
- 117 linii bez dziedziny: 109 odzyskało dziedzinę z powołanych aktów, **8 zostaje bez** — nie powołują żadnego aktu z wykazu.
- 118 linii nie ma ani jednego wiersza w `linia_orzeczenia` — to brak po stronie bazy zastanej, nie po naszej.
- Powiązania: 7 009 z 9 723 trafione (72,09 % — zgodne z pomiarem bazy zastanej). Droga: 6 980 po sygnaturze, 29 po `lex_nr`. **Błąd wykryty i naprawiony**: `sygnatura_norm` w wyciągu jest zapisana wielkimi literami („I ACA 287/18”), a w powiązaniach naturalnie — bez zrównania wielkości liter trafialność wynosiła 37,4 %. Z 7 009 trafień 4 610 ma pewność wysoką, 2 399 niską (ta sama sygnatura występuje w kilku sądach, data nie rozstrzyga). 2 714 powiązań wskazuje orzeczenia spoza naszych 3 181 383.

3. TEZY — 1 073 638 z czterech źródeł, każda z pochodzeniem i pewnością
| Pochodzenie | Tez | Pewność | Bramka |
|---|---:|---|---|
| Portal Orzeczeń (`thesis`) | 44 661 | urzędowa | nie dotyczy |
| baza zastana — teza własna | 203 007 | wysoka/średnia | nie dotyczy |
| baza zastana — fragment uzasadnienia | 747 362 | **niska** | nie dotyczy |
| autotezy z tabeli `autotezy_ai` | 61 238 z 89 360 | średnia | przeszła (68,5 %) |
| autotezy GPU | 17 370 z 23 088 | średnia | przeszła (**75,2 %**) |

- **Ustalenie o ciężarze**: 747 362 z 950 369 tez bazy zastanej (78,6 %) to nie tezy, tylko dosłowne fragmenty uzasadnienia. Sprawdzone maszynowo na 3 576 pozycjach, dla których mam treść orzeczenia: 97 % pozycji ze źródła `archiwum-danaco` występuje w tekście wyroku słowo w słowo (mediana 630 znaków wobec 167 w zbiorze `eureka`). Nie usuwam ich — dostają `postac: fragment-uzasadnienia` i pewność niską, żeby nie weszły do wyszukiwarki jako teza sądu.
- Bramka: próg 0,22 i minimum 5 wspólnych rdzeni, przejęte z kontroli z 06.09.2026, żeby liczby były porównywalne. Przyspieszenie: rdzenie liczone raz na zdanie, okno to suma sąsiadów — wynik identyczny, 200 tokenizacji zamiast 600 na orzeczenie. Treść znaleziono dla wszystkich 13 160 orzeczeń GPU i 41 263 orzeczeń `autotezy_ai`, więc żadna teza nie odpadła z braku tekstu.
- Odrzuty: 29 113 z 33 840 miało pokrycie poniżej 0,05, tylko 928 leżało tuż pod progiem (0,20–0,22). **Wada bramki, którą oznaczyłem**: 7 938 odrzutów (23,5 %) to tezy krótkie, mające mniej niż 5 rdzeni wyrazowych — bramka nie mogłaby ich przepuścić przy żadnej treści orzeczenia (mediana 163 znaki wobec 373 w tezach przyjętych). Mają `klasa_odrzutu: bramka-niewykonalna` i osobny powód techniczny; to wada miary, nie ocena tezy. Pozostałe 25 902 to rzeczywisty brak pokrycia.
- Dowiązanie tez Portalu do naszych orzeczeń: 39 879 z 44 661 (89,3 %), z tego 18 785 rozstrzygniętych dodatkowo datą; 2 927 wieloznacznych (kilka orzeczeń o tej samej sygnaturze), 1 855 bez dowiązania (orzeczenia jeszcze nie pobrano).

4. SŁOWNIK GAŁĘZI v2 — 10 gałęzi, 60 dziedzin
- **Kody repertorium: 3 177 370 z 3 181 383 przypisanych (99,87 %)**, wobec 3 107 991 (97,69 %) przed pracą. Bez gałęzi zostaje 4 013 zamiast 73 392; kodów bez przypisania 22 zamiast 325.
  - 135 454 orzeczeń odzyskano jedną poprawką odczytu: sygnatury pisane bez spacji po numerze wydziału („IIK 45/12”) dawały kod „IIK”. Reszta to 209 dołożonych kodów (izby SN, uchwały NSA, SOKiK, rejestrowe) i awaryjne odwzorowanie po małych literach („Aca”→„ACa”).
  - Powody pozostałych 4 013: 1 357 sygnatur niesie sam numer wydziału bez kodu, 1 269 ma kod rozpoznany co do organu, ale nie co do przedmiotu (NWW, Zs, WSP i 4 inne — **wypisane imiennie do rozstrzygnięcia przez Operatora**), 526 sygnatur nie ma postaci kod+numer, 489 nie ma sygnatury, 372 przypada na 15 kodów jednostkowych.
- **Właściwość rzeczowa: 26 z 26 rozstrzygniętych, zero pustych kratek.** 22 pozycje mają gałąź, 4 są **jawnie wyłączone z podziału z powodem**: `wizytacyjny`, `informacji_sadowej`, `sluzba_pracownicza` to komórki nieorzecznicze, `inny` to nierozpoznany rodzaj spraw idący do kolejki ręcznej. W propozycji v1 pięć pozycji nie miało gdzie trafić (dodatkowo `sadowoadm_gospodarczy`, teraz w gałęzi gospodarczej).
- **Wada konstrukcyjna propozycji, którą zmierzyłem**: kod `SA/xx` mówi „wojewódzki sąd administracyjny, miasto”, a nie o czym jest sprawa. Skutek: 189 642 orzeczeń gałęzi administracyjnej powołuje ustawę podatkową (12,3 % tych, które mają w ogóle powiązany przepis), a gałąź finansowo-podatkowa zbiera tylko kasacje NSA z kodem FSK. Stąd reguła drugiego sygnału w v2: akt powołany w orzeczeniu podnosi gałąź podatkową do wiodącej, administracyjna zostaje poboczna. To także dowód, że przypisanie musi być zbiorem, nie jedną kolumną.
- **Poziom drugi wyprowadzony z danych**: 60 dziedzin zbudowanych z rozkładu aktów powoływanych w orzeczeniach każdej gałęzi, liczonego na 17 413 384 powiązaniach orzeczenie–przepis. Każda dziedzina niesie akty, które ją tworzą, z liczbą orzeczeń powołujących (np. „podatek od towarów i usług” — UPTU, 24 422 orzeczenia; „emerytury i renty” — 3 366 + 992). **Dziedzin bez pokrycia w danych: 0** — sprawdzone maszynowo.
- Cztery pytania z propozycji, odpowiedzi w pliku: (1) dziesięć gałęzi się broni; (2) `zawodowe-dyscyplinarne` zostaje osobną gałęzią — najczęściej powoływanym aktem jest Prawo o ustroju sądów powszechnych (926 orzeczeń), KPA tylko 2, więc to nie dziedzina administracyjnej; (3) prawo europejskie **i gałąź, i przekrój** — gałąź dla trybunałów, które nie mają ani polskiego kodu, ani właściwości, przekrój `europejski` dla polskich spraw stosujących prawo UE (EKPC powoływana w karnej 938, pracy 553, cywilnej 316 — nie tworzy własnej gałęzi); (4) progi pewności: wysoka → automat bez przeglądu, średnia → automat z przeglądem wyrywkowym 1 na 100, niska → zawsze człowiek.

NIEROZSTRZYGNIĘTE (świadomie zostawione Operatorowi)
1. 8 komentarzy do jednostek UoSUS, których nie ma w wykazie — brak w wykazie czy błąd oznaczenia.
2. 7 kodów repertorium (NWW, Zs, WSP, PRZN, RD, Pm, WSC — 1 269 orzeczeń): organ rozpoznany, przedmiot nie. Nie zgadywałem gałęzi.
3. 7 938 odrzutów bramki oznaczonych jako `bramka-niewykonalna` — wymagają innej miary niż próg z 06.09.2026 albo decyzji o odrzuceniu tez krótkich z zasady.
4. 2 927 tez Portalu o wieloznacznej sygnaturze i 1 855 bez dowiązania — domkną się, gdy skończy się pobieranie treści Portalu.
5. 146 linii bez przepisu, w tym powołania Kodeksu handlowego i Kodeksu zobowiązań — akty przedwojenne, uchylone, poza tabelą aktów; decyzja, czy je dociągać.
6. 2 399 powiązań linia–orzeczenie trafionych po sygnaturze niejednoznacznej (pewność niska) — do przeglądu albo do uzupełnienia o datę orzeczenia po stronie źródła.

Nie zapisywałem niczego do katalogów, w których trwa pobieranie, nie dotykałem `stara-baza/`, nic nie usunąłem. Praca masowa szła przez `nohup` w tle.
