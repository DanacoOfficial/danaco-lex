# Rejestr luk bazy `lex`

Pomiar: **2026-09-15T17:11:43+00:00** · pozycji: **28** · otwartych: **13**

Rejestr powstaje z `kontrola/rejestr_luk.py`. Każda pozycja ma zapytanie
mierzące, wartość graniczną i wagę. Pozycje bez granicy są mierzone
informacyjnie — ich domknięcie wymaga decyzji o zakresie, nie samej naprawy.

| Waga | Obszar | Luka | Zmierzone | Granica | Stan |
| --- | --- | --- | ---: | ---: | --- |
| krytyczna | adresowanie | Akty samoistne po przepięciu UPOL bez skrótu i bez nazwy potocznej — nie ma czym rozwiązać adresu | 0 | 0 | domkniete |
| krytyczna | orzeczenia-po-normie | Tezy z normą, dla których nie ma jeszcze rozbioru w `norma_tezy` | 0 | 0 | domkniete |
| krytyczna | tresc-aktow | Akty obowiązujące z tekstem, typu mającego jednostki redakcyjne (rozporządzenie, ustawa, dekret, zarządzenie, uchwała), bez rozbioru | 11697 | 0 | otwarte |
| krytyczna | tresc-orzeczen | Orzeczenia bez treści w bazie — wyszukiwarka nie sięga do uzasadnienia | 2871304 | 0 | otwarte |
| krytyczna | tresc-orzeczen | Orzeczenia bez treści, które mają sygnaturę i datę — dopasowalne do plików źródłowych (pomiar: kontrola/pokrycie_tresci_orzeczen.py) | 2855295 | 0 | otwarte |
| krytyczna | wektory | Orzeczenia poza wyszukiwaniem po znaczeniu — różnica wobec liczby punktów w kolekcji pod aliasem `orzeczenia` | 2767059 | 0 | otwarte |
| krytyczna | wektory | Tezy poza wyszukiwaniem po znaczeniu — różnica wobec liczby punktów w kolekcji pod aliasem `tezy` | 894268 | 0 | otwarte |
| wysoka | adresowanie | Skróty w postaci roboczej (wersaliki z łącznikami) zamiast zapisu prawniczego | 0 | 0 | domkniete |
| wysoka | metadane-orzeczen | Orzeczenia bez znormalizowanej sygnatury — niedostępne dla toru sygnaturowego | 651 | 0 | otwarte |
| wysoka | orzeczenia-po-normie | Rozebrane normy tezy bez ani jednego przypięcia do jednostki | 7965 | — | w-toku |
| wysoka | orzeczenia-po-normie | Przypięcia normy bez rozwiązanej jednostki w składzie aktów | 0 | — | w-toku |
| wysoka | tresc-aktow | Akty obowiązujące bez rozbioru na jednostki — niedostępne dla toru adresowego | 49244 | — | w-toku |
| wysoka | tresc-aktow | Akty obowiązujące bez pobranego tekstu źródłowego | 25312 | 0 | otwarte |
| wysoka | tresc-aktow | Akty obowiązujące i nienowelizowane, przy których rejestr ELI ma postać tekstową, a tekstu nie wczytano — zaległość, nie granica źródła | 12499 | 0 | otwarte |
| wysoka | tresc-aktow | Poziom ustępu nieobecny w hierarchii jednostek | 106578 | — | w-toku |
| wysoka | tresc-aktow | Jednostki bez ani jednego brzmienia | 73 | 0 | otwarte |
| wysoka | tresc-orzeczen | Orzeczenia oznaczone jako `tresc-jeszcze-niepobrana` — w większości zaległość wczytania, nie pobrania (pliki: TSUE 14 094/14 094, ETPCz 6 217/9 576; razem 20 311 z 23 670 leży w `zrodla/`) | 23670 | 0 | otwarte |
| wysoka | wektory | Jednostki w mocy i nieuchylone bez wektora — różnica wobec liczby punktów w kolekcji pod aliasem `przepisy` | 362731 | 0 | otwarte |
| srednia | metadane-orzeczen | Orzeczenia bez daty orzeczenia | 15358 | — | w-toku |
| srednia | metadane-orzeczen | Orzeczenia bez sądu dopasowanego do rejestru | 506506 | — | w-toku |
| srednia | tresc-aktow | Akty obowiązujące i nowelizowane, przy których rejestr ma wyłącznie postać `H` — brzmienie sprzed nowelizacji, którego wziąć nie wolno | 2489 | — | w-toku |
| srednia | tresc-aktow | Akty obowiązujące, przy których rejestr zna wyłącznie postać obrazową — tekst wymaga OCR-u, nie pobrania | 10384 | — | w-toku |
| srednia | tresc-aktow | Wyroki Trybunału Konstytucyjnego stojące w `akty.akt` — wada modelu, nie zaległość rozbioru | 1865 | — | w-toku |
| srednia | tresc-aktow | Akty oznaczone wadą tekstu, które dziś nie mają w bazie żadnego tekstu | 90 | 0 | otwarte |
| niska | metadane-orzeczen | Orzeczenia bez przypisanej gałęzi prawa | 381782 | — | w-toku |
| niska | tresc-aktow | Akty obowiązujące z tekstem, których typ jednostek redakcyjnych nie ma (postanowienie, obwieszczenie, komunikat, ogłoszenie) — nie ma czego rozbierać | 30611 | — | w-toku |
| niska | tresc-aktow | Akty niosące wadę `najlepszy-tekst:*` mimo dobrego tekstu w bazie — ślad po dawnym wyborze postaci, do sprzątnięcia | 897 | — | w-toku |
| niska | wektory | Punkty w kolekcjach testowych Qdranta (`lex_przepisy_rozczl`, `lex_przepisy_trzy`) — do skasowania po decyzji o postaci wektora | 180086 | 0 | otwarte |

Danaco Core CRS v1.1.0 / © Danaco Holding Group