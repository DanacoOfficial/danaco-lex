# Prawo miejscowe — plan wprowadzenia do bazy LEX

Zlecenie: wyciągnąć tekst z dzienników urzędowych województw, skasować PDF-y,
poukładać wszystko według podziału terytorialnego tak, żeby dało się klikać
po województwach, powiatach, gminach i miejscowościach, i wpiąć to do bazy.

Stan na 15.09.2026. Wykonawca: agent prowadzący całość, od początku do końca.

---

## Co leży na dysku

165 428 plików PDF w `zrodla/01-akty-prawne/lokalne/`, 302 GB, roczniki 2022–2026.

Sprawdziłem trzydzieści losowych plików: **wszystkie mają warstwę tekstową**.
OCR jest niepotrzebny, wystarczy `pdftotext`. Trzydzieści plików schodzi w 3 sekundy
na jednym rdzeniu, średnio dziewięć stron na akt.

Nagłówek pierwszej strony niesie komplet metadanych. Przykład prawdziwego aktu:

```
DZIENNIK URZĘDOWY WOJEWÓDZTWA MAŁOPOLSKIEGO
Kraków, dnia 2 kwietnia 2026 r.
Poz. 1932
UCHWAŁA NR XXIV/293/2026
RADY GMINY ZAWOJA
z dnia 26 marca 2026 roku
w sprawie zmiany uchwały budżetowej Gminy Zawoja na rok 2026
Na podstawie art. 18 ust 2 pkt 4 ustawy z dnia 8 marca 1990 r. o samorządzie
gminnym (t.j. Dz. U. z 2024 r. poz. 609 z późn. zm.)
```

Z tego jednego bloku wychodzi: publikator, rok, pozycja, data ogłoszenia, typ aktu,
numer aktu, organ wydający, data podjęcia, przedmiot sprawy i podstawa prawna
z odesłaniem do ustawy, która w bazie już jest.

## Czego na dysku nie ma — przeczytaj, zanim zaczniesz

**Brakuje dwóch województw w całości: mazowieckiego i kujawsko-pomorskiego.**
Jest czternaście z szesnastu. Mazowieckie to największy publikator w kraju.

**Roczniki są nierówne.** 2022 ma 1 927 aktów, 2023 ma 8 709 — to resztki, nie roczniki.
Pełne są dopiero 2024 (32 714), 2025 (64 100) i 2026 (57 978, rok bieżący).

**Zbiór to około dwunastu procent całości.** Pliki `_wydawcy.json` podają, ile aktów
wydał każdy publikator od 1999 roku. Samo małopolskie ma tam 193 685 aktów, a na dysku
leży 10 979. W czternastu województwach razem jest około 1,4 miliona aktów; mamy 165 tysięcy.

Nie buduj wyszukiwarki prawa miejscowego, udając, że zbiór jest kompletny.
Albo dobierasz brakujące, albo mówisz użytkownikowi wprost, jaki jest zakres.

---

## Etap 1 — wyciąg tekstu i kasacja PDF-ów

Puść `pdftotext -layout` na wszystkich plikach, szesnaście procesów równolegle.
Szacunek dla pełnych roczników 2024–2026 (155 tysięcy plików): około dwudziestu minut.

Zapisuj obok, nie w miejscu: `zrodla/01-akty-prawne/lokalne-tekst/<województwo>/<rok>/<pozycja>.txt`.

Zanim skasujesz jakikolwiek PDF, policz. Dla każdego pliku wejściowego ma istnieć plik
wyjściowy z sensowną treścią. Za sensowną uznaj powyżej dwustu znaków po usunięciu białych.
Pliki, które tego nie spełniają, odłóż do kolejki `lokalne-bez-tekstu.tsv` i **ich PDF-ów
nie kasuj** — to jedyne kandydatury do OCR-u.

Kasujesz dopiero wtedy, gdy zestawienie się zgadza, i kasujesz same PDF-y, nie katalogi.

Efekt: około 300 GB odzyskane, w zamian 3–4 GB tekstu.

## Etap 2 — rozbiór nagłówka na metadane

Napisz jeden parser nagłówka i sprawdzian do niego. Z każdego aktu wyjmij:

publikator i województwo, rok, pozycję, datę ogłoszenia, typ aktu, numer aktu,
organ wydający, datę podjęcia, przedmiot sprawy, powołane podstawy prawne.

Typy, których się spodziewaj: uchwała, zarządzenie, obwieszczenie, porozumienie,
rozstrzygnięcie nadzorcze wojewody, informacja, decyzja taryfowa.
Rozstrzygnięcie nadzorcze to w praktyce **uchylenie cudzej uchwały** — musi umieć
wskazać akt, który uchyla.

Adres publikacyjny buduj z trójki województwo–rok–pozycja. Ta trójka jest unikalna
i to ona ma być kluczem, nie nazwa pliku.

Na koniec etapu zmierz na próbce tysiąca aktów, jaki procent nagłówków rozebrałeś
w komplecie. Poniżej dziewięćdziesięciu pięciu procent nie idź dalej — popraw parser.

## Etap 3 — przypięcie do terytorium

To jest sedno zlecenia, bo od tego zależy klikanie po mapie administracyjnej.

Z nazwy organu wychodzi jednostka samorządu: „RADY GMINY ZAWOJA" to gmina Zawoja,
„RADY MIEJSKIEJ W OLKUSZU" to gmina miejsko-wiejska Olkusz, „ZARZĄDU POWIATU SUSKIEGO"
to powiat suski, „WOJEWODY MAŁOPOLSKIEGO" to całe województwo.

Potrzebujesz słownika TERYT z GUS: województwo, powiat, gmina, miejscowość, wraz z kodami.
Jest publiczny i do pobrania. W bazie stoi wprawdzie `wspolne.wlasciwosc_miejscowa`
z 10 074 obszarami, ale kolumna `teryt` jest pusta, a całość wisi przy sądach —
do tego zadania się nie nadaje, nie próbuj jej naginać.

Załóż własne drzewo terytorialne i przypnij do niego każdy akt. Tam, gdzie nazwa organu
jest niejednoznaczna (są dwie gminy o tej samej nazwie w różnych powiatach), rozstrzygaj
województwem publikatora. Czego nie rozstrzygniesz, odkładaj do kolejki ręcznej —
nie zgaduj.

Zmierz pokrycie: ile procent aktów ma przypiętą gminę. To liczba, którą raportujesz.

## Etap 4 — miejsce w bazie

Załóż osobny schemat `prawo_miejscowe`. **Nie dokładaj tego do `akty.akt`.**
Prawo miejscowe ma inny publikator, inny organ, inny zasięg obowiązywania i inne życie
prawne niż ustawa — wymieszanie obu zepsuje wyszukiwanie w tym, co już działa.

Potrzebne byty: drzewo jednostek terytorialnych, organy wydające, akt miejscowy,
tekst aktu, jednostki redakcyjne aktu, powiązanie aktu miejscowego z ustawą z `akty.akt`
po podstawie prawnej, oraz powiązanie aktu zmieniającego z aktem zmienianym.

Buduj w schemacie `prawo_miejscowe_budowa` i wchodź na produkcję przemianowaniem,
zgodnie z zasadą z `CLAUDE.md`. Poprzedniego pokolenia nie kasuj.

## Etap 5 — segmentacja i stan prawny

Podziel teksty na jednostki redakcyjne tym samym silnikiem, co przepisy powszechne
(`baza/segmentacja/`): paragrafy, ustępy, punkty, litery.

Osobno ustal, co jest aktem zmieniającym. Zdania w rodzaju „w uchwale nr XXII/280/2026
wprowadza się następujące zmiany" są regularne i dają się wyłapać regułą. Z tego zbuduj
łańcuchy wersji — inaczej użytkownik dostanie dwadzieścia zmian budżetu gminy i żadnej
informacji, która jest ostatnia.

Rozstrzygnięcia nadzorcze wojewody przypnij jako uchylenia.

Na końcu każdy akt ma mieć stan: obowiązuje, zmieniony, uchylony, albo nieustalony.

## Etap 6 — wyszukiwanie

Indeks pełnotekstowy GIN nad tekstem, ze słownikiem polskim, tak jak w reszcie bazy.
Zakładaj z `CONCURRENTLY`.

Wektory: etykiety i BGE-M3 przez ONNX, okno 128, wzorem `baza/wektory/`. Nowa kolekcja
w Qdrancie, nie dopychaj do istniejących. Licz na procesorze — karty graficznej nie ma,
więc rozłóż to na paczki i nie rób tego w jednym biegu.

## Etap 7 — repozytorium do klikania

Drzewo nawigacji: województwo → powiat → gmina → rok → akt. Miejscowość jako dodatkowy
poziom tam, gdzie akt jej dotyczy (plany zagospodarowania, nazwy ulic).

Wystaw to przez `uslugi/repozytorium/`, wzorem drzewa aktów, które już tam stoi.
Na każdym poziomie licznik aktów, żeby użytkownik widział, gdzie zbiór jest pusty.

---

## Czego pilnować przez cały czas

Kopii bazy nie ma i Operator jej nie chce, więc **wszystkie zapisy mają być addytywne**
i każdy bieg ma zostawiać rejestr cofnięcia w `baza/naprawy/rejestr-cofniecia/`.

Nad bazą pracują równoległe sesje. Przed dłuższym biegiem sprawdź `pg_stat_activity`.

Na żywej bazie nie wolno: `ALTER TABLE ... GENERATED`, `DROP` i `TRUNCATE` bez kopii,
indeksów bez `CONCURRENTLY`.

Nie kasuj PDF-a, dopóki nie masz z niego tekstu. To jedyna nieodwracalna rzecz w tym planie.

## Rozstrzygnięcia Operatora — 15.09.2026

Te cztery sprawy są zamknięte. Nie otwieraj ich ponownie.

**Dobierz mazowieckie i kujawsko-pomorskie.** Tych dwóch województw nie ma na dysku wcale,
a mazowieckie to największy publikator w kraju. Pobierz roczniki 2024, 2025 i 2026 — te same,
które masz w pozostałych czternastu. To pierwsza rzecz do zrobienia, przed wyciągiem tekstu,
żeby cała reszta szła już na komplecie.

**Nie dobieraj roczników sprzed 2024.** Zbiór ma sięgać trzech pełnych lat i tyle.
Nie proponuj uzupełniania historii.

**Skasuj roczniki 2022 i 2023.** To 10 636 plików, szczątki po niepełnym pobieraniu.
Kasuj je razem z PDF-ami na etapie pierwszym, bez wyciągania z nich tekstu.

**Jedno wyszukiwanie, osobne katalogi w repozytorium.** Użytkownik szukający frazy ma
dostać w wynikach zarówno ustawę, jak i uchwałę rady gminy — jeden tor pełnotekstowy
i jeden wektorowy, wspólne z resztą bazy. Natomiast w repozytorium do przeglądania
prawo miejscowe stoi w osobnej gałęzi, ze swoim drzewem województwo → powiat → gmina,
obok drzewa aktów powszechnych. Wyniki wyszukiwania mają nieść znacznik, z której
warstwy pochodzą, żeby dało się je odfiltrować.

To nie zmienia ustalenia z etapu czwartego: w bazie nadal osobny schemat `prawo_miejscowe`,
bo to inny byt prawny. Wspólne jest wyszukiwanie, nie tabele.

## Kolejność startu

1. Dobierz mazowieckie i kujawsko-pomorskie, roczniki 2024–2026.
2. Skasuj roczniki 2022 i 2023 we wszystkich województwach.
3. Dopiero wtedy etap pierwszy na komplecie: wyciąg tekstu, sprawdzenie, kasacja PDF-ów.

## Czym dobrać brakujące województwa

Pobieracz już istnieje: `pozyskiwanie/akty-lokalne/pobierz.py`. Zna wszystkie szesnaście
domen, w tym `edziennik.mazowieckie.pl` i `edzienniki.bydgoszcz.uw.gov.pl`. Jest wznawialny —
pomija pliki, które już leżą na dysku, więc puszczenie go po całości niczego nie zdubluje.

Przyczyna braku jest błaha i widać ją w `pozyskiwanie/akty-lokalne/pobieranie.log`:

```
2026-09-14 21:51:11 mazowieckie BLAD wykazu wydawcow TimeoutError The read operation timed out
2026-09-14 21:51:11 kujawsko-pomorskie BLAD wykazu wydawcow URLError <urlopen error timed out>
```

Oba serwery nie odpowiedziały przy pobieraniu wykazu wydawców, a bieg nie miał ponowienia
i poszedł dalej bez nich. Nic nie jest zepsute — wystarczy uruchomić ponownie dla tych dwóch.

Przy okazji dopisz do pobieracza ponowienie wykazu wydawców, żeby pojedynczy timeout
nie wycinał całego województwa po cichu.

Ścieżkę docelową w skrypcie poprawiono 15.09.2026 na `zrodla/01-akty-prawne/lokalne`
(wskazywała na katalog sprzed uporządkowania).
