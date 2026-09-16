---
name: SEGMENTACJA-AKTOW-CENTRALNYCH
description: Rozbiór aktów Dziennika Ustaw i Monitora Polskiego na jednostki redakcyjne — dwa tory, zasięg każdego, zmierzone granice
product: Danaco LEX
version: 1.7.0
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

### Pre-filtr N6: blokuje 3 418 aktów, które bramka przepuszcza — i słusznie

Pomiar z 16.09.2026 wieczorem rozstrzygnął zdanie zapisane w skrypcie 16: „akt z sygnałem N6
i tak odpadłby na bramce ciągłości". **Zdanie jest nieprawdziwe.** Puszczenie wszystkich
62 437 kandydatów przez prawdziwą bramkę bez pre-filtru daje 3 431 aktów przepuszczonych
zamiast 13 — bo sama bramka zdejmuje żywą paginę (`bez_wlasnego_naglowka`) i ogon następnej
pozycji (`bez_ogona_kolejnej_pozycji`), czego N6 nie robił.

| Konfiguracja | przepuszczonych | `pierwszy-znacznik-nie-jest-1` | `brak-znacznika` |
|---|---:|---:|---:|
| pre-filtr N6 włączony (stan zastany) | 13 | 13 544 | 14 469 |
| pre-filtr N6 zdjęty | 3 431 | 24 509 | 16 542 |

**Pre-filtr mimo to zostaje.** Precyzja policzona **wyłącznie na aktach, które zdjęcie
pre-filtru dokłada**, wynosi **0,75** (12 poprawnych z 16 aktów z prawdą) — zero rozjazdów,
ale cztery akty podcięte, i podcięte co do treści fatalnie: DU/2003/828 dostaje §§ 1–2 przy
prawdzie 1–16, DU/2005/1864 §§ 1–2 przy prawdzie 1–11.

Przyczyna jest ta sama, co przy `--przytnij-glowe`, tylko widać ją wyraźniej. Plik aktu
DU/2003/828 niesie kolejno: **treść pozycji 827**, potem nagłówek pozycji 827, a dopiero potem
własne §§ 1–16. Bramka bierze cudze §§ 1–2 i kończy, bo `bez_ogona_kolejnej_pozycji` ucina
tekst na pierwszym nagłówku o numerze innym niż własny — także wtedy, gdy numer jest
**niższy** od własnego, czyli gdy nagłówek nie otwiera pozycji następnej, lecz zamyka głowę
poprzedniej.

Zbudowano i zmierzono poprawkę tej asymetrii — zdjęcie głowy do ostatniego nagłówka pozycji
o numerze niższym od własnego oraz ucinanie ogona dopiero na numerze wyższym. **Zysk netto
około 265 aktów** (390 dokładanych, 125 traconych), a próbka z prawdą dla materiału
dokładanego liczy 14 aktów. Czternaście aktów nie wykazuje progu 0,98 — i nie wykaże go żadna
reguła w tej grupie, bo **materiał, który zostaje do pocięcia, to dokładnie ten materiał, dla
którego prawdy maszynowej nie ma**: z 22 816 aktów z sygnałem N6 tylko 132 mają w bazie
jednostki od wydawcy.

Zysk 265 aktów przy niemożliwym dowodzie to zła wymiana. Reguła nie weszła do skryptu.

### Akt jednoparagrafowy — zmierzone i odrzucone

Bramka wymaga co najmniej dwóch znaczników (`mniej-niz-dwa-znaczniki`, 3 205 aktów w kolejce).
Kuszące jest przyjęcie aktu z samym `§ 1.`: rozporządzenie zmieniające bywa jednoparagrafowe,
a warunek k≥2 wygląda na ostrożność bez uzasadnienia.

**Zmierzone 16.09.2026 — wynik negatywny.** Zasięg reguły to 3 035 aktów, z tego 55 ma prawdę
od wydawcy. Precyzja na tych 55: **0,2182** (12 poprawnych, 43 podcięte). W 43 przypadkach akt
ma u wydawcy 2–4 paragrafy, a w tekście ocalał tylko jeden znacznik — czyli **pojedynczy
znacznik jest sygnałem, że reszta znaczników przepadła**, nie że akt jest jednoparagrafowy.
Trzy akty z próbki (DU/2010/537, DU/2010/212, DU/2002/778) mają w prawdzie sam `§ 2`, a cięcie
daje `§ 1` — jednostka nie tylko urwana, ale i błędnie ponumerowana. Warunek k≥2 zostaje.

### `brak-znacznika` — wyczerpane także po stronie kształtu znacznika

Sprawdzono 16.09.2026, czy odrzut `brak-znacznika` (16 542) bierze się z kształtu znacznika,
którego wyrażenie nie łapie. Nie bierze się:

| wariant znacznika | aktów z ≥2 wystąpieniami | z tego ciąg 1..k |
|---|---:|---:|
| żaden wariant | 15 236 | — |
| `§ N.` w środku wiersza | 1 196 | 264 |
| `§ N` bez kropki | 96 | 3 |
| `Art. N.` w środku wiersza | 42 | 4 |

92 % tej grupy nie ma w tekście ani jednego kształtu paragrafu czy artykułu. Jedyny wariant
o niezerowym zasięgu — `§` w środku wiersza — to akty międzywojenne, którym wydobycie zlepiło
wiersze; daje 264 akty przy ryzyku wzięcia cytatu (`…w rozumieniu § 3 rozporządzenia…`) za
znacznik. Tor tekstowy jest dla tej grupy zamknięty.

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
(precyzja 0,42 dla `--przytnij-glowe`, 0,75 dla samego zdjęcia pre-filtru; opis wyżej).
Pre-filtr blokował materiał z właściwego powodu, choć uzasadnienie miał inne, niż zapisano —
i zdanie, którym go uzasadniono, jest liczbowo fałszywe: bramka przepuszcza z tej grupy
3 418 aktów, tyle że błędnie.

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

### Tekst pozycji sąsiedniej jako źródło granic — zmierzone i odrzucone

Najmocniejszy z rozważanych pomysłów: skoro plik pozycji 828 niesie treść pozycji 827, to ten
sam fragment stoi też w pliku pozycji 827 jako jej treść własna. Granicę wyznacza więc
porównanie dwóch sąsiadów, a nie kształt numeracji wewnątrz jednego aktu. Reguła nie zgaduje:
ucina **wyłącznie** fragment, który dosłownie stoi u sąsiada.

Zbudowano i zmierzono 16.09.2026. Dopasowanie na tekstach znormalizowanych (białe znaki
zwinięte), najdłuższy wspólny prefiks nasz ↔ sufiks poprzednika i symetrycznie dla ogona,
próg 200 znaków, dodatkowy warunek krawędziowy (dopasowanie musi kończyć się przy końcu
poprzednika i zaczynać przy początku następnika).

Zasięg na 62 437 aktach bez jednostek:

| miara | aktów |
|---|---:|
| ma poprzednika z tekstem | 62 325 (99,8 %) |
| głowa potwierdzona u poprzednika | 20 614 |
| ogon potwierdzony u następnika | 15 948 |
| bramka daje inny wynik niż bez reguły | 1 849 |
| — nowo przepuszczonych | 864 |
| — straconych | 788 |

Na pojedynczych aktach reguła działa wzorowo: DU/2003/828 przechodzi z §§ 1–2 na §§ 1–16
(prawda: 1–16), DU/2005/1864 z §§ 1–2 na §§ 1–11 (prawda: 1–11).

**A mimo to wynik jest negatywny.** Precyzja policzona na materiale, który reguła rusza
(39 aktów z prawdą), wynosi **0,5417**; te same akty bez reguły dają 0,9412. Z podziałem na
kierunki:

| kierunek | aktów ruszonych | precyzja po regule | precyzja przed |
|---|---:|---:|---:|
| ogon (u następnika) | 33 | **0,5652** | 0,9167 |
| głowa (u poprzednika) | 6 | — (5 odrzuconych, 1 rozjazd) | 1,0 |

Przyczyna jest jedna i przesądza o całym pomyśle: **plik sąsiada ma tę samą wadę, co nasz.**
Gdy plik pozycji 991 przelewa się na pozycję 992, nasz własny początek stoi na końcu pliku 991
— dokładnie tam, gdzie warunek krawędziowy go oczekuje. Widać to wprost: regule zdejmującej
głowę aktu DU/2001/992 podlega fragment zaczynający się od `992 ROZPORZĄDZENIE KRAJOWEJ RADY
RADIOFONII I TELEWIZJI` — czyli **własny nagłówek tego aktu**, znaleziony u poprzednika.

Stąd wniosek ważniejszy od samej reguły: **„tekst ucięty stoi w całości u sąsiada" jest
spełnione z konstrukcji i nie jest dowodem poprawności.** Nakładanie się dwóch plików dowodzi,
że dzielą tekst; nie mówi, czyj on jest. Zanieczyszczenie jest symetryczne, więc sąsiad nie
jest źródłem niezależnym.

### Własny tytuł aktu jako kotwica początku — zmierzone i odrzucone

Drugie źródło granicy, tym razem od wydawcy, nie ze skanu: `akty.akt.tytul` ma 62 564 z 62 565
aktów bez jednostek. Reguła ucina wszystko przed pierwszym wystąpieniem własnego tytułu
(dopasowanie bez białych znaków, bez dywizów przenoszenia, bez wielkości liter, klucz 50
znaków).

**Zmierzone — wynik negatywny.** Reguła rusza 206 aktów z prawdą, precyzja na nich **0,3611**
wobec 0,97 przed zmianą; precyzja całej próbki spada z 0,9954 na 0,9896. Przyczyna jest
odwrotna niż przy sąsiedzie: tytuł trafia się **za późno** — w załączniku, w przypisie
o zmianach albo w cytacie aktu z siebie samego. DU/1974/327 traci 49 899 znaków, DU/1974/121
11 641. Dopasowanie ścisłe łapie zbyt mało (4 akty z 6 w przeglądzie nie mają trafienia, bo
OCR przekręca nagłówek), a rozluźnienie go do dopasowania przybliżonego byłoby zgadywaniem.

Trzy źródła granic pozycji sprawdzono i trzy odpadły: numeracja jednostek (0,42–0,75), tekst
sąsiada (0,54) i własny tytuł (0,36). Wspólny mianownik: **każde z nich odczytuje granicę
z tego samego zanieczyszczonego skanu.** Granica pozycji jest w PDF-ie Dziennika jako układ
strony, a nie w tekście, który z niego wypadł.

### Czy wydawca ma dla tych aktów postać czystą — odpytany, nie ma

Ostatnie źródło, jedyne spoza naszego skanu: postać HTML w rejestrze ELI, czyli tekst
z granicami pozycji nadanymi przez wydawcę. Odpytano `api.sejm.gov.pl/eli/acts/{pub}/{rok}/{poz}`
(16.09.2026), sprawdzając nie samą flagę `textHTML`, lecz objętość i zawartość pobranego pliku
— zaślepka „patrz oryginał" ma kilkaset bajtów i tę pułapkę zmierzono już wcześniej na ustawach.

Próbka losowa 1 000 aktów z 62 437 bez jednostek:

| stan u wydawcy | aktów |
|---|---:|
| `textHTML: false` — HTML-a nie ma w ogóle | 990 |
| zaślepka „patrz oryginał" (same ustawy) | 10 |
| **HTML z treścią i znacznikami `unit_*`** | **0** |

Zero trafień na tysiącu daje górne ograniczenie rzędu **0,3 % populacji (~190 aktów)**.

Sprawdzono jeszcze warstwę najbardziej obiecującą — **wszystkie 1 649 aktów z lat 2012+**,
gdzie pokrycie HTML-em u wydawcy jest zwykle pełne. Przemiał wyczerpujący, nie próbka:

| stan u wydawcy | aktów |
|---|---:|
| `textHTML: false` | 1 627 |
| HTML bez znaczników `unit_*` | 18 |
| HTML krótszy niż 4 kB | 3 |
| zaślepka „patrz oryginał" | 1 |
| **nadający się do rozbioru** | **0** |

Osiemnaście plików HTML z tej grupy to uchwały Sądu Najwyższego — proza ciągła w `pro-text`,
bez jednostek redakcyjnych, bo ich nie mają (sprawdzone na DU/2024/1884). Nie są luką.

**Wniosek: dla tych aktów wydawca nie wydał niczego poza skanem strony.** To stan faktyczny
po stronie Dziennika, a nie nasza wada — i piąte, ostatnie sprawdzone źródło granic. Obszar
zamknięty.

Ta sama populacja nosi od 16.09.2026 znacznik `tekst-strony-dziennika-nie-aktu`: 25 885 aktów
w całej bazie, z tego **15 108 to akty naszych pięciu typów bez jednostek**. Znacznik nazywa
dokładnie tę wadę, którą opisuje ten rozdział, i zamyka ją po stronie metryki aktu.

## Rozcięcie stron dziennika: 855 aktów wczytanych

Bieg równoległy `rozciecie-stron-dziennika-2026-09-17` podmienił tekst **5 780 aktom**, zdejmując
paginę i cudzy nagłówek; poprzednia postać leży w `naprawy.sklad_strony_przed_20260917`. Dla tych
aktów **zapisany sygnał N6 opisuje plik, którego już nie ma** — liczono go na tekście sprzed
rozcięcia. Pre-filtr N6 przestaje więc mówić cokolwiek o materiale i zostaje zastąpiony pomiarem
na tekście bieżącym.

Flaga `--rejestr-rozciecia <schemat.tabela>` (domyślnie wyłączona) robi dla aktów z rejestru
dwie rzeczy: pomija zapisany sygnał N6 **i** sprawdza wynik cięcia niezależnym rozbiorem N6
(`baza/segmentacja/segmentuj_przepisy.py`) na tym samym tekście.

Zasięg na 2 539 aktach z rejestru bez jednostek:

| miara | aktów |
|---|---:|
| przechodzi bramkę już dziś | 18 |
| **nowo dokładanych po zdjęciu pre-filtru** | **833** |
| odrzut `brak-znacznika` | 1 169 |
| odrzut `pierwszy-znacznik-nie-jest-1` | 305 |
| pozostałe odrzuty | 214 |

### Miara zastępcza: rozbiór N6 na tekście bieżącym

Zbiór z prawdą dla tej grupy liczy **1 akt** — za mało, żeby cokolwiek wykazać. Regułę bez
własnej miary mierzy się więc regułą już dowiedzioną. Drugą implementacją cięcia jest rozbiór
N6: inny tokenizator, własna obsługa cudzysłowów, przypisów i indeksów górnych.

Zgodność na **845 aktach, które zmiana dokłada** (czyli dokładnie na materiale ruszanym):

| wynik porównania | aktów |
|---|---:|
| zbiory jednostek identyczne | 842 |
| bramka widzi więcej niż N6 | 2 |
| **N6 widzi więcej niż bramka** (podcięcie) | **1** |
| **zgodność** | **0,9988** |

Jedyny rozjazd to MP/1976/167 (bramka 1–2, N6 1–3). Kontrola zgodności jest wpięta w regułę,
więc ten akt **nie wszedł do bazy** — poszedł do kolejki z powodem
`n6-biezacy-widzi-wiecej-jednostek`. Dwa akty ze śladem sąsiada w treści (MP/1947/759,
MP/1946/104) są wyłączone na stałe i idą do kolejki z powodem `slad-sasiada-do-przegladu`.

### Bieg

Bieg `20260916T230357` (`wspolne.dziennik_biegow` id 385): **855 aktów, 2 200 jednostek**
(2 159 `par`, 41 `art`), 2 200 brzmień, 0 rozjazdów. Cofnięcie:
`naprawy.podjednostki_wstawione WHERE bieg='20260916T230357'`. Akty z jednostkami: 55 008 → 55 882.

### `brak-znacznika` wśród rozciętych — 97,6 % nie ma znacznika naprawdę

Wcześniejszy pomiar mówił, że 92 % aktów z odrzutem `brak-znacznika` nie ma w tekście żadnego
wariantu `§` ani `Art.` — ale szedł po tekstach ze stron dziennika, gdzie własny znacznik mógł
stać poza wyciętym fragmentem. Na materiale **rozciętym**, czyli oczyszczonym z cudzej treści,
udział jest **wyższy**, nie niższy:

| | aktów |
|---|---:|
| odrzut `brak-znacznika` w rejestrze rozcięcia | 1 169 |
| **żaden wariant znacznika w tekście** | **1 141 (97,6 %)** |
| ciąg 1..k z wariantu luźniejszego | 5 |

Rozcięcie nie odsłoniło ukrytych znaczników — potwierdziło, że ich nie ma. Obszar domyka się
uczciwie: te akty znacznika nie mają, bo wydawca im go nie nadał albo rozpoznanie skanu go
zgubiło bez śladu.

## Drugi rozbiór jako źródło, nie tylko jako miara

Rozbiór N6 (`baza/segmentacja/segmentuj_przepisy.py`) czyta te same teksty innym tokenizatorem:
czyści wiersze ze śmieci, rozdziela przypis wkompilowany w numer (`Art. 1129)` → art. 11
z odnośnikiem 29), rozwija indeks górny, pomija nagłówki w cudzysłowie. Tam, gdzie bramka 16
nie widzi nic, on bywa, że widzi jednostki — **317 razy w samym rejestrze rozcięcia**.

Zmierzono, która strona ma rację. Podstawa: **25 806 aktów z prawdą od wydawcy, dla których
bramka 16 odrzuca akt** — największy zbiór z prawdą, jaki udało się w tym obszarze zbudować.

| grupa | aktów z prawdą | precyzja N6 |
|---|---:|---:|
| rozbiór N6 łącznie | 25 806 | 0,9678 |
| N6 daje ciąg 1..k | 24 644 | 0,9894 |
| **ciąg 1..k, a bramka mówi `brak-znacznika`** | **21 105** | **0,9920** |
| ciąg 1..k, a bramka odrzuca z powodu numeracji | 2 639 | 0,968–0,979 |
| N6 daje kształt inny niż ciąg 1..k | 1 162 | 0,5103 |

Podział jest sensowny, nie przypadkowy. Gdy bramka mówi `brak-znacznika`, **nie ma sporu**:
jeden rozbiór nie widzi nic, drugi widzi ciąg — i drugi ma rację w 0,992. Gdy bramka widzi
znaczniki i odrzuca akt z powodu numeracji, **spór jest realny** i N6 wygrywa go tylko w 0,97,
czyli poniżej progu. Stąd bramka skryptu `27_jednostki_z_rozbioru_n6.py` przyjmuje wyłącznie
pierwszy przypadek.

### Zgodność numerów to nie poprawność tekstu

Przy pierwszym biegu próbnym skrypt 27 przepuszczał 299 aktów. Przegląd wyniku pokazał wadę,
której **żadna miara oparta na numerach nie widzi**: w 107 z nich (36 %) treść jednostki jest
zlepiona z dwóch łamów — „Nadzwyczajną daninę maiątkową obli-&nbsp;&nbsp;&nbsp;&nbsp;4) O wysok".
Numeracja poprawna, prawda od wydawcy potwierdza zbiór — a do `akty.brzmienie` weszłaby sieczka.

Dołożono więc trzecią bramkę, tym razem na treści: gęstość śladu przeplecionych łamów (słowo,
trzy spacje albo więcej, słowo) musi być poniżej jednego trafienia na 1 000 znaków. Wraz
z wymogiem właściwej kolejności numerów w tekście zdejmuje to 182 akty z 374.

**Wniosek do zapisania obok reguły o mierze zastępczej: zgodność zbiorów numerów mierzy
podział, nie treść. Reguła cięcia potrzebuje bramki na jedno i na drugie.**

### Bieg

Bieg `20260916T232336-n6` (`wspolne.dziennik_biegow` id 408): **192 akty, 667 jednostek**,
667 brzmień, pewność `rozbior-n6`. Precyzja reguły w dokładnie tej postaci, w jakiej wczytuje:
**0,9922 na 20 903 aktach z prawdą** (20 735 dokładnych, 4 pełne, 156 podciętych, 8 rozjazdów).
Cofnięcie: `naprawy.podjednostki_wstawione WHERE bieg='20260916T232336-n6'`.

Odrzuty do kolejki pod etapem `segmentacja-aktow-n6`: `n6-mniej-niz-dwie-jednostki` 13 434,
`n6-nie-ciag-1..k` 3 399, `przeplot-lamow-w-tresci` 107, `n6-ciag-w-zlej-kolejnosci` 75.

### Pagina małymi literami — sprawdzona, tu jej nie ma

Na prawie miejscowym powód „brak `Poz.` w tekście" okazał się fałszywy dla 58 % swoich członków:
pagina tam była, tylko złożona małymi literami albo z zerem zamiast O (`poz. 1498`, `p0z. 517`).
Sprawdzono, czy to samo psuje akty centralne — zdjęcie paginy poluzowano o wielkość liter oraz
o podmiany `O`→`0` i `Z`→`2`, po czym przemielono **39 496 aktów** bez jednostek i bez sygnału N6.

**Zmiana nie ruszyła ani jednego aktu.** Wada jest właściwością składu prawa miejscowego, nie
Dziennika Ustaw i Monitora Polskiego; żaden odrzut opisany w tym dokumencie na niej nie stoi.

## Stan kolejki po zawężeniu powodów

Tor tekstowy jest w obecnej postaci **wyczerpany**: z 62 437 aktów bez jednostek bramka
przepuszcza jeszcze 13. Wszystko, co dało się pociąć przy precyzji 0,9955, leży już w bazie
(7 648 aktów). Reszta stoi w `wspolne.kolejka_reczna` z powodem opisującym wadę materiału.

Powód `n6-numeracja-nieciagla` nazywał pre-filtr, nie wadę aktu, więc 22 816 pozycji stało
w kolejce bez informacji, czego naprawdę brakuje. Bieg
`baza/naprawy/26_zawezenie_powodow_kolejki.py` z 16.09.2026 dołożył każdej z nich drugi wpis
z powodem `n6-prefiltr/<powód bramki>` (zapis addytywny, wpis zastany nietknięty; cofnięcie:
`DELETE FROM wspolne.kolejka_reczna WHERE etap='segmentacja-aktow' AND powod LIKE 'n6-prefiltr/%'`):

| zawężony powód | aktów |
|---|---:|
| `n6-prefiltr/pierwszy-znacznik-nie-jest-1` | 10 885 |
| `n6-prefiltr/numeracja-nierosnaca-lub-restart` | 3 973 |
| `n6-prefiltr/bramka-przepuszcza-glowa-nieodcieta` | 3 441 |
| `n6-prefiltr/numeracja-nieciagla` | 2 174 |
| `n6-prefiltr/brak-znacznika` | 2 069 |
| pozostałe (mniej niż dwa znaczniki, litera, cudzy akt, pusty zakres) | 274 |

Ostatni wiersz wymaga komentarza: `bramka-przepuszcza-glowa-nieodcieta` to akty, dla których
bramka **daje wynik**, a mimo to nie wolno go wczytać — plik niesie głowę pozycji sąsiedniej,
a bramka bierze jej paragrafy za własne. To najgorszy możliwy kształt odrzutu, bo wygląda
jak sukces, i dlatego dostał własną nazwę.

Domknięcie tej grupy wymaga wiedzy, **gdzie akt się zaczyna i kończy na stronie Dziennika**.
Ani numeracja jednostek (0,42–0,75), ani ponowny OCR (1 akt na 24), ani kształt znacznika
(264 akty) tej wiedzy nie dają.

**Dla 5 780 aktów ta wiedza już jest.** Bieg `rozciecie-stron-dziennika-2026-09-17`
(`ROZCIECIE-STRON-DZIENNIKA.md`) rozciął strony na pozycje tam, gdzie granicę wydrukował
wydawca — pagina strony i samodzielny numer pozycji muszą powiedzieć to samo. Te akty nie
niosą już cudzego ogona, więc wracają do toru tekstowego jako materiał, a nie jako odrzut
`pierwszy-znacznik-nie-jest-1`. Pre-filtr N6 policzony na tekście sprzed rozcięcia ich nie
dotyczy: zawężony do rejestru `naprawy.sklad_strony_przed_20260917` przepuszcza 791 aktów
zamiast 18.

**Dwie zasady z tego biegu, ważne dla wszystkich:**

1. **Sprawdzian, który da się policzyć na każdym akcie, bije próbkę z prawdą.** Bramka
   „część zaczyna się od własnego znacznika" wychwyciła wadliwą warstwę na 5 aktach z 22,
   zanim pomiar precyzji zdążył cokolwiek pokazać — bo działa na całości, nie na próbce.
2. **Regułę, dla której nie ma dobrej miary własnej, mierzy się regułą już dowiedzioną.**
   Cięcie tytułem z metryki miało po dacie aktu precyzję 0,9947, a porównane z regułą
   znacznikową na 225 stronach, gdzie obie działają, dało zgodność **0,8133**. Miara własna
   przepuściłaby zmianę mylącą co piąty podział.
