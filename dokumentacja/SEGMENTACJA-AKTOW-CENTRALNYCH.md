---
name: SEGMENTACJA-AKTOW-CENTRALNYCH
description: Rozbiór aktów Dziennika Ustaw i Monitora Polskiego na jednostki redakcyjne — dwa tory, zasięg każdego, zmierzone granice
product: Danaco LEX
version: 1.1.0
date: 16.09.2026
mark: opracowanie wykonawcze
---

# Segmentacja aktów centralnych

Dokument opisuje rozbiór 164 434 aktów Dziennika Ustaw i Monitora Polskiego na jednostki
redakcyjne (`akty.jednostka`): jakimi torami się to robi, dokąd każdy z nich sięga i które
liczby wyglądają na lukę, choć nią nie są.

## Dwa tory

| Tor | Skrypt | Źródło struktury | Zasięg |
|---|---|---|---|
| HTML | `baza/segmentacja/akty_centralne_jednostki.py` | klasy znacznika rejestru ELI (`unit_arti`, `unit_pass`, …) | akty z treścią HTML u wydawcy |
| tekstowy | `baza/naprawy/16_segmentacja_aktow_w_mocy.py` | cięcie własnego tekstu na `Art. N.` albo `§ N.` | akty bez HTML-a |

Tor HTML ma pierwszeństwo: struktura pochodzi wprost od wydawcy, a nie z rozpoznania układu
tekstu. Tor tekstowy dokłada jeden poziom najwyższy i wolno go puścić dopiero tam, gdzie
HTML-a nie ma albo nie niesie struktury.

## Co nie jest brakiem

Dwie liczby bywają brane za lukę. Nie są nią.

**26 333 akty nie mają struktury do pocięcia** — to właściwość materiału, nie brak w bazie.
Pomiar z 16.09.2026 na treści z `akty.akt_tekst` (znaczniki `Art.`, `§`, `ust.`, `pkt`
liczone na początku wiersza, próg dwóch wystąpień; wynik w
`kontrola/akty-centralne-bez-jednostek-pomiar.tsv`):

| Poziom najwyższy | Aktów |
|---|---:|
| `par` (§) | 59 236 |
| `ust` | 20 255 |
| `pkt` | 7 399 |
| `art` | 3 825 |
| **ma co ciąć** | **90 715** |
| bez struktury | 26 134 |
| brak tekstu | 199 |

Grupa bez struktury to jednostronicowe postanowienia o odznaczeniach (5 333), obwieszczenia
(5 295), oświadczenia rządowe (4 416) i komunikaty (1 781). Akt, któremu wydawca nie nadał
ani artykułu, ani paragrafu, nie ma jednostek redakcyjnych i mieć ich nie będzie. Nie ścigać
tej liczby.

**591 ustaw ma w rejestrze ELI zaślepkę, nie treść.** 593 z 599 ustaw bez jednostek mają plik
HTML, ale 591 z nich niesie jeden odnośnik „patrz oryginał" zamiast znaczników `unit_*` —
stąd odrzut `brak-znacznikow-unit`. Tor HTML jest dla nich wyczerpany i nie ma po co do niego
wracać; jedyną drogą zostaje tor tekstowy, a tam blokuje jakość OCR (549 z 599 ustaw to
teksty z rozpoznania skanu).

Poza obwieszczeniami (2 848) HTML-a dla aktów centralnych bez jednostek praktycznie nie ma:
Rozporządzenie 10, Uchwała 15, Zarządzenie 0, Dekret 0.

## Granice toru tekstowego — zmierzone, nie założone

Bramka przyjmuje akt tylko wtedy, gdy numeracja poziomu najwyższego biegnie ciągiem 1..k bez
dziur i restartów, a sklejenie fragmentów odtwarza dosłownie ogon oryginału. Dowód bramki na
zbiorze z prawdą (`porownanie-artykuly.jsonl`) daje precyzję aktu **0,9954** przy progu 0,98.

### Poziom najwyższy z ustępów albo punktów — zmierzone i odrzucone

Kuszący pomysł: 27 654 akty mają najwyższy poziom `ust` albo `pkt`, więc bramka tnąca tylko
na `Art.` i `§` je pomija. Rozszerzenie zbudowano (flaga `--poziomy-nizsze`, domyślnie
wyłączona) i zmierzono 16.09.2026. **Wynik negatywny — nie wczytywać.**

Trzy powody, każdy liczbowy:

1. **Nie ma czym zmierzyć precyzji.** W całej bazie jest 5 aktów, których poziomem najwyższym
   w `akty.jednostka` jest `ust` albo `pkt`. Próg 0,98 nie daje się dla tych poziomów wykazać
   dowodem maszynowym, bo zbiór z prawdą dla nich nie istnieje.
2. **Przegląd ręczny próbki 30 aktów daje precyzję rzędu 0,4–0,6.** Cięcie myli jednostkę
   redakcyjną z wyliczeniem w treści: wykaz odznaczonych („1. Adama ANDRUSZKIEWICZA"), skład
   Trybunału Stanu, lista nadleśnictw czy wykaz danych we wniosku wyglądają dokładnie tak
   samo jak ustępy i punkty.
3. **Przyczyna jest strukturalna, nie do obejścia progiem.** Znacznik `Art.` i `§` sam nazywa
   poziom. Znacznik ustępu i punktu to goła liczba z kropką albo nawiasem — ten sam kształt, co
   każde wyliczenie w zdaniu. Bramka ciągłości tu nie pomaga: **wykaz jest numerowany ciągiem
   1..k pewniej niż przepisy**, więc odsiewa akty poprawne, a przepuszcza listy.

Bramka i tak przepuszcza z tej grupy tylko 417 aktów (173 `ust`, 244 `pkt`), więc zysk jest
o dwa rzędy mniejszy, niż sugeruje liczba 27 654. Żaden z nich nie niósł `§` ani `Art.`
w treści, więc rozszerzenie nie nadpisywało poziomu oznaczonego przez wydawcę — ale to jedyna
rzecz, którą da się o nim powiedzieć dobrego.

### Dwie hipotezy naprawcze sprawdzone i obalone

**`pierwszy-znacznik-nie-jest-1` to nie ucięta preambuła — to cudzy ogon na skanie.**
Pomiar na 24 499 aktach z tym odrzutem: w 18 549 (75,7%) numery znaczników nie są
monotoniczne, czyli `Art. 5` stoi w tekście przed `Art. 2`. Pierwsze rozpoznanie wskazywało
na rozsypaną kolejność czytania skanu dwułamowego. Pomiar drugiego rzędu pokazał przyczynę
ściślej: **plik niesie całą stronę Dziennika, a nie sam akt**, więc przed własnym `Art. 1`
stoi koniec pozycji poprzedniej. Ciągi mają kształt `[28, 29, 31, 1, 2, 3]` — cudze numery
rosnąco, potem restart i własny akt.

W 6 346 aktach po ostatnim powrocie do numeru 1 leci ciąg 1..k bez dziur i bez liter. Dla nich
zdjęcie głowy jest jednoznaczne i tyle właśnie robi flaga `--przytnij-glowe`: ucina wszystko
przed ostatnim powrotem do 1, ale **wyłącznie wtedy**, gdy ogon jest ciągły — inaczej nie
wiadomo, gdzie kończy się cudzy akt, a zgadywać nie wolno.

Przy tej fladze przestaje obowiązywać tani pre-filtr N6 na wadzie numeracji: sygnał, który N6
zobaczył, to właśnie ten cudzy ogon. Sam pre-filtr blokował 22 776 aktów, w tym prawie
wszystkie ustawy.

Bieg z 16.09.2026: **9 410 aktów, 43 547 jednostek**, precyzja na zbiorze z prawdą **0,9941**
przy progu 0,98. Koszt jest widoczny na poziomie paragrafu — `par` schodzi z 0,9381 na 0,9245
(próbka 106 aktów), `art` trzyma 0,9962.

**Ponowne wydobycie z rozpoznaniem łamów nie jest drogą.** Sprawdzone pomiarem na 24 aktach
z tej grupy, które mają na dysku skan (2 649 z 18 549; PDF-y nie mają warstwy tekstowej, więc
`pdftotext -layout` odpada z definicji). Porównano OCR całej strony `--psm 3` z cięciem strony
na dwa łamy przed OCR-em: cięcie wyprostowało **1 akt na 24**, nie zepsuło żadnego. To za mało,
żeby uruchamiać ponowne wydobycie 18 tysięcy skanów na procesorze. Co więcej, świeży OCR bywa
gorszy od tekstu już w bazie: w 12 z 24 aktów nie dał żadnego znacznika `Art.`/`§`.

Pozostałe 5 950 aktów (numeracja rosnąca, ale start powyżej 1) zostaje w kolejce. Akt jest tam
prawdopodobnie urwany, a przyjęcie go zapisałoby cichy niedomiar — to gorsze niż pozycja otwarta
w kolejce.

**`brak-znacznika` to nie podmiana `§` na `$`.** Reguła kontekstowa, która na aktach samorządów
zawodowych odzyskała 13 062 paragrafy, na aktach centralnych nie ma czego odzyskiwać: z 16 528
aktów bez znacznika tylko **454 (2,7%)** mają co najmniej dwa znaczniki `$` albo `8` na początku
wiersza, a ciągły bieg 1..k daje z nich **8 aktów**. Przegląd próbki pokazuje, że i te trafienia
są pozorne — to numerowane wykazy nazwisk („8. Andrych Stanisław"), nie źle rozpoznany paragraf.

## Reguły biegu

- Zapisy wyłącznie addytywne: każdy wiersz niesie `bieg`, cofnięcie to jeden `DELETE`
  po biegu w `naprawy.podjednostki_wstawione`.
- Każdy bieg ma wpis w `wspolne.dziennik_biegow` ze wskazaniem rejestru cofnięcia.
- Akt odrzucony idzie do `wspolne.kolejka_reczna` z jawnym powodem — nigdy „na siłę",
  nigdy z wartością zgadniętą.
- Akt uchylony też się tnie. `w_mocy` było kolejnością pracy, nie warunkiem poprawności:
  uchylony akt ma przepisy i zakres czasowy w `akty.brzmienie` (flaga
  `--takze-nieobowiazujace`).
