mcp__ccd_session__mark_chapter nie jest potrzebny — mam komplet pomiarów. Werdykt:

**ZASTRZEŻENIA**

## Co się potwierdziło
- Plik `/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/orzeczenia-powszechne.jsonl` istnieje, 533 085 wierszy (policzone), 659 685 782 B, jeden zestaw kluczy w całym pliku, zero wierszy ze znakami U+0085/U+2028/U+2029. Kod i dziennik na miejscu.
- Wierność przepisania pól: sprawdzone **na wszystkich 533 085 wierszach** wobec `wynik/odlamki-stara/*.jsonl` i `wynik/portal-indeks.jsonl` — `data_kolumna`, `data_tresc`, `sygnatura_norm`, `tekst_znakow`, `ma_teze_zastana`, `data_portal`, `sygnatura_portalu`, `kod_sadu_portalu`, `teza_portalu`, nazwa i szczebel wobec taksonomii: **0 niezgodności**. Żaden `danaco_id` nie zginął (436 701 unikatów, zero powtórzeń).
- Zero cichych pustek w sądzie: rekordów bez `jednostka_id` i bez `sad_powod` — **0**.
- Próba 305 rekordów rekord po rekordzie: 0 rozbieżności pól, 11 bez jednostki (wszystkie z powodem), 3 z tekstem < 500 znaków.
- Liczby zgadzają się co do sztuki: status 380 404 / 56 297 / 96 384, warstwy, pewność 427 136 / 97 593 / 7 362 / 986 / 8, `sad_przypiety` 516 378, tezy 97 566, luka `2020-03` realna (sąsiedzi 2020-01: 2 557, 2020-02: 2 572), brakujących okien 78, po 2006 tylko `2020-03` i `2026-10`.
- Warstwa 3 faktycznie obnaża błąd kolumny: data Portalu zgodna z rocznikiem sygnatury w 9 367/9 422 (99,4 %), kolumna tylko w 7 773/9 395 (82,7 %).

## Zastrzeżenia

**1. Główny wniosek o datach opiera się na pomiarze okrężnym — nie ma wartości dowodowej.**
Warstwy 1, 2 i 5 dopasowania wymagają `data_wyroku == data Portalu` (`03-scal.py`, klucze `po_syg_data`, `po_rdzen_data`). Zgodność w nich jest wymuszona złączeniem. Rozbicie tablicy trzech głosów na warstwy:

| warstwa | zgodne | kolumna odosobniona | treść odosobniona | portal odosobniony | wszystkie różne |
|---|---:|---:|---:|---:|---:|
| 1+2+5 (rowność daty wymuszona) | 324 007 | **0** | 37 767 | 0 | 0 |
| 3 | 0 | 406 | 0 | 4 922 | 2 894 |
| 4 | 0 | 211 | 0 | 0 | 0 |
| 6 | 0 | 1 | 0 | 765 | 8 |

W 361 774 z 370 981 przypadków próby (97,5 %) kolumna **nie mogła** wyjść odosobniona. Zatem „kolumna odosobniona 618" i „kolumna ↔ Portal rozbieżne 2,73 %" nie mierzą jakości kolumny, tylko udział warstw bezdatowych. Zdanie „Twierdzenie [66,6 %] jest zawyżone o ponad rząd wielkości" nie ma pokrycia w przedstawionym pomiarze.
Pomiar niezależny, którego tamten agent nie zrobił — data wobec rocznika z sygnatury (złączenie go nie dotyka): kolumna **5 232 niemożliwych / 433 463 (1,21 %)**, treść 28 637 / 423 094 (6,77 %), Portal 1 662 / 474 929 (0,35 %). Wniosek co do kierunku się broni, ale kolumna myli się 8,5× częściej, niż raport podaje.

**2. „56 297 to w większości materiał sprzed 2010 r." — nieprawda.**
Z rozkładu po polu `data`: rok ≥ 2010 → **55 070 (97,8 %)**, przed 2010 → 1 227. Szczyt w 2013–2016 (9 783 / 11 816 / 10 407 / 8 345), czyli dokładnie tam, gdzie Portal jest gęsty. Wśród nich **6 558 rekordów o `zrodlo_zastane` = `portalms`** — materiał, który pochodzi z Portalu i nie dopasował się do świeżego indeksu Portalu. To dziura w złączeniu przedstawiona jako nieistotna. Do poprawy: rozbić te 56 297 na „materiał spoza Portalu" i „nieudane dopasowanie", osobnym polem. (Drobiazg przy okazji: `standardyprawa` to 17 444, nie 17 441.)

**3. 3 350 dat oznaczonych `pewna` przeczy własnej sygnaturze; 599 z nich jest dowodliwie błędnych.**
`rozstrzygnij_date` sprawdza `kolumna == tresc` przed sięgnięciem po Portal, więc dwa wtórne głosy przegłosowują rejestr urzędowy w **5 687** przypadkach — wbrew doktrynie zapisanej w komentarzu tej samej funkcji. W 599 z nich data Portalu zgadza się z rocznikiem sygnatury, a wybrana nie:
- `danaco_id` 2979159, `II AKa 136/18`, wybrano **2001-04-03** (`pewna`), Portal 2018-09-13
- `danaco_id` 2983732, `II AKa 128/18`, wybrano **2003-07-01** (`pewna`), Portal 2018-09-13
- `danaco_id` 2997145, `II S 26/22`, wybrano **2004-06-17** (`pewna`), Portal 2022-09-20
- `danaco_id` 3011692, `I ACa 1702/22`, wybrano **2017-12-01** (`pewna`), Portal 2025-01-21

Do poprawy: rocznik sygnatury musi wejść jako czwarty głos rozjemczy, a etykieta `pewna` nie może stać przy dacie sprzecznej z sygnaturą.

**4. 959 rekordów przypięto do pozycji Portalu o INNEJ sygnaturze (warstwy 5 i 6).** Raport nazywa to „resztą 1 170". Dziedziczą one z cudzej sprawy sąd, wydział, tezę i datę:
- `danaco_id` 475281, sygnatura `V ACa 406/09` → pid `151500000000503_I_ACa_000406_2009_Uz_2009-09-18_001` (**I** ACa 406/09)
- `danaco_id` 1261354, `VI ACa 422/09` → pid `154500000000503_I_ACa_000422_2009_Uz_2009-09-15_001`
- `danaco_id` 1261396, `I ACa 461/09` → pid `154500000003003_VI_ACa_000461_2009_Uz_2009-10-30_001`
- `danaco_id` 1261373, `I ACa 297/11` → pid `154500000003003_VI_ACa_000297_2011_Uz_2011-09-08_001`

`rdzen_sygnatury` odcina numer wydziału, a I ACa i VI ACa to różne sprawy tego samego sądu. Warstwę 6 należy oznaczyć jako niepewną albo odrzucić.

**5. 3 480 rekordów warstwy 2 dostało sąd inny niż konkretna nazwa z bazy zastanej — bez żadnego oznaczenia.** Warstwa 2 dopasowuje sygnatura+data bez sprawdzenia sądu, więc gdy stara nazwa rozwiązywała się do taksonomii, przypisanie z Portalu jest z definicji inne (kontrola: „ten sam sąd" — 0 przypadków na 3 480):
- `danaco_id` 659560, `I C 190/12`, baza zastana „Sąd Apelacyjny w Krakowie" → przypisano „Sąd Rejonowy w Bolesławcu"
- `danaco_id` 641918, `I ACa 754/12`, „Sąd Apelacyjny w Warszawie" → „Sąd Apelacyjny we Wrocławiu"
- `danaco_id` 653952, `III AUa 895/12`, „Sąd Apelacyjny w Białymstoku" → „Sąd Apelacyjny we Wrocławiu"

Część to zapewne poprawa, część to sklejenie dwóch spraw o tej samej sygnaturze i dacie w różnych sądach. Potrzebne pole `sad_konflikt` z obiema nazwami.

**6. 4 023 wiersze dzielą pozycję Portalu z innym wierszem, nie mając `powtorzenie_danaco_id`.** Raport tłumaczy różnicę 380 404 − 359 881 = 20 523 liczbą 17 752 powtórzeń — nie domyka się. Przykład: pid `153500000001006_II_AKa_000128_2018_Uz_2018-09-13_001` niesie `danaco_id` 2983732 (data 2003-07-01, warstwa 3) i 2983730 (data 2018-09-13, warstwa 2), oba bez oznaczenia. Klucz tożsamości `(syg, data, jedn)` nie wyłapuje ich, bo daty się różnią.

**7. METRYKA podaje pod tymi samymi nazwami liczby z dwóch różnych mianowników, bez adnotacji.** `daty.rozstrzygniecie_pewnosc.prawdopodobna` = 1 209, a `produkt.data_prawdopodobna` = 97 593 — pierwsza liczy tylko 436 701 wierszy bazy zastanej, druga wszystkie 533 085. To samo w `sady.zrodlo_przypisania` (375 025 + 46 315 + 690 + 14 671 = 436 701, czyli tabela tłumaczy 422 030 z 516 378 przypiętych sądów — brakuje 94 348 wierszy `tylko-portal`) i w `rocznik_sygnatury_wobec_daty` (podano 4 805 + 1 661 = 6 466; na całym produkcie niemożliwych dat jest **7 034**, bo 568 wierszy `tylko-portal` nie wchodzi do licznika).

**8. Indeks Portalu: 468 062 wiersze, ale 456 265 unikatowych `pid`.** 11 797 wierszy zostało cicho zjedzonych przez `portal[pid] = ...`. Sprawdziłem — wszystkie 11 797 są bajtowo identyczne, więc danych nie ubyło, ale raportowana „część wspólna" (359 881 + 96 384 = 456 265) nie domyka się do deklarowanych 468 062 i nic tego nie wyjaśnia.

**9. Drobne nieścisłości raportu:** rekord ma **41** pól, nie 40. „99,8 % rekordów SA o kodzie nieapelacyjnym należy do sądu apelacyjnego" — z produktu wychodzi 15 276 / 15 425 = **99,03 %**. „Tez 97 566 (54 687 + 43 468)" czyta się jak suma, a nie jest — 2 121 pozycji ma obie tezy. „W 40 835 rekordach pole `sad` zawiera urwany fragment" to liczba fragmentów **udanie odciętych**, nie liczba uszkodzonych pól; uszkodzonych jest więcej i nikt ich nie policzył.

## Co warto sprawdzić, choć nie zaliczam jako wady
Okna `2020-04` (606 pozycji) i `2020-05` (729) mają ok. 26–32 % mediany rocznej 2 311 przy braku takiego zapadnięcia w żadnym innym roku 2012–2026. Prawdopodobnie odpowiada za to zawieszenie rozpraw wiosną 2020 r., ale raport zbadał tylko brakujący plik, nie cienkie pliki, więc pewności nie ma.

Kod kontroli: `/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/kontrola/01-przelicz.py` … `07-ostatnie.py`. Nic nie kasowałem, do katalogów objętych pobieraniem tylko czytałem, `stara-baza/` nietknięta.
