# Kaskada filtrów zawężających wyszukiwanie — projekt

| | |
|---|---|
| Stan | projekt do rozstrzygnięcia przez Operatora |
| Data pomiarów | 16 września 2026 r. |
| Zakres | wyłącznie źródła prawa: `akty` (centralne), `prawo_miejscowe_budowa`, `prawo_ue_budowa`, `dzienniki_resortowe_budowa` |
| Podstawa | `dokumentacja/WYSZUKIWANIE-ZALOZENIA-OPERATORA.md`, rozdz. 2, 3 i 5 |
| Poza zakresem | orzecznictwo, tezy, autotezy, linie, komentarze, interpretacje |
| Zapytania odtwarzające pomiary | rozdział 9 |

Wszystkie liczby w tym dokumencie pochodzą z zapytań do bazy `lex` wykonanych
16.09.2026. Żadna nie jest oszacowaniem.

---

## 1. Streszczenie ustaleń

1. **Człon pierwszy (numer artykułu) działa i jest najsilniejszy** — ale tylko dla
   numerów wysokich. `art. 286` zawęża 370 675 artykułów do 70 (0,019 %),
   `art. 1` zawęża do 12 448 (3,36 %). Selektywność zależy od zapytania, nie od
   filtru.
2. **Człon drugi (rodzaj aktu) jest kompletny w aktach centralnych** — 164 434
   na 164 434 mają `akty.akt.typ`. W prawie miejscowym brakuje typu dla 229 605
   aktów, w prawie UE kolumna `rodzaj` jest pusta dla wszystkich 105 446 aktów
   (zastępuje ją `rodzaj_kod`, wypełniony w 100 %).
3. **Człon trzeci (tytuł artykułu) nie istnieje jako dana.** `akty.jednostka.tytul`
   jest wypełniony dla 51 183 jednostek z 1 963 633, czyli **2,61 %**, i nie jest
   tytułem: średnia długość 70 znaków, maksimum 1 322 znaki, 25 % wpisów kończy
   się kropką lub dwukropkiem. To **incipit** — pierwszy wiersz treści przepisu.
   Filtr po tym polu odsiałby po cichu 97,4 % materiału. **To jest dokładnie ta
   wada, którą projekt złapał sześciokrotnie 16.09.** Rekomendacja: człon trzeci
   zastąpić filtrem dziedziny (hasła wydawcy), a incipit przenieść do wektora.
4. **Kolejność podana przez Operatora nie realizuje celu, dla którego kaskada
   powstała.** Cel brzmi: „szukający w prawie karnym nie ma dostawać wyników
   z prawa cywilnego". Ani numer artykułu, ani rodzaj aktu dziedziny nie
   rozdzielają — po `art. 286` + `Ustawa` w zbiorze 39 kandydatów nadal stoją
   obok siebie ustawy karne, podatkowe i gospodarcze. Dziedzinę rozdziela
   wyłącznie hasło wydawcy: ten sam zbiór z hasłem `karne prawo` daje 4 wyniki.
   **Dziedzina musi być członem kaskady, a nie dodatkiem.**
5. **Filtry muszą być miękkie (odsiewające w dół rankingu), nie twarde
   (usuwające).** Byty bez wartości: 27 873 akty bez hasła wydawcy (66 084
   jednostek, 3,37 %), 109 426 aktów centralnych bez jednostek redakcyjnych,
   1 393 916 aktów miejscowych bez jednostek. Twardy filtr każdego z trzech
   członów usuwa je z wyszukiwania w całości.

---

## 2. Materiał — co w ogóle podlega kaskadzie

Indeks `wspolne.indeks` liczy 8 344 269 bytów. Do wyszukiwania w źródłach prawa
wchodzą z niego cztery rodzaje:

| Rodzaj bytu | Liczba | Ma numer jednostki | Ma rodzaj aktu | Ma dziedzinę wydawcy |
|---|---:|---|---|---|
| `jednostka` (art./§/ust./pkt/lit. aktów centralnych) | 1 963 633 | tak | dziedziczy z aktu | 96,63 % |
| `akt` (akt centralny jako całość) | 164 434 | nie | 100 % | 83,05 % |
| `akt_miejscowy` | 1 637 472 | częściowo | 85,98 % | brak |
| `akt_ue` | 105 446 | nie (brak jednostek w bazie) | `rodzaj_kod` 100 % | EuroVoc 94,96 % |
| `akt_resortowy` | 27 790 (tabela: 28 409) | nie | 74,54 % | brak |

Jednostki redakcyjne aktów centralnych, po poziomach:

| Poziom | Liczba | Z wypełnionym `tytul` |
|---|---:|---:|
| `pkt` | 594 591 | 0 |
| `ust` | 577 555 | 0 |
| `art` | 370 675 | 30 385 (8,20 %) |
| `par` | 297 677 | 20 798 (6,99 %) |
| `lit` | 123 135 | 0 |
| **razem** | **1 963 633** | **51 183 (2,61 %)** |

Prawo miejscowe: 29 669 587 jednostek redakcyjnych przy 1 290 023 aktach.
243 556 aktów miejscowych ma znacznik `podzial_redakcyjny = 'brak-z-natury-materialu'`,
a **103 893 nie ma ani jednostek, ani znacznika** — to materiał w toku cięcia,
nie rozstrzygnięty. Dla kaskady zachowuje się jak grupa bez podziału i musi być
obsłużony tak samo, inaczej wypadnie po cichu.

---

## 3. Człon pierwszy — numer artykułu

### Skąd bierzemy wartość

`akty.jednostka.numer_kanon` wraz z `akty.jednostka.poziom`. Numer jest zapisany
bez oznaczenia poziomu: `2`, `58a`, `130-133`. Poziom stoi w osobnej kolumnie,
więc `art. 5` i `§ 5` są rozróżnialne. Postać ludzka („art. 49") jest w
`oznaczenie`, wypełnionym dla 1 963 633 jednostek, czyli 100 %.

Postać numeru na poziomach `art` i `par` (668 352 jednostki):

| Postać | Liczba |
|---|---:|
| same cyfry (`286`) | 589 252 |
| cyfry z literą (`58a`, `22c`) | 53 806 |
| zakres (`130-133`) | 1 291 |

Zakresy są rzadkie, ale filtr równościowy ich nie znajdzie — zapytanie „art. 131"
nie trafi w jednostkę `130-133`. Dopasowanie musi obejmować zakres, inaczej 1 291
jednostek jest nieosiągalnych.

### Ile bytów ma wartość

| Byt | Ma numer jednostki | Nie ma |
|---|---:|---:|
| jednostki aktów centralnych | 1 963 633 | 0 |
| akty centralne jako całość | 55 008 (mają choć jedną jednostkę) | **109 426** |
| akty miejscowe | 1 290 023 | **347 449** |
| akty UE | 0 | 105 446 |
| akty resortowe | 0 | 27 790 |

### Selektywność — zmierzona

11 476 różnych numerów artykułu, mediana krotności **1**, średnia 32,3, maksimum
12 448.

| Zapytanie | Kandydatów | Udział w 370 675 |
|---|---:|---:|
| `art. 1` | 12 448 | 3,36 % |
| `art. 2` | 12 423 | 3,35 % |
| `art. 10` | 5 787 | 1,56 % |
| `art. 286` | 70 | 0,019 % |

Wniosek: to najsilniejszy człon kaskady, ale **jego siła jest odwrotnie
proporcjonalna do popularności numeru**, a numery popularne (1–15, razem
109 470 jednostek, 29,5 % korpusu artykułów) to właśnie przepisy ogólne, definicje
i zakresy stosowania, o które użytkownik pyta najczęściej.

### Zachowanie wobec bytów bez wartości

Filtr twardy usuwa 109 426 aktów centralnych, 347 449 miejscowych, 105 446
unijnych i 27 790 resortowych — **590 111 bytów, w tym cała grupa „bez podziału
z natury materiału", którą Operator wskazał jako niedopuszczalną do utraty**
(rozdz. 5 założeń).

**Rozstrzygnięcie:** filtr uruchamia się **tylko wtedy, gdy zapytanie zawiera
numer jednostki**. Bez numeru w zapytaniu człon jest przezroczysty. Gdy numer
jest, byty bez podziału redakcyjnego nie są usuwane — wchodzą do wyniku jako
**akt w całości**, w osobnej warstwie rankingu pod dopasowaniami artykułowymi.
Szczegół w rozdziale 7.

---

## 4. Człon drugi — rodzaj aktu prawnego

### Skąd bierzemy wartość

| Skład | Kolumna | Wypełnione | Puste |
|---|---|---:|---:|
| akty centralne | `akty.akt.typ` (słownik `/eli/types`) | 164 434 (100 %) | 0 |
| prawo miejscowe | `prawo_miejscowe_budowa.akt_miejscowy.typ` | 1 407 867 (85,98 %) | **229 605** |
| prawo UE | `prawo_ue_budowa.akt_ue.rodzaj_kod` | 105 446 (100 %) | 0 |
| prawo UE | `prawo_ue_budowa.akt_ue.rodzaj` (nazwa słowna) | **0** | 105 446 |
| dzienniki resortowe | `dzienniki_resortowe_budowa.akt_resortowy.typ` | 21 176 (74,54 %) | **7 233** |

Rozkład w aktach centralnych (40 wartości, pierwsze siedem to 96 % zasobu):

| Typ | Liczba | Udział |
|---|---:|---:|
| Rozporządzenie | 66 883 | 40,7 % |
| Obwieszczenie | 19 011 | 11,6 % |
| Zarządzenie | 18 843 | 11,5 % |
| Postanowienie | 17 161 | 10,4 % |
| Uchwała | 13 937 | 8,5 % |
| Ustawa | 9 952 | 6,1 % |
| Oświadczenie rządowe | 6 534 | 4,0 % |

### Selektywność — zmierzona

Filtr jest **słaby**. Najczęstsza wartość obejmuje 40,7 % zasobu; najbardziej
pożądana przez użytkownika („Ustawa") zostawia 6,1 % aktów, ale te akty niosą
nieproporcjonalnie dużo jednostek. Na zbiorze `art. 286`: 70 → 39 przy typie
`Ustawa`, czyli zawężenie o 44 %.

Dodanie `w_mocy = true` zawęża 39 → 31, dalsze 21 %. W całej bazie 80 031 aktów
jest w mocy, 84 403 uchylonych — sam ten warunek dzieli zasób prawie na pół
i jest tańszy niż filtr rodzaju.

### Zachowanie wobec bytów bez wartości

Dla aktów centralnych problem nie istnieje (0 pustych). Twardy filtr na prawie
miejscowym usuwa 229 605 aktów, na resortowych 7 233. Prawo UE przy filtrze po
kolumnie `rodzaj` (a nie `rodzaj_kod`) traci **cały skład, 105 446 aktów** — to
gotowa pułapka: kolumna istnieje, zapytanie się wykona, wynik będzie pusty
i nikt tego nie zauważy.

**Rozstrzygnięcie:** filtr uruchamia się wyłącznie na jawny wybór użytkownika
(„tylko ustawy"), a byty bez wartości typu mają być pokazywane jako osobna
pozycja listy rodzajów („rodzaj nieustalony — 229 605"), a nie pomijane milcząco.
Dla prawa UE wiążącą kolumną jest `rodzaj_kod`; `rodzaj` do uzupełnienia albo do
usunięcia.

---

## 5. Człon trzeci — tytuł artykułu, i dlaczego go nie ma

### Pomiar

`akty.jednostka.tytul` wypełniony jest dla **51 183 z 1 963 633 jednostek (2,61 %)**
i wyłącznie na poziomach `art` (30 385) i `par` (20 798). Poziomy `ust`, `pkt`
i `lit` mają zero wypełnień.

Zawartość pola, zmierzona:

| Miara | `art` | `par` |
|---|---:|---:|
| średnia długość | 70 znaków | 72 znaki |
| maksimum | 1 322 znaki | 281 znaków |
| minimum | 1 znak | 1 znak |
| kończy się kropką, dwukropkiem lub przecinkiem | 7 755 (25,5 %) | 7 214 (34,7 %) |
| do 60 znaków | 12 601 (41,5 %) | 8 975 (43,2 %) |

Przykłady z bazy, bez zmian:

- `art. 49` → „Minister właściwy do spraw zdrowia w porozumieniu z Ministrem Sprawiedliwości określi, w drodze rozporządzenia:"
- `art. 56` → „Ustawa wchodzi w życie po upływie trzech miesięcy od dnia ogłoszenia9)."
- `art. 63e` → „Ilekroć w rozdziale jest mowa o:"

To nie są tytuły. To pierwszy wiersz treści przepisu — **incipit**. Przyczyna
jest rzeczowa i nieusuwalna: **polska technika prawodawcza nie nadaje artykułom
tytułów.** Tytuły noszą jednostki systematyzujące (dział, rozdział, oddział),
a nie artykuły. Pole z tytułem artykułu można wypełnić tylko wtedy, gdy się go
wymyśli — a to jest zakazane przez `dokumentacja/KLASYFIKACJA-AKTOW.md`.

### Konsekwencja dla kaskady

Filtr „tytuł artykułu" w postaci twardej zostawia 51 183 jednostki z 1 963 633
i **usuwa 1 912 450 (97,39 %) bez komunikatu**. Jest to ten sam wzorzec wady, co
sześć biegów z 16.09: warunek się wykonuje, wynik jest niepusty, materiał znika.

### Co postawić na tym miejscu

Trzeci człon ma realizować cel Operatora: „szukający w prawie karnym nie ma
dostawać wyników z prawa cywilnego". Tytuł przepisu tego nie robi nawet tam,
gdzie istnieje. Robi to dziedzina.

**Rozstrzygnięcie proponowane:** trzecim członem jest **dziedzina — hasła
przedmiotowe wydawcy**; incipit przechodzi do tekstu wektora (rozdz. 8), gdzie
jest użyteczny i gdzie jego brak nie usuwa bytu.

---

## 6. Dziedzina — czym naprawdę filtrujemy prawo karne od cywilnego

### Stan zasobu

| Miara | Wartość |
|---|---:|
| haseł w słowniku wydawcy (`wspolne.haslo_przedmiotowe`) | 2 476 |
| powiązań akt–hasło (`akty.akt_haslo`) | 362 516 |
| aktów z co najmniej jednym hasłem | 136 561 (83,05 %) |
| **aktów bez żadnego hasła** | **27 873 (16,95 %)** |
| średnio haseł na akt | 2,65 (maks. 107) |
| jednostek redakcyjnych bez dziedziny | 66 084 (3,37 % korpusu jednostek) |

Rozdźwięk między 16,95 % aktów a 3,37 % jednostek jest istotny: **akty bez hasła
to głównie akty bez treści redakcyjnej.** Największe grupy bez hasła:

| Typ | Bez hasła | W tym w mocy |
|---|---:|---:|
| Zarządzenie | 9 159 | 223 |
| Uchwała | 7 094 | 3 660 |
| Rozporządzenie | 4 925 | 453 |
| Postanowienie | 2 365 | 2 338 |
| Obwieszczenie | 1 187 | 99 |
| Ustawa | **616** | **100** |

616 ustaw bez klasyfikacji wydawcy, w tym 100 w mocy, to nie jest wielkość, którą
wolno stracić w filtrze.

### Czy hasła układają się w dziedziny prawa

**Nie. Słownik jest płaski** — `/eli/keywords` zwraca 2 476 nazw bez grup
i bez nadrzędności. Trzydzieści pięć haseł ma postać nazwy gałęzi, ale pomiar
pokazuje, że **one też nie są gałęziami**:

| Hasło | Aktów |
|---|---:|
| celne prawo | 2 519 |
| karne prawo | 1 367 |
| bankowe prawo | 1 285 |
| prawo o ruchu drogowym | 1 081 |
| lotnicze prawo | 920 |
| cywilne prawo | 792 |
| prawo pracy | 745 |

Gdyby to były gałęzie, prawo cywilne nie byłoby trzykrotnie mniejsze od celnego.
Te hasła oznaczają **konkretną ustawę o tej nazwie** (Prawo celne, Prawo bankowe)
wraz z jej satelitami, nie gałąź systemu prawa. Razem niosą je 18 738 aktów,
czyli 11,4 % zasobu.

**Wniosek: warstwy „gałąź prawa" nie da się wyprowadzić z haseł wydawcy.**
Zgadza się to z ustaleniem `KLASYFIKACJA-AKTOW.md` i z wycofaniem własnego
słownika 73 dziedzin.

### Jak zbudować warstwę dziedzin nie wymyślając słownika — trzy drogi

Żadnej nie wolno wdrożyć bez decyzji Operatora, bo każda wprowadza źródło
zewnętrzne. Podane w kolejności od najmniejszego ryzyka interpretacji:

**Droga A — EuroVoc jako szkielet, hasła wydawcy jako liście.**
EuroVoc jest hierarchiczny (21 dziedzin, 127 mikrotezaurusów), urzędowy,
polskojęzyczny, wydany przez Urząd Publikacji UE. Mamy go już w bazie: 650 076
deskryptorów przy 100 127 aktach UE (94,96 % składu unijnego). Warstwę buduje się
raz, mapując 2 476 haseł wydawcy na deskryptory EuroVoc po nazwie, a wyżej
dziedziczy się gotową hierarchię EuroVoc. Zaleta: klasyfikacja pozostaje cudza na
obu piętrach, a prawo UE wchodzi do tej samej kaskady bez osobnego traktowania.
Koszt: mapowanie 2 476 pozycji jest naszą czynnością i wymaga progu pewności oraz
kolejki ręcznej dla niedopasowanych.

**Droga B — dział administracji rządowej.** Ustawa o działach administracji
rządowej wymienia zamkniętą listę ok. 39 działów (sprawiedliwość, finanse
publiczne, budownictwo, zdrowie…). Jest to podział urzędowy, ustawowy, po polsku,
i przystaje do organu wydającego rozporządzenia — organ wprost odpowiada działowi.
Zaleta: dla 66 883 rozporządzeń dziedzina wynika z organu wydającego, nie
z naszej interpretacji. Wada: nie jest podziałem na gałęzie prawa; ustawy i akty
sprzed 1997 r. nie mają czym być przypisane.

**Droga C — brak warstwy wyższej.** Filtrem dziedziny pozostaje płaskie hasło
wydawcy, a użytkownik wybiera hasło z podpowiadanej listy. Zero ryzyka
interpretacji, zero kosztu. Wada: użytkownik pytający „prawo karne" nie dostaje
jednego przycisku, tylko musi trafić w hasło; a cel Operatora zostaje spełniony
tylko wtedy, gdy zapyta hasłem, które istnieje.

### Składy bez haseł ELI

| Skład | Aktów | Klasyfikacja wydawcy | Co jest zamiast |
|---|---:|---|---|
| prawo miejscowe | 1 637 472 | brak | `przedmiot` (1 595 076 = 97,41 %), `organ_id`, `jednostka_teryt`, `poziom_obowiazywania` |
| prawo UE | 105 446 | **EuroVoc, 650 076 deskryptorów przy 100 127 aktach** | — |
| dzienniki resortowe | 28 409 | brak | `publikator_id` (resort wydający, 100 %), `tytul` (93,37 %) |

Prawo UE jest jedynym z tych trzech, który ma pełnoprawną klasyfikację wydawcy —
i to hierarchiczną, czego akty centralne nie mają. Prawo miejscowe i dzienniki
resortowe dziedziny nie mają i mieć nie będą; dla nich filtrem pierwszego rzędu
jest **terytorium** (miejscowe) i **resort** (resortowe), nie dziedzina. To osobna
oś, nie brak wartości w tej samej osi — i tak ma być pokazana użytkownikowi.

---

## 7. Kolejność kaskady — pomiar i rozstrzygnięcie

### Co zmierzono

Zapytanie wzorcowe „art. 286" (przestępstwo oszustwa — numer wysoki, użytkownik
zna go z praktyki), zbiór wyjściowy 370 675 artykułów:

| Krok | Zostaje | Zawężenie w tym kroku |
|---|---:|---:|
| numer artykułu = 286 | 70 | −99,981 % |
| + rodzaj aktu = Ustawa | 39 | −44,3 % |
| + w mocy | 31 | −20,5 % |
| + hasło `karne prawo` | **4** | −87,1 % |

Ten sam zbiór po samym numerze rozkłada się na typy: Ustawa 39, Obwieszczenie 26,
Umowa międzynarodowa 5. Bez hasła w tym zbiorze nie ma **żadnego** artykułu
(`bez_zadnego_hasla = 0`).

Zapytanie kontrolne „art. 1" (numer popularny), ten sam zbiór wyjściowy:

| Krok | Zostaje |
|---|---:|
| numer artykułu = 1 | 12 448 |
| + rodzaj aktu = Ustawa | 9 338 |
| w zbiorze wyjściowym: bez żadnego hasła | 414 |

### Odczytanie

1. **Numer artykułu należy na pierwszym miejscu i pomiar to potwierdza** — przy
   numerze wysokim odsiewa 99,98 % jednym warunkiem, przy zerowym ryzyku
   (numer jest daną twardą, wpisaną przez wydawcę, wypełnioną w 100 % jednostek).
   Kolejność Operatora w tym punkcie jest **potwierdzona liczbami**.
2. **Rodzaj aktu jest najsłabszym z trzech członów** (−44 % na zbiorze wzorcowym,
   −25 % na kontrolnym) i **niesie ryzyko odsiania trafnego wyniku**: w zbiorze
   art. 286 odpada 26 obwieszczeń, a obwieszczenie to urzędowy tekst jednolity —
   czyli najczęściej właśnie to brzmienie, którego użytkownik szuka. Filtr
   „Ustawa" wycina tekst jednolity ustawy. To wada, nie zaleta.
3. **Dziedzina jest jedynym członem, który realizuje cel kaskady** (−87 % i to
   akurat na osi karne/cywilne) i **jedynym, który ma ryzyko cichej utraty**
   (16,95 % aktów bez hasła).

### Kolejność proponowana

```
numer jednostki  →  dziedzina (hasło wydawcy)  →  rodzaj aktu / stan mocy
```

Zamiana miejscami członu drugiego i trzeciego, plus zastąpienie „tytułu
przepisu" dziedziną. Uzasadnienie liczbowe: silniejsze zawężenie stoi wcześniej
(87 % przed 44 %), a człon najbardziej ryzykowny dla trafności — rodzaj aktu,
który wycina teksty jednolite — stoi na końcu, gdzie użytkownik widzi skutek jego
włączenia na małym zbiorze i może go zdjąć.

Człon drugi (dziedzina) jest **miękki**: nie usuwa bytów bez hasła, tylko
przesuwa je pod dopasowania z hasłem, z widoczną etykietą „bez klasyfikacji
wydawcy". Przy 4 wynikach z hasłem `karne prawo` i 0 bez hasła w tym zbiorze koszt
miękkości wynosi zero; przy `art. 1` doważa 414 jednostek zamiast je wyrzucić.

### Reguła nadrzędna kaskady

**Żaden człon nie jest domyślnie włączony.** Każdy uruchamia się dopiero wtedy,
gdy zapytanie albo użytkownik podał wartość. Każdy, gdy działa, pokazuje przy
sobie licznik „w tym bez wartości: N" i pozwala je włączyć z powrotem jednym
kliknięciem. Ta reguła jest wykonaniem ustalenia z 16.09 (spis otwartych pozycji
skasowany 18.09 jako zastąpiony przez `DOMKNIECIE-ZRODEL-20260918.md`):
cisza nie jest dowodem powodzenia.

---

## 8. Co trafia do wektora

Założenie Operatora: wektor niesie słowa kluczowe, nie treść. Model BGE-M3 przez
ONNX, okno 128 tokenów.

### Skład tekstu osadzenia — jednostka redakcyjna aktu centralnego

| Pole | Źródło | Pokrycie | Uzasadnienie |
|---|---|---:|---|
| rodzaj aktu | `akty.akt.typ` | 100 % | odróżnia ustawę od rozporządzenia w samym wektorze, gdy filtr rodzaju jest wyłączony |
| nazwa aktu | `akty.akt.skrot`, w braku `left(akty.akt.tytul, 90)` | 995 skrótów, tytuł 100 % | „Kodeks karny" jest słowem kluczowym, jakim użytkownik pyta; pełny tytuł (średnio 179 znaków) zjadłby okno |
| nazwa potoczna | `akty.akt.nazwa_potoczna` | częściowa | użytkownik pyta „ustawa antyprzemocowa", nie oznaczeniem publikacyjnym |
| oznaczenie jednostki | `akty.jednostka.oznaczenie` | 100 % | „art. 286" jest w pytaniu użytkownika dosłownie |
| hasła wydawcy | `akty.akt_haslo` → `wspolne.haslo_przedmiotowe.nazwa` | 96,63 % jednostek, śr. 2,65 hasła, śr. 22 znaki | **to są słowa kluczowe w rozumieniu Operatora** — urzędowe, nie nasze; niosą dziedzinę do wektora, więc dają trafność także tam, gdzie filtr dziedziny jest wyłączony |
| incipit przepisu | `akty.jednostka.tytul` | 2,61 % | jedyne miejsce, gdzie to pole ma sens: obecne — wzbogaca, nieobecne — nie usuwa bytu; przycięte do 120 znaków |

Nie wchodzi do wektora: pełna treść przepisu (`akty.brzmienie.tekst`, 2 262 721
brzmień, średnio 826 znaków, mediana 254) — sprzeczne z założeniem Operatora
i nie mieści się w oknie 128. Nie wchodzi też data, adres publikacyjny ani numer
DanacoLex — to dane do filtrowania i do wyświetlenia, nie do porównywania
znaczeń.

### Długość — zmierzona na próbce 300 losowych jednostek poziomu `art` i `par`

| Wariant | Średnio | Minimum | Maksimum |
|---|---:|---:|---:|
| z incipitem (120 znaków) | **209 znaków** | 59 | 1 264 |
| bez incipitu | 193 znaki | — | 758 |

209 znaków polszczyzny to rząd 70–90 tokenów BGE-M3 — mieści się w oknie 128
z zapasem. Maksimum 1 264 znaki pochodzi od aktów z 107 hasłami; wymaga
obcięcia listy haseł do pierwszych ośmiu, co utrzyma maksimum poniżej 400 znaków.

### Byty pozostałe

| Byt | Tekst osadzenia |
|---|---|
| akt centralny bez jednostek | rodzaj + tytuł (do 160 znaków) + nazwa potoczna + hasła |
| akt miejscowy | rodzaj + `przedmiot` (97,41 %) + nazwa organu + nazwa jednostki terytorialnej |
| akt UE | `rodzaj_kod` + tytuł + deskryptory EuroVoc (śr. 6,5 na akt) |
| akt resortowy | rodzaj + tytuł (93,37 %) + nazwa publikatora resortowego |

---

## 9. Materiał bez podziału redakcyjnego

### Rozmiar

| Grupa | Liczba | Stan rozpoznania |
|---|---:|---|
| akty centralne bez jednostek — rozstrzygnięte pomiarem jako „nie mają czego ciąć" | 26 134 | zamknięte (`SEGMENTACJA-AKTOW-CENTRALNYCH.md`) |
| akty centralne bez jednostek — razem w bazie | **109 426** | w toku (grupa `§`, 59 236, biegnie) |
| akty miejscowe ze znacznikiem `brak-z-natury-materialu` | 243 556 | zamknięte |
| akty miejscowe bez jednostek i **bez znacznika** | **103 893** (rośnie w trakcie biegów) | **nierozstrzygnięte** |
| akty UE | 105 446 | jednostek w bazie nie ma wcale |
| akty resortowe | 27 790 | jednostek w bazie nie ma wcale |

Uwaga do rachunku: liczby 26 134 i 243 556 z założeń Operatora dotyczą materiału
**rozstrzygniętego**. Faktyczna liczba bytów, które dziś nie mają jednostki, jest
znacznie większa — 109 426 aktów centralnych i 347 449 miejscowych. Kaskada musi
obsłużyć tę większą liczbę, bo materiał w toku cięcia jest dziś tak samo
niewidoczny jak materiał bez podziału z natury.

### Rozstrzygnięcie

**Jednostką wyszukiwania jest byt indeksu, nie jednostka redakcyjna.** Każdy
wiersz `wspolne.indeks` — czy jest jednostką, czy całym aktem — ma własny numer
DanacoLex, własny wektor i własne miejsce w wyniku. Akt bez podziału wchodzi do
wyszukiwania **jako akt**, nie jako akt pozbawiony artykułów.

Z tego wynikają trzy reguły:

1. **Człon „numer jednostki" nie usuwa bytów, które jednostek nie mają.** Gdy
   zapytanie zawiera numer, byty bez podziału trafiają do drugiej warstwy wyniku
   („akty bez podziału redakcyjnego, dopasowane treścią — N"), widocznej
   i rozwijalnej, nie odrzuconej. Gdy zapytanie numeru nie zawiera, obie warstwy
   są równorzędne.
2. **Znacznik musi być jawny i rozróżniać dwa stany.** Dziś
   `prawo_miejscowe_budowa.akt_miejscowy.podzial_redakcyjny` ma tylko wartość
   `brak-z-natury-materialu` (243 556) albo NULL (1 393 916), a NULL łączy dwa
   różne stany: „nie ma czego ciąć" i „jeszcze nie pocięto". Do rozróżnienia
   potrzebna jest trzecia wartość (`w-toku` / `nie-oceniono`) albo pomiar
   domykający 103 893 akty. Bez tego interfejs nie ma czym uczciwie opisać
   drugiej warstwy. W aktach centralnych odpowiednika tej kolumny **nie ma
   w ogóle** — jest do założenia.
3. **Ranking, nie filtr.** Akt bez podziału konkuruje z artykułem na tej samej
   liście, z niższą wagą wyjściową, a nie przez wykluczenie. Jest to ta sama
   zasada, którą `DRZEWO-AKTOW-PRAWNYCH.md` przyjął dla satelitów: „satelita nie
   stoi w śmietniku — wisi pod ustawą, której dotyczy".

---

## 10. Zapytania, którymi to zmierzono

Połączenie:

```bash
cd /danaco-server/danaco-projects/danaco-lex
export PATH=/danaco-server/danaco-services/postgresql/app/bin:$PATH
export LD_LIBRARY_PATH=/danaco-server/danaco-services/postgresql/app/usr/lib/x86_64-linux-gnu
export DANACO_LEX_DSN="postgresql://lex_budowa:$(sudo cat /etc/danaco/secrets/danaco-lex/lex-build.password)@127.0.0.1:5432/lex"
psql "$DANACO_LEX_DSN" -X -f dokumentacja/pomiary-architektury/kaskada-filtrow.sql
```

### 10.1 Stan haseł wydawcy

```sql
SELECT count(*) FROM wspolne.haslo_przedmiotowe;                   -- 2 476
SELECT count(*) AS powiazan, count(DISTINCT akt_id) AS aktow
  FROM akty.akt_haslo;                                             -- 362 516 / 136 561
SELECT count(*) AS bez_hasla FROM akty.akt a
 WHERE NOT EXISTS (SELECT 1 FROM akty.akt_haslo h WHERE h.akt_id = a.id);  -- 27 873
SELECT round(avg(n),2), max(n) FROM (
  SELECT akt_id, count(*) n FROM akty.akt_haslo GROUP BY 1) t;     -- 2,65 / 107
```

### 10.2 Akty bez hasła — struktura grupy

```sql
SELECT a.typ, count(*) n, count(*) FILTER (WHERE a.w_mocy) w_mocy
  FROM akty.akt a
 WHERE NOT EXISTS (SELECT 1 FROM akty.akt_haslo ah WHERE ah.akt_id = a.id)
 GROUP BY 1 ORDER BY 2 DESC;
```

### 10.3 Jednostki bez dziedziny

```sql
SELECT count(*) AS jedn_bez_dziedziny,
       round(100.0*count(*)/(SELECT count(*) FROM akty.jednostka), 2) AS proc
  FROM akty.jednostka j
 WHERE NOT EXISTS (SELECT 1 FROM akty.akt_haslo ah WHERE ah.akt_id = j.akt_id);
                                                                   -- 66 084 / 3,37 %
```

### 10.4 Hasła o postaci nazwy gałęzi

```sql
SELECT h.nazwa, count(*) n
  FROM wspolne.haslo_przedmiotowe h
  JOIN akty.akt_haslo ah ON ah.haslo_id = h.id
 WHERE h.nazwa LIKE '% prawo' OR h.nazwa LIKE 'prawo %'
 GROUP BY 1 ORDER BY 2 DESC;                                       -- 35 haseł
```

### 10.5 Człon pierwszy — numer jednostki

```sql
SELECT poziom, count(*),
       count(*) FILTER (WHERE tytul IS NOT NULL AND tytul <> '') AS z_tytulem
  FROM akty.jednostka GROUP BY 1 ORDER BY 2 DESC;

WITH t AS (SELECT numer_kanon, count(*) n
             FROM akty.jednostka WHERE poziom = 'art' GROUP BY 1)
SELECT count(*) AS roznych, sum(n) AS razem, round(avg(n),1) AS sr,
       percentile_disc(0.5) WITHIN GROUP (ORDER BY n) AS mediana, max(n) AS maks
  FROM t;                                                          -- 11 476 / 370 675 / 32,3 / 1 / 12 448

SELECT count(*) FILTER (WHERE numer_kanon ~ '^[0-9]+$')              AS czyste_cyfry,
       count(*) FILTER (WHERE numer_kanon ~ '^[0-9]+[a-ząćęłńóśźż]+$') AS z_litera,
       count(*) FILTER (WHERE numer_kanon ~ '-')                      AS zakres
  FROM akty.jednostka WHERE poziom IN ('art','par');               -- 589 252 / 53 806 / 1 291
```

### 10.6 Człon trzeci — dowód, że `tytul` to incipit

```sql
SELECT poziom, count(*) n, round(avg(length(tytul))) sr,
       min(length(tytul)) mn, max(length(tytul)) mx,
       count(*) FILTER (WHERE length(tytul) <= 60)   AS do60,
       count(*) FILTER (WHERE tytul ~ '[.:;,]$')     AS konczy_interpunkcja
  FROM akty.jednostka
 WHERE tytul IS NOT NULL AND tytul <> ''
 GROUP BY 1;                                        -- art: 30 385/70/1/1322/12 601/7 755

SELECT oznaczenie, tytul FROM akty.jednostka
 WHERE poziom = 'art' AND tytul IS NOT NULL AND tytul <> '' LIMIT 8;
```

### 10.7 Kaskada — zbiór wzorcowy i kontrolny

```sql
WITH kand AS (
  SELECT j.id, a.id AS akt_id, a.typ, a.w_mocy
    FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
   WHERE j.poziom = 'art' AND j.numer_kanon = '286')
SELECT (SELECT count(*) FROM kand)                             AS po_numerze,
       (SELECT count(*) FROM kand WHERE typ = 'Ustawa')        AS po_rodzaju,
       (SELECT count(*) FROM kand WHERE typ = 'Ustawa' AND w_mocy) AS po_w_mocy,
       (SELECT count(*) FROM kand k WHERE k.typ = 'Ustawa' AND EXISTS (
          SELECT 1 FROM akty.akt_haslo ah
            JOIN wspolne.haslo_przedmiotowe h ON h.id = ah.haslo_id
           WHERE ah.akt_id = k.akt_id AND h.nazwa = 'karne prawo')) AS po_hasle_karne,
       (SELECT count(*) FROM kand k WHERE NOT EXISTS (
          SELECT 1 FROM akty.akt_haslo ah WHERE ah.akt_id = k.akt_id)) AS bez_hasla;
                                                    -- 70 / 39 / 31 / 4 / 0
```

Wariant kontrolny: ta sama kwerenda z `numer_kanon = '1'` → 12 448 / 9 338 / — / — / 414.

### 10.8 Składy pozostałe

```sql
SELECT count(*), count(*) FILTER (WHERE typ IS NOT NULL)                AS z_typem,
       count(*) FILTER (WHERE przedmiot IS NOT NULL AND przedmiot <> '') AS z_przedmiotem,
       count(*) FILTER (WHERE podzial_redakcyjny IS NOT NULL)           AS z_podzialem
  FROM prawo_miejscowe_budowa.akt_miejscowy;        -- 1 637 472 / 1 407 867 / 1 595 076 / 243 556

SELECT count(*) AS ani_jedno FROM prawo_miejscowe_budowa.akt_miejscowy a
 WHERE podzial_redakcyjny IS NULL AND NOT EXISTS (
   SELECT 1 FROM prawo_miejscowe_budowa.jednostka_redakcyjna j WHERE j.akt_id = a.id);
                                                    -- 103 893 (16.09, wartosc ruchoma: petla ciecia biegnie)

SELECT count(*), count(*) FILTER (WHERE rodzaj IS NOT NULL)     AS z_rodzajem,
       count(*) FILTER (WHERE rodzaj_kod IS NOT NULL)           AS z_kodem
  FROM prawo_ue_budowa.akt_ue;                      -- 105 446 / 0 / 105 446

SELECT count(*), count(DISTINCT akt_id) FROM prawo_ue_budowa.deskryptor_eurovoc;
                                                    -- 650 076 / 100 127

SELECT count(*), count(*) FILTER (WHERE typ IS NOT NULL) AS z_typem,
       count(*) FILTER (WHERE tytul IS NOT NULL)         AS z_tytulem
  FROM dzienniki_resortowe_budowa.akt_resortowy;    -- 28 409 / 21 176 / 26 524
```

### 10.9 Długość tekstu wektora

```sql
WITH p AS (
  SELECT a.typ, coalesce(a.skrot, left(a.tytul,90)) AS nazwa, j.oznaczenie,
         left(coalesce(j.tytul,''),120) AS incipit,
         (SELECT string_agg(h.nazwa, ', ')
            FROM akty.akt_haslo ah
            JOIN wspolne.haslo_przedmiotowe h ON h.id = ah.haslo_id
           WHERE ah.akt_id = a.id) AS hasla
    FROM akty.jednostka j JOIN akty.akt a ON a.id = j.akt_id
   WHERE j.poziom IN ('art','par')
   ORDER BY random() LIMIT 300)
SELECT round(avg(length(typ||' '||nazwa||' '||oznaczenie||' '||incipit||' '||coalesce(hasla,'')))) AS sr,
       min(length(typ||' '||nazwa||' '||oznaczenie||' '||incipit||' '||coalesce(hasla,'')))        AS mn,
       max(length(typ||' '||nazwa||' '||oznaczenie||' '||incipit||' '||coalesce(hasla,'')))        AS mx
  FROM p;                                           -- 209 / 59 / 1 264 (probka losowa, wynik waha sie ok. +/-5 znakow)
```

---

## 11. Rzeczy wymagające decyzji Operatora

1. **Czy trzecim członem kaskady ma być dziedzina zamiast tytułu przepisu?**
   Tytuł artykułu istnieje dla 2,61 % jednostek i nie jest tytułem, tylko
   pierwszym wierszem treści — polskie ustawy artykułów nie tytułują. Filtr po
   nim usuwa 1 912 450 jednostek. Tak / nie.

2. **Czy kolejność ma być zmieniona z `numer → rodzaj → dziedzina` na
   `numer → dziedzina → rodzaj`?** Pomiar: dziedzina zawęża o 87 %, rodzaj
   o 44 %. Tak / nie.

3. **Którą drogą budujemy warstwę „gałąź prawa" nad płaskimi hasłami wydawcy?**
   A — mapowanie haseł na hierarchię EuroVoc (mamy ją w bazie, 650 076
   deskryptorów). B — dział administracji rządowej wyprowadzony z organu
   wydającego. C — żadna, użytkownik wybiera hasło z listy 2 476.
   A / B / C.

4. **Czy filtr rodzaju aktu ma domyślnie wyłączać obwieszczenia?**
   Obwieszczenie to urzędowy tekst jednolity, czyli zwykle brzmienie, którego
   użytkownik szuka. W zbiorze art. 286 filtr „Ustawa" wycina 26 obwieszczeń
   z 70 trafień. Wyłączać / nie wyłączać.

5. **Czy wolno założyć kolumnę `podzial_redakcyjny` dla aktów centralnych
   i trzecią wartość `w-toku` dla miejscowych?** Dziś NULL łączy „nie ma czego
   ciąć" z „jeszcze nie pocięto" — 103 893 akty miejscowe są w tym stanie
   nierozróżnialne. Bez tego interfejs nie ma czym opisać drugiej warstwy
   wyniku. Tak / nie.

6. **Czy 616 ustaw bez hasła wydawcy (w tym 100 w mocy) zostaje bez dziedziny,
   czy idzie do kolejki ręcznej?** Zgadywanie klasyfikacji jest zakazane; kolejka
   ręczna oznacza decyzję człowieka, nie reguły. Zostawić / kolejka.

7. **Czy kolumna `prawo_ue_budowa.akt_ue.rodzaj` ma być uzupełniona ze słownika
   CELEX, czy usunięta?** Jest pusta dla wszystkich 105 446 aktów przy
   `rodzaj_kod` wypełnionym w 100 % — pusta kolumna obok pełnej jest pułapką na
   filtr, który wykona się bez błędu i zwróci zero. Uzupełnić / usunąć.

8. **Czy lista haseł w tekście wektora ma być obcięta do ośmiu pozycji?**
   Akty z 107 hasłami rozdymają tekst osadzenia do 1 264 znaków przy średniej
   209 i oknie 128 tokenów. Obciąć / nie obcinać.
