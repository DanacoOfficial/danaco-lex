# Rejestr luk bazy `lex`

Pomiar: **2026-09-15T15:13:37+00:00** · pozycji: **22** · otwartych: **12**

Rejestr powstaje z `kontrola/rejestr_luk.py`. Każda pozycja ma zapytanie
mierzące, wartość graniczną i wagę. Pozycje bez granicy są mierzone
informacyjnie — ich domknięcie wymaga decyzji o zakresie, nie samej naprawy.

| Waga | Obszar | Luka | Zmierzone | Granica | Stan |
| --- | --- | --- | ---: | ---: | --- |
| krytyczna | adresowanie | Akty samoistne po przepięciu UPOL bez skrótu i bez nazwy potocznej — nie ma czym rozwiązać adresu | 0 | 0 | domkniete |
| krytyczna | orzeczenia-po-normie | Tezy z normą, dla których nie ma jeszcze rozbioru w `norma_tezy` | 112435 | 0 | otwarte |
| krytyczna | tresc-aktow | Akty obowiązujące z pobranym tekstem, których nie rozebrano na jednostki | 43120 | 0 | otwarte |
| krytyczna | tresc-orzeczen | Orzeczenia bez treści w bazie — wyszukiwarka nie sięga do uzasadnienia | 2871304 | 0 | otwarte |
| krytyczna | tresc-orzeczen | Orzeczenia bez treści, które mają sygnaturę i datę — dopasowalne do plików źródłowych (pomiar: kontrola/pokrycie_tresci_orzeczen.py) | 2855295 | 0 | otwarte |
| krytyczna | wektory | Orzeczenia poza wyszukiwaniem po znaczeniu — kolekcji `lex_orzeczenia` nie ma | 2871304 | 0 | otwarte |
| krytyczna | wektory | Tezy poza wyszukiwaniem po znaczeniu — kolekcji `lex_tezy` nie ma | 908464 | 0 | otwarte |
| wysoka | adresowanie | Skróty w postaci roboczej (wersaliki z łącznikami) zamiast zapisu prawniczego | 0 | 0 | domkniete |
| wysoka | metadane-orzeczen | Orzeczenia bez znormalizowanej sygnatury — niedostępne dla toru sygnaturowego | 651 | 0 | otwarte |
| wysoka | orzeczenia-po-normie | Rozebrane normy tezy bez ani jednego przypięcia do jednostki | 448 | — | w-toku |
| wysoka | orzeczenia-po-normie | Przypięcia normy bez rozwiązanej jednostki w składzie aktów | 0 | — | w-toku |
| wysoka | tresc-aktow | Akty obowiązujące bez rozbioru na jednostki — niedostępne dla toru adresowego | 50056 | — | w-toku |
| wysoka | tresc-aktow | Akty obowiązujące bez pobranego tekstu źródłowego | 25312 | 0 | otwarte |
| wysoka | tresc-aktow | Poziom ustępu nieobecny w hierarchii jednostek | 106578 | — | w-toku |
| wysoka | tresc-aktow | Jednostki bez ani jednego brzmienia | 73 | 0 | otwarte |
| wysoka | tresc-orzeczen | Orzeczenia, których treść jest u źródła, ale nie została pobrana | 23670 | 0 | otwarte |
| wysoka | wektory | Jednostki bez wektora — kolekcja `lex_przepisy` ma 90 043 punkty | 550278 | 0 | otwarte |
| srednia | metadane-orzeczen | Orzeczenia bez daty orzeczenia | 15358 | — | w-toku |
| srednia | metadane-orzeczen | Orzeczenia bez sądu dopasowanego do rejestru | 506506 | — | w-toku |
| srednia | tresc-aktow | Akty z tekstem oznaczonym jako wadliwy (zaślepka, bełkot OCR, zła diakrytyka) | 987 | 0 | otwarte |
| niska | metadane-orzeczen | Orzeczenia bez przypisanej gałęzi prawa | 381782 | — | w-toku |
| niska | wektory | Kolekcje testowe Qdrant pozostawione po pomiarach — do skasowania po decyzji | — | 0 | poza-baza |

Danaco Core CRS v1.1.0 / © Danaco Holding Group