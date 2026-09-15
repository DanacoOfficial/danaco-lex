ZASTRZEŻENIA

## Co sprawdziłem samodzielnie i co się potwierdza

Przeliczyłem materiał od zera, nie z raportu.

| Twierdzenie | Mój pomiar | Zgoda |
|---|---|---|
| rejestr ELI | 164 434 pozycje, DU 97 788 / MP 66 646 | tak |
| DU w mocy | 26 446, w tym normatywnych 22 267 | tak |
| nalegalu ↔ ELI | 20 278 katalogów z `index.md`, w obu 20 278, tylko nalegalu **0**, tylko rejestr 144 156 | tak |
| wiersze produktu | 164 572 (164 434 + 138) | tak |
| wszystkie rozkłady w `METRYKA-akty-tresc.json` | przeliczone wiersz po wierszu — co do jednego | tak |
| ścieżki `najlepszy_tekst` | 45 752 unikalne, **0 nieistniejących** | tak |
| nic nie zgubiono z wyciągu | 42 868 kluczy zużytych + 138 poza rejestrem = 43 006 | tak |
| `brak-pliku` 117 532 | zgodne z indeksem co do aktu (46 900 aktów z plikiem + 2 z tekstem jednolitym z obwieszczenia = 46 902) | tak |
| `brak-postaci-cyfrowej-w-isap` 125 324 | dokładnie tyle pozycji rejestru ma `textHTML` puste | tak |
| `strona-zapory` 14 | 14 plików, każdy 6 164 B i 91 znaków | tak |
| wyciąg | 43 006 plików jednostek, 1 178 080 779 znaków, 982 284 jednostki | tak |
| wyciąg nie sięgnął po eli-U | 35 693 „HTML ELI na dysku" + 5 941 „PDF w buforze", zero U | tak |
| cichych pustek brak | 0 wierszy z pustym powodem, 0 z powodem niepełnym, 0 `nieustalone` bez jawnej przyczyny | tak |
| pominięcie `przepisane/raw/` | słusznie — `raw` to wejście OCR („NF\CZELNIK Pf\ŃSTWF\"), nie przepisanie | tak |

## Ustalenie ciężkie: cała klasa plików-śmieci przeszła bez jednej wady

Miara bełkotu w `wspolne_tresc.py:udzial_belkotu` liczy tylko wyrazy mające **co najmniej dwie litery**. Gdy PDF ma zepsute kodowanie czcionki i `pdftotext` wypluwa same znaki sterujące C0, w tekście nie ma ani jednej litery — `liczone` nie dochodzi do progu `PROG_BELKOTU_MIN_WYRAZOW = 80`, funkcja zwraca `0.0`, i plik wychodzi z oceny jako **czysty**. Diakrytyka też nie zadziała: nie ma czego przekłamać. `pdf-bez-warstwy-tekstowej` nie zadziała: znaków na stronę jest dużo.

Liczby: **236 plików** ma ≥1 000 znaków i <80 wyrazów; **212 z nich zostało wskazanych jako `najlepszy_tekst` aktu**. Przepuściłem je ponownie przez `pdftotext` i policzyłem znaki: **93 akty mają w polu „najlepszy tekst" plik z zerowym udziałem liter polskich** i `"wady": []`.

Przykłady dosłowne:

- `DU/1988/84` → `eli-U/DU/1988/D19880084Lj.pdf`, 6 521 znaków, **4 788 znaków sterujących, 0 liter**, `wady: []`, typ `ujednolicony`
- `DU/1959/436` → `eli-U/DU/1959/D19590436Lj.pdf`, 47 409 znaków, 42 442 sterujące, 2 litery
- `DU/1969/94` → 57 679 znaków, 42 442 sterujące, 17 liter
- `DU/1983/143` → 32 748 znaków, 1 wyraz; pierwsza strona to `^A^B^C^D^E^F^G^C^H`
- `DU/1974/115` — przypadek mieszany: nagłówek Kancelarii Sejmu czytelny, korpus artykułu to `! "  #   $  %  %%`

Wszystkie 93 to akty uchylone, więc szkoda praktyczna jest ograniczona — ale twierdzenie raportu „**zero nieudanych ekstrakcji w korpusie**" jest nieprawdziwe, a liczba „45 610 aktów z czytelną treścią" jest o te 93 zawyżona. Do naprawy: dodać w `ocen_tekst` wadę na udziale liter alfabetu w tekście (np. poniżej 20% → `tekst-bez-liter`), niezależną od progu 80 wyrazów.

## Liczby podane błędnie

1. **Zła populacja przy nalegalu.** Raport: „Z 26 446 obowiązujących pozycji Dz.U. w nalegalu jest 16 269, brakuje 5 998". 16 269 + 5 998 = 22 267 — to populacja **normatywna**, licznik `du_w_mocy_nalegalu` stoi w kodzie pod warunkiem `normatywny`. Dla 26 446 prawdziwy podział to **20 135 / 6 311**.
2. **Powody wskazań.** Raport: „1 242 — wyciąg zbudowano z tekstu ogłoszonego"; w pliku jest **1 196**. Raport: „13 — wyciąg ma złą diakrytykę"; w pliku **14**. (Reszta zgodna: 1 877, 7, 11 812 „krótszy".)
3. **Nagłówek tabeli uszkodzeń brzmi „Plików", a liczby są aktami.** Rozjazd realny: `eli-sejm-pdf:zla-diakrytyka` 2 239 aktów / **2 267 plików**; `wersje-tekstow:zla-diakrytyka` 135 / **165**; `plik-zerowej-dlugosci` 5 / **6**; `wyciag:zla-diakrytyka` 2 277 / **2 281**.
4. **Zastrzeżenie 3 raportu myli korpusy.** „278 plików .doc/.rtf w eli-W i 111 w eli-T" — w eli-T leży **278 plików `.doc`** (167 z PDF-em w środku + 111 z Wordem), w eli-W nie ma ani jednego `.doc`: jest 566 `.docx` i 261 `.rtf`.

## Wady z fałszywym trafieniem

`akt:tekst-jednolity-nieobecny-na-dysku` (3 219 pozycji) sprawdza w `03-akty-tresc.py` tylko obecność postaci `U` i tekstu jednolitego z cudzego obwieszczenia — nie sprawdza, czy akt ma **własny plik `T`**. Skutek: **13 aktów oznaczonych „tekst jednolity ogłoszono, a na dysku go nie ma", które mają tekst jednolity na dysku i dostały go jako najlepszy tekst**: `DU/1999/31`, `DU/1999/756`, `DU/1999/1241`, `DU/1999/290`, `DU/1999/779`, `DU/2020/570`, `DU/1989/12`, `DU/1989/21`, `DU/1989/22` i dalsze. Warunek trzeba rozszerzyć o `"T" not in postacie_na_dysku`.

## Niespójność schematu produktu

138 wierszy spoza rejestru ELI ma **18 pól zamiast 20** — brak `kopii_w_wyciagu` i `publikator` (`03-akty-tresc.py`, gałąź „poza rejestrem"). Konsument liczący `d["publikator"]` wywróci się na nich.

Z tych 138 **109 ma `tytul: null`** (np. `Konst._RP`, `ROZPORZADZENIE-MINISTRA-OBRONY-NARODOWEJ-W-SPRAWIE-NADZORU-NAD-PRACAMI-GEODEZYJNYMI...`). Powód mówi tylko o braku ELI, nie o braku tytułu. Sprawdziłem: `akty.0001.jsonl.zst` i `akty_bez_rejestru.0001.jsonl.zst` faktycznie nie mają dla nich nazw — ale nazwa stoi czytelnie w samym skrócie i dało się ją odtworzyć zamiast zostawiać pustkę.

## Drobne, do odnotowania

- 5 055 pozycji ma w `eli-sejm-pdf` plik metryki bez pobranego PDF (22 649 metryk, 17 594 PDF-ów). Trafiają do wspólnego worka `akt:brak-pliku-tresci` bez odróżnienia „pozycja znana buforowi, plik niepobrany" od „nic o niej nie wiadomo".
- Próg 25 stron na PDF (zastrzeżenie 2 raportu) dotyka też wyboru wewnątrz klasy: `_najlepszy_z_klasy` rozstrzyga remis większą liczbą znaków, a dla dwóch PDF-ów porównuje ucięte próbki, nie objętości.

## Werdykt

Szkielet roboty jest rzetelny — złączenie, kompletność, brak zgubionych rekordów i brak cichych pustek potwierdzam pomiarem. Ale raport zawyża jakość materiału o 93 akty z plikiem-śmieciem uznanym za najlepszy tekst, myli populację odniesienia przy nalegalu, podaje dwie liczby wskazań niezgodne z własnym plikiem i wypuszcza produkt o dwóch różnych schematach wiersza.
