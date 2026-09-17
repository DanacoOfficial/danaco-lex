# Stan źródeł aktów prawnych — 16.09.2026, godz. 23:25

## Zasób

| zbiór | aktów w bazie |
|---|---:|
| Prawo miejscowe | 1 647 246 |
| Dziennik Ustaw i Monitor Polski | 164 434 |
| Prawo Unii Europejskiej | 108 209 |
| Dzienniki resortowe | 28 409 |
| Samorządy zawodowe | 10 569 |
| **Razem** | **1 958 867** |

Poza tym interpretacje podatkowe — 29 176. W składzie 1 959 564 pliki tekstowe.

## Wieczór 16.09 — co domknięto

| praca | wynik |
|---|---|
| Zgodność skład ↔ baza | 88,0 % → **98,0 %** (rozjazd treści 12 822 → 747) |
| Tekst ogłoszony pod wydaniem scalonym | 5 469 z 5 520 dociągniętych |
| Rozcięcie stron dziennika (Dz.U., M.P.) | 5 780 aktów |
| Przycięcie stron (prawo miejscowe) | 618 aktów |
| Segmentacja aktów rozciętych | 855 aktów, 2 200 jednostek, zgodność 0,9988 |
| Załączniki dołożone | 1 816 aktów, +58,3 mln znaków |
| Oś czasu brzmień | fałszywe „obowiązuje dziś" 1 258 820 → 39 744 |
| Stan prawny prawa miejscowego | „nieustalony" 1 401 685 → **702 175** |
| Kolejka terytorialna | 218 082 → **48 277** |
| Samorządy zawodowe | z trzech na dziewięć publikujących |
| Prawo UE, sektory 4 i E | 2 763 akty |

## Cztery zasady wyniesione z tego dnia

Wszystkie w `dokumentacja/ZASADA-ZRODEL.md`:

1. **Cisza nie jest dowodem powodzenia.** Sprawdzianem jest zestawienie trzech
   liczb: deklarowane u wydawcy, pliki w składzie, wiersze w bazie.
2. **Dowód poprawki liczy się na materiale, który poprawka rusza**, nie na całej
   populacji. Zmiana o precyzji łącznej 0,978 psuła co drugi akt, który wnosiła.
3. **Regułę bez dobrej miary własnej mierzy się regułą już dowiedzioną.**
   Miara własna dawała 0,9947 dla reguły mylącej co piąty podział.
4. **Sprawdzian wbudowany w kod bije próbkę z prawdą.** Warunek liczony na każdym
   akcie („część musi zaczynać się od własnego znacznika", „przedmiot musi zostać
   w zachowanej części") uratował tego dnia trzy biegi, które ocena precyzji
   przepuściła.

## Nazwa powodu bywa węższa niż rzeczywistość

Trzykrotnie tego dnia grupa odrzutu nie była tym, czym się nazywała:

- „brak `Poz.` w tekście" — 58 % członków ma paginę, tylko małymi literami albo
  z zerem zamiast O;
- „tabela wzięta za treść przepisu" — chodziło o żywą paginę po OCR, nie o tabelę;
- „brak nazwy organu" — 62,8 % to kotwica bloku tytułowego trafiająca w podstawę
  prawną (`Dz. U. z 2001 r. Nr 142, poz. 1591`), nie brak nazwy.

Wniosek: **powód w kolejce jest hipotezą, nie rozpoznaniem.** Zanim się go użyje
jako przesłanki, trzeba go zmierzyć.

## Domknięte

| zbiór | aktów w bazie | uwaga |
|---|---:|---|
| Dziennik Ustaw i Monitor Polski | 164 434 | wszystkie z treścią; 149 bez tekstu u wydawcy |
| Prawo miejscowe | ok. 1 636 000 | piętnaście województw w całości; mazowieckie dochodzi paczkami |
| Prawo Unii Europejskiej | 105 446 | = 112 742 CELEX minus 7 296 bez treści po polsku |
| Dzienniki resortowe | 28 409 | 41 publikatorów |
| Samorządy zawodowe | 7 949 | NRA 48, NIL 7 724, NIA 177 |
| Interpretacje podatkowe | 29 176 | |

Skład jest wyłącznie tekstowy (`.txt`) plus dwa rejestry: `POCHODZENIE.tsv`
(skąd wzięto każdy plik) i `KWARANTANNA.tsv` (czego nie wpuszczono i dlaczego).

## Sprzątanie PDF-ów — wykonane

- usunięte PDF-y aktów prawnych, których tekst stoi w składzie: **26 630**
  (19 363 + 6 720 samorządów + 547 z trzeciej tury)
- zostaje **1 125** PDF-ów bez potwierdzonego tekstu — materiał do OCR-u, nie śmieć
- orzecznictwo (`zrodla/03-orzecznictwo`, 27 tys. PDF-ów) **poza zakresem** tej pracy
- kasowanie szło przez kosz, z dziennikiem każdej pary PDF → tekst

## PDF-y bez tekstu — domknięte pomiarem

597 PDF-ów, które nie miały odpowiednika tekstowego w składzie, przepuszczono
przez wyciąg tekstu i OCR. Wynik:

| rozstrzygnięcie | plików |
|---|---:|
| OCR daje poniżej 200 znaków niebiałych — treść jest obrazem (mapa, załącznik graficzny) | 420 |
| tekst nie dłuższy niż ten, który już stoi w składzie | 175 |
| nazwa nierozpoznana (załącznik, część pliku) | 2 |
| **zapisanych do składu** | **0** |

Czyli w tych plikach nie ma już nic do odzyskania. Zostają na dysku jako jedyne
egzemplarze obrazu — gdyby kiedyś pojawił się lepszy silnik OCR.

## Niedostępne u wydawcy — zamknięte z przyczyną

| publikator | przyczyna |
|---|---|
| NBP | ochrona Incapsula, blokada po reputacji adresu; prawdziwy Chrome dostaje tę samą stronę blokady |
| ULC | krawędź Akamai; IPv6 nie odpowiada, IPv4 przeterminowuje się |
| MGMiŻŚ | resort zniesiony, domena wygaszona (NXDOMAIN) |
| GIOŚ | nie prowadzi dziennika urzędowego |

Pozycje prawa miejscowego niewydane przez serwisy: **370**, każda ze zmierzoną
przyczyną (225 — sama koperta podpisu bez pliku, 116 — załącznik graficzny bez
tekstu, 29 — żadna z trzech dróg nic nie oddaje).

## Biegi w toku

| bieg | plik dziennika |
|---|---|
| pętla ładowania i cięcia prawa miejscowego | `dzienniki/petla-ladowanie.log`, `dzienniki/petla-ciecie.log` |
| kolejka ręczna — obszar `terytorium` (218 tys.) | bieg agentowy |
| kolejka ręczna — obszar `tekst` (55 tys. otwartych) | bieg agentowy |
| rozbiór aktów centralnych — grupa `§` (59 tys.) | bieg agentowy |
| audyt źródeł, podział, wersjonowanie | orkiestracja, 11 agentów |

## Zostaje i nie jest wadą

- **26 134 akty centralne bez podziału redakcyjnego** — jednostronicowe
  postanowienia o odznaczeniach, obwieszczenia, komunikaty. Nie mają czego ciąć.
- **243 556 aktów miejscowych** oznaczonych „bez podziału z natury materiału" —
  rozstrzygnięte pomiarem, m.in. uchwały kolegiów RIO.
- **ok. 160 tys. pozycji kolejki** z nazwami organów i gmin w brzmieniu z dnia
  ogłoszenia aktu; gmina dziś nieistniejąca to stan faktyczny, nie błąd.

## Pięć dróg sprawdzonych i odrzuconych pomiarem

Opisane w `dokumentacja/WADA-ZYWA-PAGINA-OCR.md` i
`dokumentacja/SEGMENTACJA-AKTOW-CENTRALNYCH.md`, żeby nikt nie zaczynał od nowa:

1. `§` podmieniony przez OCR na `$` albo `8` — zero trafień na 1000 aktach.
2. Rozpoznawanie tabeli po strukturze wiersza — przyczyną jest żywa pagina, nie tabela.
3. Ucinanie korpusu na podpisie organu — 1,9 % wobec 2,1 % wyjściowego.
4. Ponowne wydobycie z PDF-ów — 1 akt na 24; świeży OCR bywa słabszy od tekstu w bazie.
5. Zdjęcie cudzej głowy — precyzja 0,42 na materiale, który reguła dokłada; cofnięte.

## Reguła wyniesiona z tego dnia

**Cisza nie jest dowodem powodzenia. Sprawdzianem jest zestawienie trzech liczb —
deklarowane u wydawcy, pliki w składzie, wiersze w bazie — nie brak komunikatu
o błędzie.** Tego dnia sześciokrotnie bieg meldował sukces i cicho zostawiał
materiał za sobą: 7 690 aktów bez wpisu w indeksie, 62 556 aktów ze znacznikiem
„brak tekstu" mimo posiadanej treści, 21 tys. PDF-ów uznanych za pozbawione
tekstu przez zbyt wąski wzorzec nazwy, pętle z limitem przebiegów kończące się
w ciszy, znacznik postępu pomijający akty bez tekstu w chwili przebiegu,
ładowarka wczytująca cały skład zamiast różnicy.

**Drugie zdanie tej samej reguły:** dowód bramki licz na materiale, który zmiana
dokłada, nie na całej próbce. Zmiana o precyzji łącznej 0,978 psuła co drugi akt,
który wnosiła — masa nietkniętych aktów to rozcieńczyła.

## Rozjazd skład–baza aktów centralnych — rozstrzygnięty

Pomiar na całości 164 285 wierszy, nie na próbce:
`dokumentacja/ROZJAZD-SKLAD-BAZA-20260916.md`.

- rozjazd rzeczywisty 12 845 (7,8 %), z czego **do naprawy 5 578** — reszta to dwa
  przebiegi wydobycia tego samego dokumentu; kierunek dwa do jednego na korzyść bazy;
- 26 638 duplikatów treści to **tekst całej strony dziennika zapisany pod każdą
  pozycją z tej strony** — wada wydobycia sprzed 2002 r., ta sama w składzie i w bazie;
- 9 504 martwe ścieżki to skasowane PDF-y `eli-T` i `eli-U`; dla 8 550 z nich skład
  niesie **inny, krótszy** tekst, więc wskaźnik zostaje jako zapis pochodzenia;
- pochodzenie aktów centralnych pokryte w całości: 129 576 zapisów z chwili
  wytworzenia, 213 odtworzonych, 34 621 luk **nazwanych** (bufory skasowane);
- 33 722 znaczniki wad zapisane addytywnie, rejestr cofnięcia w `naprawy`;
  ścieżki ujednolicone w całości — zero bezwzględnych, 9 504 martwe rozstrzygnięte;
- stan na 17.09 godz. 01:30: biegi równoległe rozcięły 5 781 stron dziennika
  i dołożyły załączniki do 1 594 aktów; 1 567 znaczników ubytku zdjętych po
  **ponownym pomiarze**, 557 zostaje (`naprawy.wady_zdjete_20260917`).

**Nie kasować `zrodla/01-akty-prawne/eli-sejm-pdf`** — jedyny nośnik załączników
1 133 aktów.

## Dopisek z 17 września, godz. 01:50 — rozbiór aktów w mocy domknięty maszynowo

Dwa tory rozbioru przepuszczono jeszcze raz na całym zbiorze aktów w mocy bez
jednostek (49 518 aktów):

- tor HTML-a ELI (`baza/segmentacja/akty_centralne_jednostki.py --wczytaj`):
  0 aktów do wstawienia, 3 422 do kolejki,
- tor własnego cięcia tekstu (`baza/naprawy/16_segmentacja_aktow_w_mocy.py --wczytaj`):
  0 aktów do wstawienia, 2 791 do kolejki.

Oba tory nie mają już czego dołożyć. Reszta dzieli się na dwie grupy i żadna nie
jest wadą zasobu:

1. **Rodzaje aktów, które jednostek nie mają.** Postanowienie 16 405,
   Obwieszczenie 8 146, Oświadczenie rządowe 6 408, Komunikat 3 294,
   Orzeczenie 1 813, Ogłoszenie 412. Te akty nie dzielą się na artykuły ani
   paragrafy — cięcie ich na siłę byłoby wymysłem, nie strukturą.
2. **Akty odrzucone przez bramki** i stojące w `wspolne.kolejka_reczna` z jawnym
   powodem: `pierwszy-znacznik-nie-jest-1` 20 539, `brak-znacznika` 18 901,
   `numeracja-nieciagla` 7 410, `numeracja-nierosnaca-lub-restart` 7 362 i dalsze.
   Bramka woli zostawić akt bez jednostek niż wpisać zmyśloną numerację.

Rozporządzeń, zarządzeń i uchwał w mocy bez jednostek zostaje 10 844, z czego
10 813 ma pobrany tekst — to jest właściwy zapas na rozszerzenie bramek
(znaczniki z literą, indeksy górne), nie na kolejny bieg tą samą metodą.

## Dopisek — pliki składu krótsze niż próg: 354 → 2

Kontrola składu wskazywała 354 naruszenia, w tym 352 pliki poniżej 200 B.
Rozstrzygnięto każdy po materiale wydawcy, bo PDF-ów po weryfikacji na dysku
już nie ma (skorowidz źródeł: 6 635 plików, żadnego z tej listy).

- **91 aktów centralnych (DzU, MP)** — plik urywał się na nagłówku.
  `pozyskiwanie/eli-sejm/dociag_krotkie.py` wziął tekst od wydawcy: wszystkie 91
  wydłużone (np. DU/2002/389: 199 B → 4 182 B). Baza dostała ten tekst biegiem
  `baza/naprawy/44_tekst_po_dociagu_krotkich.py` — **+356 067 znaków**, rejestr
  cofnięcia `naprawy.tekst_przed_dociagiem_20260917`. Bieg 38 tych aktów nie
  ruszał, bo leżą w rejestrze rozcinania stron dziennika; tu wolno, bo materiał
  jest wprost od wydawcy, nie z cięcia.
- **261 plików dzienników wojewódzkich** — `pozyskiwanie/akty-lokalne/dociag_krotkie_woj.py`
  pobrał je u wydawcy trzema drogami i puścił OCR-em: **255 jest u wydawcy
  dokładnie tak krótkich**, 4 wydłużone (nadal poniżej progu), 2 to nie akty.
  To strony-przekładki dziennika („1 strona na tabelkę"), metryki załączników
  i tabele bez warstwy tekstowej, których OCR nie czyta. Krótkość jest
  własnością dokumentu wydawcy, nie wadą składu.

Wykaz 259 potwierdzonych leży w `kontrola/krotkie-potwierdzone-u-wydawcy.txt`
i kontrola składu je pomija, podając powód. Po zmianie: **2 naruszenia** — oba
to `_puste.txt` w mazowieckiem, robocze wykazy sąsiedniej sesji, która ten
rocznik właśnie pobiera. Zostawione jej: nie ruszamy cudzej pracy w biegu.

## Dopisek — pozycja „1 630 aktów DzUrzMin czeka na wczytanie" jest zamknięta

Agent publikatorów resortowych meldował ją kilkakrotnie jako otwartą. Sprawdzone
wprost w bazie 17 września: `dzienniki_resortowe_budowa.akt_resortowy` ma
**DzUrzMin 19 441** i **DzUrzCentr 8 968** — tyle samo, ile plików leży w składzie.
Materiał wczytała sesja równoległa, zanim ten bieg sięgnął po niego drugi raz.

Przy okazji wyszła wada ładowacza, której nie widać bez próby: klucz jednoznaczny
`akt_resortowy_adres_idx` obejmuje `bieg`, więc **ten sam materiał wczytany pod
nowym znacznikiem biegu wchodzi drugi raz**. Mój bieg `dzienniki-resortowe-2026-09-17`
zdublował w ten sposób 28 409 wierszy; cofnąłem go w całości
(`--cofnij dzienniki-resortowe-2026-09-17`), duplikatów po cofnięciu zero.
Dokładka do gałęzi resortowej musi iść **pod tym samym znacznikiem biegu**,
bo dopiero wtedy `ON CONFLICT (oznaczenie, bieg) DO NOTHING` pomija to, co już jest.

## Stan na 17 września, godz. 04:40

| zbiór | aktów w bazie |
|---|---:|
| Prawo miejscowe | 1 660 466 |
| Dziennik Ustaw i Monitor Polski | 164 434 |
| Prawo Unii Europejskiej | 108 209 |
| Dzienniki resortowe i centralne | 28 409 |
| Samorządy zawodowe | 11 420 |
| **Razem** | **1 972 938** |

Skład: **1 973 264 pliki tekstowe**, zero PDF-ów.

Co się zmieniło przez noc:

| praca | wynik |
|---|---|
| Tekst wyciągnięty z PDF-ów, które go miały | **+12 105 aktów** prawa miejscowego |
| Wiersze tekstu założone z plików składu | **1 869 aktów, +166,7 mln znaków** |
| Duplikaty aktów miejscowych zdjęte | 2 614 aktów, 44 587 jednostek |
| Powtórzone jednostki zdjęte | 67 257 |
| Numery DanacoLex dla jednostek miejscowych | **9 746 684**, bez numeru 0 |
| Graf zmian prawa miejscowego | **78 615 powiązań** (nowa zdolność) |
| Akty w mocy bez tekstu | 1 453 → **33**, każdy z powodem u wydawcy |
| PDF-y urwane w pobraniu | 187 w kwarantannie, do ponownego pobrania |
| Zbędne dane pośrednie | 4,9 GB do kosza |
