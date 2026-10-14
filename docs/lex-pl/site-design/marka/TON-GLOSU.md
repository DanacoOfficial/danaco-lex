# Danaco LEX — ton głosu i katalog komunikatów

| | |
|---|---|
| **Dokument** | DL-TG-01 |
| **Status** | wiążący dla wszystkich tekstów interfejsu i materiałów |
| **Wersja** | 1.0.0 · 2026-09-03 |
| **Dokument nadrzędny** | `ksiega.html`, rozdz. 10.2 |
| **Powiązane** | `../design/DESIGN-VIEW.md`, rozdz. 11 (granice systemu) |

## 1. Trzy reguły twarde

**[NIENEGOCJOWALNE]**

1. Nigdy nie obiecywać wyniku sprawy.
2. Zawsze podawać podstawę.
3. Nigdy nie nazywać odpowiedzi „poradą prawną".

## 2. Rejestr

Marka siostrzana mówi do osoby w kłopocie: krótko, uspokajająco, z terminem.
Danaco LEX mówi do osoby szukającej tekstu: **rzeczowo, bez obietnic, z zaznaczeniem granicy**.

| Cecha | Tak | Nie |
|---|---|---|
| Osoba | bezosobowo albo „system" | „my", „nasz zespół prawników" |
| Czas | teraźniejszy, dokonany dla stanu | tryb przypuszczający |
| Ocena | brak | „prosty przypadek", „oczywiste naruszenie" |
| Zachęta | wskazanie następnego kroku | wezwanie do działania w sprawie |

## 3. Sformułowania zabronione

**[NIENEGOCJOWALNE]** W żadnym tekście produktu ani materiale nie występują:

`porada prawna` · `doradzamy` · `masz szansę` · `wygrasz` · `na pewno` · `gwarantujemy`
· `to oznacza, że w Twojej sprawie` · `powinieneś złożyć` · `nie musisz płacić`
· `sprawa jest prosta` · `sąd na pewno uzna`

Powód: każde z nich stwierdza coś o sprawie użytkownika, której system nie zna.

## 4. Słownik pojęć

**[REGUŁA]** Jedno pojęcie — jedno słowo, w całym produkcie i we wszystkich materiałach.

| Pojęcie | Forma obowiązująca | Formy odrzucone |
|---|---|---|
| Fragment aktu z własnym adresem | **jednostka redakcyjna** | paragraf, ustęp (jako nazwa ogólna), fragment |
| Odsyłacz do jednostki w odpowiedzi | **kotwica** | przypis, odnośnik, cytat |
| Karta powołanego źródła | **źródło** | referencja, dowód |
| Znacznik obowiązywania | **stan prawny** | status, aktualność |
| Brzmienie z danego okresu | **wersja** | edycja, rewizja |
| Dzień, na który liczony jest stan | **data odniesienia** | data graniczna, punkt w czasie |
| Zbiór zapisanych pozycji | **zbiór** | schowek, ulubione, koszyk |
| Zestaw przeszukiwanych aktów | **zakres** | filtr, kategoria |
| Odpowiedź złożona ze źródeł | **odpowiedź** | wynik AI, generacja, podsumowanie |
| Serwis | **serwis**, **baza** | platforma, aplikacja, narzędzie AI |

## 5. Katalog komunikatów

Czterdzieści komunikatów systemu. Wariant skrócony służy urządzeniom mobilnym
i miejscom o ograniczonej szerokości.

### 5.1 Wyszukiwanie i odpowiedź

| Nr | Sytuacja | Treść | Skrócony |
|---|---|---|---|
| 01 | Odpowiedź złożona | Odpowiedź złożono wyłącznie z powołanych niżej jednostek redakcyjnych. | Złożono ze źródeł poniżej. |
| 02 | Brak podstawy | Nie znaleziono przepisu w wybranym zakresie. Treść generowana bez kotwic nie pojawia się. | Brak podstawy w tym zakresie. |
| 03 | Wykaz sprawdzonego | sprawdzono: {zakres} · stan na {data} | {zakres} · {data} |
| 04 | Brak trafień dosłownych | Brak trafień dla tego zapisu. Spróbuj nazwy instytucji prawnej zamiast opisu sytuacji. | Brak trafień. Spróbuj nazwy instytucji. |
| 05 | Rozpoznano sygnaturę | Rozpoznano sygnaturę orzeczenia. | sygnatura |
| 06 | Rozpoznano jednostkę | Rozpoznano oznaczenie jednostki redakcyjnej. | jednostka |
| 07 | Rozpoznano pozycję dziennika | Rozpoznano pozycję dziennika urzędowego. | pozycja dziennika |
| 08 | Pytanie w języku naturalnym | Pytanie w języku naturalnym. | pytanie |
| 09 | Wyszukiwanie w toku | Przeszukiwanie zbioru… | — |
| 10 | Długie wyszukiwanie | Przeszukiwanie trwa dłużej niż zwykle. Wynik pojawi się tutaj. | Trwa dłużej niż zwykle. |
| 11 | Metryka zapytania | przeszukano {liczba} jednostek redakcyjnych · {czas} | {liczba} jednostek · {czas} |
| 12 | Pokrycie | {n} z {n} twierdzeń zakotwiczone | {n}/{n} zakotwiczone |
| 13 | Propozycja rozszerzenia | Rozszerz zakres o orzecznictwo, aby zobaczyć wykładnię przepisu. | Rozszerz o orzecznictwo |
| 14 | Propozycja zmiany daty | Zmień datę odniesienia, jeżeli interesuje Cię stan z innego dnia. | Zmień datę |

### 5.2 Stan prawny i wersje

| Nr | Sytuacja | Treść | Skrócony |
|---|---|---|---|
| 15 | Obowiązujący | obowiązujący · od {data} | obowiązujący |
| 16 | Uchylony | uchylony · {data} | uchylony |
| 17 | Wejdzie w życie | wejdzie w życie · {data} | wejdzie w życie |
| 18 | Wersja archiwalna | wersja archiwalna · {od} – {do} | archiwalna |
| 19 | Ostrzeżenie o trybie historycznym | Oglądasz stan prawny na {data}. Nie jest to stan obowiązujący. | Stan na {data} |
| 20 | Uchylenie w treści | Ten przepis został uchylony {data}. Pokazujemy wersję archiwalną. | Uchylony {data}. |
| 21 | Wejście w życie w przyszłości | Ten przepis wejdzie w życie {data}. Nie stosuje się go dzisiaj. | Wejdzie w życie {data}. |
| 22 | Liczba różnic | {liczba} różnic między wersjami | {liczba} różnic |
| 23 | Brak zmian | Brzmienie nie zmieniło się od {data}. | Bez zmian od {data}. |
| 24 | Ostatnia zmiana | Ostatnia zmiana brzmienia: nowelizacja z {data} ({pozycja}). | Zmiana: {data} |

### 5.3 Zbiór, cytowanie, eksport

| Nr | Sytuacja | Treść | Skrócony |
|---|---|---|---|
| 25 | Zbiór pusty | Zapisz przepis lub orzeczenie, aby wrócić do niego później. | Zbiór bez pozycji. |
| 26 | Zapisano | Zapisano w zbiorze. | Zapisano. |
| 27 | Usunięto ze zbioru | Usunięto ze zbioru. | Usunięto. |
| 28 | Skopiowano cytat | Skopiowano cytat z metryką stanu prawnego. | Skopiowano. |
| 29 | Adres trwały | Adres prowadzi do tej wersji jednostki, nie do wersji bieżącej. | Adres wersji. |
| 30 | Eksport PDF | Plik zawiera metrykę: datę pobrania, stan prawny i adres wersji. | PDF z metryką |
| 31 | Eksport zestawienia | Zestawienie zawiera {liczba} pozycji w wybranym zakresie. | {liczba} pozycji |

### 5.4 Zgłoszenia i błędy

| Nr | Sytuacja | Treść | Skrócony |
|---|---|---|---|
| 32 | Zaproszenie do zgłoszenia | Widzisz niezgodność z tekstem urzędowym? Zgłoś ją — poprawiamy w kolejce redakcyjnej. | Zgłoś błąd w treści |
| 33 | Zgłoszenie przyjęte | Zgłoszenie przyjęte. Dołączyliśmy adres tej wersji jednostki. | Przyjęto zgłoszenie. |
| 34 | Licznik zgłoszeń | Obsłużono {liczba} zgłoszeń · średni czas reakcji {czas} | {liczba} zgłoszeń |
| 35 | Błąd pobrania treści | Nie udało się pobrać treści aktu. Spróbuj ponownie za chwilę; jeżeli błąd się powtórzy, napisz na support@danaco-group.pl. | Nie udało się pobrać treści. |
| 36 | Błąd wyszukiwania | Wyszukiwanie nie doszło do skutku. Zapytanie i filtry są zachowane — spróbuj ponownie. | Spróbuj ponownie. |
| 37 | Akt w trakcie aktualizacji | Akt jest w trakcie aktualizacji. Wróć za kilka minut. | W trakcie aktualizacji. |
| 38 | Błąd pola | {opis niezgodności}. {co wpisać zamiast}. | — |

### 5.5 Granice systemu

| Nr | Sytuacja | Treść | Skrócony |
|---|---|---|---|
| 39 | Zastrzeżenie kontekstowe | Serwis nie ocenia Twojej sprawy i nie udziela porady prawnej. Przed użyciem sprawdź treść źródeł. | Nie jest to porada prawna. |
| 40 | Zastrzeżenie w stopce | Danaco LEX udostępnia teksty aktów prawnych i orzeczeń oraz odpowiedzi składane na ich podstawie. Serwis nie świadczy pomocy prawnej i nie udziela porad prawnych w rozumieniu przepisów o zawodach prawniczych. | — |

## 6. Wzorce składni komunikatu

**[REGUŁA]** Komunikat błędu ma dwie części: **co się stało** i **co zrobić**.
Komunikat pustego stanu ma dwie części: **czego brakuje** i **jedno działanie**.
Komunikat braku podstawy ma trzy: **czego nie zrobiono**, **co sprawdzono**, **dwie drogi wyjścia**.

**[REGUŁA]** Żaden komunikat nie kończy się przeprosinami ani wykrzyknikiem.

## 7. Lista kontrolna tekstu

1. Żadne z jedenastu sformułowań zabronionych nie występuje.
2. Pojęcia zgodne ze słownikiem z rozdz. 4.
3. Komunikat błędu wskazuje następny krok.
4. Twierdzenie o treści prawa ma podstawę albo nie zostaje wypowiedziane.
5. Odpowiedź nie jest nazwana poradą.
6. Wariant skrócony istnieje wszędzie, gdzie tekst wchodzi na urządzenie mobilne.
