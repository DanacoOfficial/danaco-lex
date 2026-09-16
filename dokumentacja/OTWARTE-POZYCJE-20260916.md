# Stan źródeł aktów prawnych — 16.09.2026, godz. 23:00

Dokument roboczy: co jest domknięte, co biegnie, co zostaje i dlaczego.

## Zasób na tę godzinę

| zbiór | aktów w bazie |
|---|---:|
| Prawo miejscowe | 1 647 246 |
| Dziennik Ustaw i Monitor Polski | 164 434 |
| Prawo Unii Europejskiej | 108 209 |
| Dzienniki resortowe | 28 409 |
| Samorządy zawodowe | 9 467 |
| **Razem** | **1 957 763** |

Poza tym interpretacje podatkowe — 29 176.

## Co domknięto wieczorem 16.09

| praca | wynik |
|---|---|
| Rozcięcie stron dziennika na pozycje | 5 780 aktów odzyskanych, sześć źródeł granicy sprawdzone |
| Skład źródłem prawdy | zgodność bajtowa skład↔baza 88,0 % → **94,7 %** |
| Załączniki dołożone | 1 816 aktów, +58,3 mln znaków |
| Oś czasu brzmień | 1 219 076 brzmień domkniętych; otwartych w aktach nieobowiązujących 1 258 820 → **39 744** |
| Stan prawny prawa miejscowego | 242 492 akty rozstrzygnięte faktem (uchylenie, nieważność, derogacja) |
| Duplikaty prawa miejscowego | 838 par zdjętych, zero duplikatów klucza |
| Akty ponad 40 MB tekstu | 100 wczytanych; limit podnoszony zmienną, nie stałą |
| Postacie tekstu | tekst ujednolicony zszedł z tabeli urzędowej, więz zamknął bramę |
| Prawo UE, sektory 4 i E | 2 763 akty dociągnięte |
| Samorządy zawodowe | z trzech na dziewięć publikujących |
| Pliki pod niemożliwym rocznikiem | 101 scalonych, katalogi usunięte |
| Zgodność gałęzi | narzędzie liczące pliki, wiersze i rejestr naraz |

## Trzy zasady wyniesione z tego dnia

1. **Cisza nie jest dowodem powodzenia.** Sprawdzianem jest zestawienie trzech
   liczb — deklarowane u wydawcy, pliki w składzie, wiersze w bazie.
2. **Dowód poprawki liczy się na materiale, który poprawka rusza**, nie na całej
   populacji. Zmiana o precyzji łącznej 0,978 psuła co drugi akt, który wnosiła.
3. **Regułę bez dobrej miary własnej mierzy się regułą już dowiedzioną.**
   Miara własna dawała 0,9947 dla reguły mylącej co piąty podział.

Wszystkie trzy zapisane w `dokumentacja/ZASADA-ZRODEL.md`.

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
- 33 722 znaczniki wad zapisane addytywnie, rejestr cofnięcia w `naprawy`.

**Nie kasować `zrodla/01-akty-prawne/eli-sejm-pdf`** — jedyny nośnik załączników
1 133 aktów.
