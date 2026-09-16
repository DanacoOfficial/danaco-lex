---
name: SEGMENTACJA-AKTOW-CENTRALNYCH
description: Rozbiór aktów Dziennika Ustaw i Monitora Polskiego na jednostki redakcyjne — dwa tory, zasięg każdego, zmierzone granice
product: Danaco LEX
version: 1.2.0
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

**`pierwszy-znacznik-nie-jest-1` to cudzy ogon na skanie — ale zdjąć go nie umiemy.**
Pomiar na 24 499 aktach z tym odrzutem: w 18 549 (75,7%) numery znaczników nie są
monotoniczne, czyli `Art. 5` stoi w tekście przed `Art. 2`. Przyczyna: **plik niesie całą
stronę Dziennika, a nie sam akt**, więc przed własnym `Art. 1` stoi koniec pozycji
poprzedniej. Ciągi mają kształt `[28, 29, 31, 1, 2, 3]` — cudze numery rosnąco, potem
restart i własny akt.

Zbudowano zdjęcie głowy (flaga `--przytnij-glowe`): ucięcie tekstu przed **ostatnim** powrotem
do numeru 1, dozwolone tylko wtedy, gdy po tym powrocie leci ciąg 1..k bez dziur i bez liter.
Warunek spełniało 6 346 aktów. **Zmierzone i wycofane — nie włączać.**

Precyzja policzona wyłącznie na aktach, które ta flaga dokłada (329 aktów z prawdą):
**0,4195** — `par` 0,3649, `art` 0,7727. Rozkład: 141 podciętych, 50 rozjazdów, 138 poprawnych.
Wada reguły jest widoczna w przykładach: DU/1964/304 ma w prawdzie §§ 1–8, a zdjęcie głowy
zostawia `1, 2`. **„Ostatni powrót do 1" zwykle należy do pozycji NASTĘPNEJ**, nie do naszej,
a warunek ciągłości spełnia byle dwuelementowy ogon. Skan strony niesie sąsiadów z obu stron,
więc głowy nie da się odciąć bez wiedzy, gdzie akt się kończy.

Ten sam kształt porażki wyszedł tego dnia na prawie miejscowym przy rozplataniu dwóch
łamów: tekst czytany w poprzek łamów **bywa ciągły w numeracji**, więc bramka ciągłości
przepuszcza go tak samo jak materiał poprawny (precyzja 0,6 na materiale dokładanym,
opis i liczby w `WADA-ZYWA-PAGINA-OCR.md`). Oba przypadki mówią to samo: **warunek
ciągłości numerów nie jest sprawdzianem poprawności treści.**

Bieg z 16.09.2026 wczytał na tej fladze 9 410 aktów i 43 547 jednostek; po pomiarze na dużej
próbce **cofnięto go w całości** (`16_cofniecie_segmentacji.py`, trzy biegi
`20260916T191134-p{0,1,2}z3`).

Pozostałe 5 950 aktów (numeracja rosnąca, ale start powyżej 1) zostaje w kolejce. Akt jest tam
prawdopodobnie urwany, a przyjęcie go zapisałoby cichy niedomiar — to gorsze niż pozycja otwarta
w kolejce.

### Ponowne wydobycie z rozpoznaniem łamów — odrzucone pomiarem

**Dotyczy też innych obszarów. Zanim ktokolwiek uruchomi ponowne pobranie i OCR tysięcy
PDF-ów pod naprawę układu tekstu, niech przeczyta te trzy liczby.**

Pomiar z 16.09.2026 na aktach centralnych, dla których tekst ma rozsypaną kolejność:

1. **Skan jest na dysku tylko dla 14% zasięgu** — 2 649 plików z 18 549 aktów. Dla pozostałych
   ponowne wydobycie wymaga najpierw ponownego pobrania.
2. **`pdftotext -layout` odpada z definicji.** PDF-y tej grupy nie mają warstwy tekstowej
   (20 z 20 w próbce) — to czyste skany, więc zostaje wyłącznie OCR.
3. **Cięcie strony na dwa łamy przed OCR-em prostuje 1 akt na 24.** Porównano OCR całej strony
   `tesseract --psm 3` (tak powstał tekst zastany) z cięciem na łamy z zakładką, 300 dpi,
   `-l pol`, sprawdzianem była monotoniczność numeracji. Cięcie wyprostowało 1 akt, nie zepsuło
   żadnego. Reszta pozostała niemonotoniczna, bo przyczyną nie są łamy, tylko **sąsiednie
   pozycje Dziennika na tej samej stronie** — a tego układ kolumn nie rozstrzyga.
4. **Świeży OCR bywa gorszy od tekstu już w bazie.** W 12 z 24 aktów nie dał ani jednego
   znacznika `Art.`/`§`, choć tekst zastany je ma.

Wniosek: na procesorze bez karty graficznej ponowne wydobycie 18 tysięcy skanów kosztuje dni
pracy i zwraca kilka procent. Materiał, którego strona niesie kilka pozycji, domyka się
wiedzą o granicach aktu, a nie lepszym OCR-em.

### Dowód bramki: mała próbka zawyżała precyzję

Zastany dowód liczy się na `porownanie-artykuly.jsonl` — 6 397 aktów, z czego poziom `par` to
około stu. Sto aktów nie rozstrzyga niczego o poziomie, a wynik łączny maskował to, bo `art`
dominuje liczebnością.

Próbka wzięta wprost z bazy jest trzykrotnie większa: akty, których jednostki poziomu najwyższego
pochodzą od wydawcy (tor HTML albo ładowacz), z wyłączeniem aktów, którym jednostki dołożyły
biegi cięcia tekstu — nie wolno mierzyć cięcia jego własnym wynikiem. Daje 38 808 aktów z prawdą,
z tego 11 tysięcy przechodzi bramkę.

| Konfiguracja | `art` | `par` | łącznie | aktów |
|---|---:|---:|---:|---:|
| bez zdjęcia głowy | 0,9961 | 0,9943 | **0,9949** | 11 014 |
| ze zdjęciem głowy | 0,9936 | 0,9702 | **0,9782** | 11 343 |

Bramka bez zdjęcia głowy trzyma próg z zapasem na obu poziomach. Ze zdjęciem głowy schodzi
poniżej 0,98 — i schodzi przez `par`. **Dowód bramki liczyć na próbce z bazy, nie na
`porownanie-artykuly.jsonl`**; stara próbka pokazywała dla tej samej zmiany 0,9941 i przepuściła
zmianę, która psuła co drugi dokładany akt.

**`brak-znacznika` to nie podmiana `§` na `$`.** Reguła kontekstowa, która na aktach samorządów
zawodowych odzyskała 13 062 paragrafy, na aktach centralnych nie ma czego odzyskiwać: z 16 528
aktów bez znacznika tylko **454 (2,7%)** mają co najmniej dwa znaczniki `$` albo `8` na początku
wiersza, a ciągły bieg 1..k daje z nich **8 aktów**. Przegląd próbki pokazuje, że i te trafienia
są pozorne — to numerowane wykazy nazwisk („8. Andrych Stanisław"), nie źle rozpoznany paragraf.

## Bramki odrzucające poprawny materiał

Cztery przypadki z 16.09.2026, w których warunek postawiony na wcześniejszym etapie odcinał
materiał dobry. Wspólny kształt: **warunek opisywał kolejność pracy albo skrót obliczeniowy,
a z czasem był czytany jako warunek poprawności.**

| Bramka | Blokowała | Czym naprawdę była |
|---|---:|---|
| `a.w_mocy` w torze tekstowym | akty uchylone | kolejnością pracy; akt uchylony ma przepisy i zakres czasowy w `akty.brzmienie` |
| wyłączenie `sposob_wydobycia = 'ocr'` | 2 239 aktów | zastane, bez zapisanego uzasadnienia |
| wyłączenie `MP/` sprzed 2000 | 6 411 aktów | jw.; pomiar mówi, że przeszłyby 354 |
| pre-filtr N6 `numeracja-nieciagla` | 22 776 aktów, w tym prawie wszystkie ustawy | skrótem opartym na zdaniu „bramka ciągłości i tak by to odrzuciła" |

Pierwsze trzy zdjęto flagami opt-in i materiał wszedł do bazy. Czwarty przypadek jest
pouczający inaczej: **wada numeracji, którą N6 zobaczył, faktycznie była cudzym ogonem na
skanie — ale zdjęcie pre-filtru nie miało sensu, bo samego ogona odciąć nie umiemy**
(precyzja 0,42, opis wyżej). Pre-filtr blokował materiał z właściwego powodu, choć uzasadnienie
miał inne, niż zapisano.

Wniosek dla następnych biegów: warunek zastany trzeba **zmierzyć, zanim się go zdejmie i zanim
się go obroni**. Ani „skoro tak stoi, to widocznie trzeba", ani „skoro uzasadnienie jest słabe,
to zdejmujemy" nie jest rozstrzygnięciem — rozstrzyga liczba na próbce z prawdą.

## Reguły biegu

- Zapisy wyłącznie addytywne: każdy wiersz niesie `bieg`, cofnięcie to jeden `DELETE`
  po biegu w `naprawy.podjednostki_wstawione`.
- Każdy bieg ma wpis w `wspolne.dziennik_biegow` ze wskazaniem rejestru cofnięcia.
- Akt odrzucony idzie do `wspolne.kolejka_reczna` z jawnym powodem — nigdy „na siłę",
  nigdy z wartością zgadniętą.
- Akt uchylony też się tnie. `w_mocy` było kolejnością pracy, nie warunkiem poprawności:
  uchylony akt ma przepisy i zakres czasowy w `akty.brzmienie` (flaga
  `--takze-nieobowiazujace`).
