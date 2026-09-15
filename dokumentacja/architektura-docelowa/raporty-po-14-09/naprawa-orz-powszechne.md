Gałąź sądów powszechnych — zrobione.

## Produkt
- `/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/orzeczenia-powszechne.jsonl` — 533 085 wierszy, 660 MB, 40 pól na pozycję
- `/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/METRYKA-orz-powszechne.json`
- Kod: `/danaco/projekty/danaco-lex/weryfikacja/powszechne/` — `reguly.py`, `01-indeks-portalu.py`, `02-stara-baza.py`, `03-scal.py`, dziennik w `dziennik/`, pliki pośrednie w `wynik/`

## 1. Część wspólna
Materiał zastany 436 701 (SA 94 238, SO 160 855, SR 37 105, powszechny 144 503), indeks Portalu 468 062.

| | pozycji |
|---|---:|
| zastana + Portal | 380 404 |
| tylko zastana | 56 297 |
| tylko Portal (nowe) | 96 384 |
| **razem po scaleniu** | **533 085** |

Dopasowanie warstwami: sygnatura+data+sąd 294 019, sygnatura+data 75 784, sygnatura+sąd bez daty 9 431 (ta warstwa sama jest dowodem błędu daty), reszta 1 170. Pozycji Portalu dopasowanych 359 881 — mniej niż 380 404, bo 17 752 rekordów zastanych to powtórzenia (oznaczone polem `powtorzenie_danaco_id`, nic nie usunięto).

56 297 pozycji bez odpowiednika w Portalu to w większości materiał sprzed 2010 r. i z innych źródeł: `archiwum-danaco` 32 108, `standardyprawa` 17 441.

## 2. Daty — twierdzenie starej dokumentacji nie potwierdza się
Trzy niezależne głosy: kolumna `data_wyroku`, data z sentencji własnej treści, data z indeksu Portalu.

| porównanie | próba | rozbieżne |
|---|---:|---:|
| kolumna ↔ Portal | 380 377 | 10 390 (**2,73 %**) |
| kolumna ↔ treść | 426 284 | 45 746 (10,73 %) |
| treść ↔ Portal | 370 982 | 46 357 (12,50 %) |

Próba trójgłosowa 370 981: zgodne 324 007 (87,3 %), kolumna odosobniona **618**, Portal odosobniony 5 687, treść odosobniona 37 767.

Dokumentacja starego systemu twierdzi 66,6 % błędnych dat. Zmierzone wobec niezależnego głosu Portalu — 2,73 %. Twierdzenie jest zawyżone o ponad rząd wielkości.

Głos treści jest najsłabszy z trzech: z 37 767 przypadków, w których odbiega od zgodnych kolumny i Portalu, 37 519 (99,3 %) wskazuje datę **wcześniejszą**, a 33 688 o ponad 31 dni. To podpis daty cytowanej (orzeczenie pierwszej instancji, decyzja ZUS, umowa), nie błąd kolumny. Rozstrzygnięcie w produkcie: pewna 427 136, prawdopodobna 97 593, sporna 7 362, niepewna 986, brak głosów 8.

## 3. Sądy
516 378 z 533 085 (96,9 %) przypięte do jednostki taksonomii. Źródło: Portal 375 025, baza zastana 46 315, baza zastana po odzyskaniu urwanej nazwy 690.

- **53 170 nazw rodzajowych zastąpiono konkretną jednostką** z Portalu.
- Kod sądu Portalu (8 cyfr, budowa `15|apelacja|okręg|rejon`) daje szczebel wprost; nazwę odczytano z wyciągów treści większością głosów. Rozwiązano 338 z 353 kodów.
- 15 kodów nierozwiązanych (7 589 pozycji indeksu) — każdy z powodem w metryce. Reguła domykania „reszta okręgu" nie przypisała żadnego: w każdym okręgu zostawało ≥2 wolnych rejonów, więc odmówiła zgadywania.
- Wykryta wada zastanego wyciągu: w 40 835 rekordach pole `sad`/`sad_norm` zawiera nie nazwę, tylko urwany fragment uzasadnienia („SĄD REJONOWY W EŁKU PROWADZI KW NR..."). Nazwę odcięto tym samym wzorcem co z treści; tam, gdzie po nazwie stoi czasownik (cytat cudzego orzeczenia), świadomie nie przypisano nic.

Trafność starego podziału na gałęzie, wobec szczebla z taksonomii: SA→apelacyjny 93 822 / okręgowy 124 / rejonowy 33; SO→okręgowy 153 056 / rejonowy 5 045; SR→rejonowy 32 199 / okręgowy 438. Gałąź „powszechny" rozbiła się na rejonowy 73 575, okręgowy 62 680, apelacyjny 895.

## 4. Wydziały i gałąź prawa
1 333 kody wydziałów z indeksu, nazwa odczytana z wyciągów (18 nazw, w tym rozróżnienie „cywilny" / „cywilny odwoławczy"). Przez słownik właściwości rzeczowej przypisano gałąź i porównano z gałęzią z kodu repertorium:

- zgodne **368 704**, rozbieżne 5 170 (1,4 %), tylko z kodu 55 398, tylko z wydziału 4 532, żadne 2 897.

Tez łącznie 97 566 (54 687 z bazy zastanej, 43 468 z indeksu Portalu).

## Nierozstrzygnięte — z powodem, nie ciszą
1. **16 707 pozycji bez jednostki sądu.** 9 219 — nazwa rodzajowa w bazie zastanej i brak dopasowania do Portalu (materiał `standardyprawa`, w którym treść to samo uzasadnienie bez sentencji); 5 452 — nazwa z bazy zastanej nie łączy się z taksonomią; 2 036 — kod sądu Portalu nierozpoznany.
2. **15 kodów sądu Portalu.** Żaden wyciąg tych sądów nie zawierał nazwy albo wariant nazwy jest zanonimizowany do inicjału („Sąd Rejonowy w S."). Największe: 15101510 (2 103 poz.), 15101505 (2 080), 15551535 (1 420). Rozstrzygnięcie wymaga urzędowego wykazu kodów Portalu, którego nie ma na dysku.
3. **8 585 pozycji bez daty z własnej treści** (`sposob_daty` = `nie-znaleziono`) plus 1 831 bez treści. Po zaostrzeniu filtru cytowań część postanowień drugiej instancji świadomie nie dostaje daty zamiast dostać cudzą.
4. **8 pozycji bez żadnego głosu o dacie.**
5. **4 805 sygnatur z rocznika późniejszego niż data orzeczenia** i 1 661 z datą o ponad 5 lat późniejszą niż rocznik — oznaczone polami `rocznik_sygnatury` / `data`, do decyzji Operatora.
6. **15 493 rekordów SA (16,5 %) ma kod repertorium nieapelacyjny** (C 8 352, K 2 276, GC 2 193, U 1 347). To częściowe potwierdzenie twierdzenia o sygnaturze pierwszej instancji — ale szczebel z taksonomii pokazuje, że 99,8 % tych rekordów rzeczywiście należy do sądu apelacyjnego, więc błędna jest sygnatura, nie przypisanie sądu.
7. **Luka w pobraniu indeksu Portalu: okno `2020-03` nie ma pliku.** 78 okien miesięcznych bez pliku, wszystkie poza tym z lat 1994–2005 (Portal jest tam szczątkowy) oraz `2026-10` (przyszłość). `2020-03` to realna dziura — kilka tysięcy orzeczeń.

Do katalogów objętych pobieraniem (`portal-ms-tresc`, `sn`, `tsue-cellar`, `eli-T`) tylko czytano; `stara-baza/` nietknięta; nic nie usunięto.
