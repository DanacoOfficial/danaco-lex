Gotowe. Raport końcowy.

## Co zrobione

Kod w `/danaco/projekty/danaco-lex/weryfikacja/akty-tresc/` (własny podkatalog, bo w `weryfikacja/akty/` pracował równolegle inny agent — nie dotykałem):
- `wspolne_tresc.py` — reguły oceny tekstu wspólne dla plików źródłowych i wyciągu
- `01-indeks-plikow.py` — skan 181 316 plików z 8 korpusów → `wynik/indeks-plikow.jsonl` (122 667 wierszy treściowych), 133 s na 6 procesach
- `01b-konwersja-ole.py` — LibreOffice dla plików biurowych, 1 049 plików odzyskanych
- `02-jakosc-wyciagu.py` — te same miary na 43 006 plikach jednostek wyciągu (1,178 mld znaków), 67 s
- `03-akty-tresc.py` — złączenie i rozstrzygnięcie

Produkt: `/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/akty-tresc.jsonl` (164 572 wiersze, 158,7 MB) + `METRYKA-akty-tresc.json`.

## Zadanie 1 — nalegalu a ELI

Rozpakowane już było. 20 278 aktów (`index.md`), wszystkie Dz.U. **W obu zbiorach: 20 278. Tylko w nalegalu: 0. Tylko w rejestrze ELI: 144 156.** Nalegalu to podzbiór ISAP, nie dokłada ani jednego aktu — dokłada czystą postać Markdown dla aktów, które już mamy. Z 26 446 obowiązujących pozycji Dz.U. w nalegalu jest 16 269, brakuje 5 998.

Aktów z czytelną treścią w całym materiale: **45 610** ze 164 434 pozycji ELI.

## Zadanie 2 — uszkodzenia

| Wada | Plików |
|---|---:|
| `zalaczniki-tylko-w-oryginale` (HTML ma korpus, załączniki jako odsyłacz do obrazu) | 6 784 |
| `zla-diakrytyka` Univers-PL/CP1250 w eli-sejm-pdf | 2 239 |
| `zaslepka-patrz-oryginal` (HTML bez treści) | 1 383 |
| `zaslepka-html` (<3 000 B lub <400 znaków) | 793 |
| `tresc-szczatkowa` HTML | 436 |
| `plik-jest-pdf-mimo-rozszerzenia` (eli-T, `.doc` z PDF w środku) | 167 |
| `zla-diakrytyka` w wersje-tekstow | 135 |
| `plik-nie-jest-pdf-mimo-rozszerzenia` (eli-T, `.pdf` z dokumentem Worda OLE) | 111 |
| `belkot-ocr` | 34 + 24 (wyciąg) + 10 (nalegalu) + 1 |
| `strona-zapory` ("support ID", 6 164 B, 91 znaków, identyczne) | 14 |
| `pdf-bez-warstwy-tekstowej` | 25 |
| `plik-zerowej-dlugosci` | 5 |

Dwa rozminięcia rozszerzenia z zawartością (278 plików) unieważniały wcześniej całą ekstrakcję — po rozpoznaniu po sygnaturze pliku i konwersji LibreOffice zero nieudanych ekstrakcji w korpusie.

W wyciągu: **2 277 aktów ze złą diakrytyką**, 1 696 ze szczątkową treścią, 24 z bełkotem.

Na poziomie aktu: 117 532 pozycje bez żadnego pliku treści (66 291 Monitor Polski, 51 243 Dz.U. — dla większości ISAP ma tylko obraz ogłoszenia), 125 324 pozycje bez postaci cyfrowej w ISAP, **3 219 aktów, których tekst jednolity ogłoszono, a na dysku go nie ma**.

## Zadanie 3 — najlepszy tekst i stan bieżący

Pierwszeństwo: klasa bieżąca (ujednolicony ELI → tekst jednolity z obwieszczenia → własny T → archiwum) przed klasą ogłoszoną (przepisany ręcznie → HTML → nalegalu → PDF → docx). Czystość rozstrzyga tylko wewnątrz klasy — tekst ujednolicony z przekłamaną diakrytyką bije czysty tekst sprzed stu nowelizacji.

Dla 26 446 obowiązujących pozycji Dz.U.:

| Najlepszy tekst | Aktów |
|---|---:|
| ogłoszony HTML | 11 643 |
| tekst jednolity ogłoszony | 5 231 |
| ogłoszony PDF | 3 238 |
| ogłoszony Markdown (nalegalu) | 2 110 |
| brak pliku | 2 008 |
| ujednolicony | 1 738 |
| przepisany ręcznie | 418 |
| pozostałe | 60 |

Stan bieżący: **tak 21 428, nie 4 779, nieustalone 239**. Dla aktów nieobowiązujących pole ma wartość `nieustalone` z jawnym powodem, że stan bieżący nie ma zastosowania — nie cicha pustka.

## Zadanie 4 — wskazania do ponownego wczytania

**14 906 w całym rejestrze, 8 489 wśród obowiązujących Dz.U.** Nic nie nadpisane. Powody:
- 1 877 — akt w mocy z czytelnym tekstem na dysku, a w wyciągu go nie ma
- 1 242 — wyciąg zbudowano z tekstu ogłoszonego, a na dysku leży tekst odpowiadający stanowi bieżącemu (wyciąg nie sięgnął po ani jeden plik `eli-U`; źródłem było 35 693 × HTML ELI i 5 941 × PDF z bufora)
- 13 — wyciąg ma złą diakrytykę, źródło jej nie ma
- 7 — treść w wyciągu to bełkot
- reszta — wyciąg istotnie krótszy niż źródło

## Nierozstrzygnięte i dlaczego

1. **Populacja odniesienia nie zgadza się z pomiarem zastanym.** Podano 27 329 obowiązujących aktów normatywnych Dz.U.; z rejestru odtwarzam 26 446 (Dz.U. + status obowiązujący/objęty t.j./posiada t.j.) albo 22 267 po odsianiu typów nienormatywnych. Nie udało mi się odgadnąć filtra dającego 27 329, więc podałem własny jawnie zamiast dopasowywać liczby.
2. **`znakow_zrodla` dla postaci PDF to próbka 25 stron**, nie pełna objętość — porównanie „wyciąg krótszy od źródła" stosuję dlatego wyłącznie do HTML, Markdown i tekstów przepisanych. Dla aktów, gdzie najlepszy tekst to PDF, kompletność wyciągu pozostaje niezmierzona.
3. **278 plików `.doc`/`.rtf` w eli-W i 111 w eli-T** przeszło przez LibreOffice, ale wierności konwersji nie weryfikowałem porównaniem z oryginałem.
4. **6 784 aktów z załącznikami tylko w obrazie oryginału** — tekst ustawy jest kompletny, tabele i wzory formularzy nie. Nie rozstrzygam, czy dla tych aktów lepszy byłby nalegalu (budowany z PDF), bo jego kolejność akapitów bywa przestawiona; wymaga oględzin Operatora.
5. **Monitor Polski jest praktycznie bez treści** — 66 291 z 66 646 pozycji nie ma żadnego pliku. Nie ma dla niego odpowiednika korpusów `eli-sejm-html`/`eli-sejm-pdf`.

Pliki pośrednie zostawiam: `weryfikacja/akty-tresc/wynik/indeks-plikow.jsonl` (50 MB, wiersz na plik z miarami), `jakosc-wyciagu.jsonl` (9,9 MB), `konwersja-biurowa/` (71 MB, w tym 3,9 MB profili LibreOffice do skasowania decyzją Operatora).
