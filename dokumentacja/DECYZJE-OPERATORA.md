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
