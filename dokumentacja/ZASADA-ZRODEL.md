# Zasada źródeł

Obowiązuje od 2026-09-16. Dotyczy całego projektu danaco-lex i każdego, kto w nim pracuje —
człowieka i agenta.

## Reguła

1. **Materiał źródłowy prawa mieszka wyłącznie w `zrodla_biblioteka/`.** Treść aktu,
   orzeczenia, tezy, komentarza, interpretacji ma jedno miejsce: właściwą gałąź biblioteki
   (`akty`, `orzeczenia`, `interpretacje-podatkowe`, `komentarze`, `linie-orzecznicze`,
   `wzory-pism`, `pismiennictwo`). Od 21.09.2026 **wyłącznie w postaci `.txt`**, jeden
   dokument w jednym pliku, z metryczką — pobrany PDF czy HTML jest materiałem do
   przepisania, nie pozycją biblioteki. Zasady i układ: `zrodla_biblioteka/README.md`.

2. **Katalog roboczy nigdy nie jest miejscem przechowania.** Katalog biegów poza projektem
   (`baza/miejsca.py`), `kontrola/`, katalog podręczny agenta — służą do przetworzenia
   pliku, nie do jego trzymania. Plik źródłowy, który tam wpadł, przenosi się do
   `zrodla_biblioteka/` **od razu po pobraniu**, a nie „przy okazji sprzątania". Jeżeli proces potrzebuje go
   w miejscu, w którym leżał — po przeniesieniu zostawia się tam dowiązanie.

3. **Przed usunięciem jakiegokolwiek katalogu obowiązkowo puszcza się strażnika.**

       python-lex kontrola/straznik_zrodel.py <katalog do usunięcia>

   Kod wyjścia 0 — wolno kasować. Kod wyjścia 1 — w katalogu jest materiał źródłowy; najpierw
   przenieś go do `zrodla_biblioteka/`, dopiero potem kasuj. Bez tego sprawdzenia nie kasuje się nic.

4. **Wytwór roboczy wolno skasować, źródła nigdy.** Wytwór to dziennik biegu, raport, metryka,
   plik postępu, TSV z wynikami kontroli, kod, wyciąg z bazy — wszystko, co da się odtworzyć
   z bazy albo ze źródeł. Źródło to treść pochodząca z zewnątrz, której nikt nam drugi raz nie da
   za darmo. Gdy nie umiesz rozstrzygnąć — **nie kasuj**, wpisz na listę do decyzji Operatora.

## Dlaczego

Pliki nie były na bieżąco przenoszone do katalogu źródeł. Materiał źródłowy zostawał
w katalogach roboczych i w wynikach pracy agentów. Potem ktoś kasował „katalog roboczy, który
wygląda na śmieci" — i razem z nim znikał jedyny egzemplarz źródła. Baza była z tego powodu
budowana wielokrotnie i za każdym razem zostawało z niej mniej.

Dowód, że mechanizm działał do ostatniej chwili: w składzie tekstów jednolitych leży 10 812
plików tekstowych Dziennika Urzędowego Województwa Zachodniopomorskiego, a odpowiadających im
PDF-ów nie ma nigdzie na dysku — ani w `zrodla_biblioteka/akty-prawne/lokalne/zachodniopomorskie`
(są tam wyłącznie wykazy JSON), ani w koszu. Źródło przepadło, został wytwór. Odtworzenie
wymaga ponownego pobrania z `e-dziennik.szczecin.uw.gov.pl`.

## Wpięcie w bieg kontrolny

Strażnik kończy się kodem różnym od zera, gdy cokolwiek znajdzie, więc nadaje się do bramki:

    python3 kontrola/straznik_zrodel.py          # katalogi robocze projektu
    python3 kontrola/straznik_zrodel.py --tsv    # pełny wykaz do dalszej obróbki

Pliki, dla których ten sam akt leży już w `zrodla_biblioteka/`, strażnik pomija — zgłasza tylko to,
czego w źródłach nie ma.

## Ślad odzyskiwania

Każde przeniesienie materiału źródłowego do `zrodla_biblioteka/` odnotowuje się w pliku
`zrodla_biblioteka/ODZYSK-<data>.tsv`: skąd, dokąd, rozmiar, suma SHA-256, sposób (przeniesienie,
dowiązanie, kopia), powód.

## Skład jest dopisywalny, nie przepisywalny

16.09.2026 ze składu zniknęło 1 144 plików pięciu publikatorów: ABW (486), UTK (333),
NDAP (195), GDOŚ (108) i GUM (22). Nie skasował ich żaden pobieracz — żaden nie ma
kroku kasującego. Zniknęły od `rm -rf` wydanego z wiersza poleceń na katalogach
publikatorów: dwa polecenia, o 15:32 i 15:54, każde obejmujące kilka katalogów naraz.
Powód był porządkowy — poprawienie własnej wcześniejszej nazwy katalogu przez
skasowanie go i pobranie od nowa.

Uratowało je wyłącznie podstawienie `rm` z `/danaco-server/danaco-services/trash-fs/app/bin/rm`, które przenosi
kasowane pliki do `/danaco-server/danaco-trash` zamiast je usuwać. Gdyby bieg wołał `/bin/rm` wprost
albo `shutil.rmtree`, przepadłyby tak jak PDF-y zachodniopomorskiego.

Stąd reguła, obowiązująca każdy bieg i każdego agenta:

0. **Kasuje się wyłącznie przez `/danaco-server/danaco-services/trash-fs/app/bin/rm`.** Nigdy przez `/bin/rm`,
   `shutil.rmtree`, `os.unlink` ani `Path.unlink` na czymkolwiek pod `zrodla_biblioteka/`.
   Tylko ta nakładka przenosi pliki do `/danaco-server/danaco-trash`, a więc tylko ona daje drogę
   odwrotu. Kasowanie z jej pominięciem jest nieodwracalne i tak właśnie przepadły
   PDF-y zachodniopomorskiego — 16 724 pliki, bezpowrotnie. Skrypty, które muszą
   usunąć plik roboczy, robią to poza `zrodla_biblioteka/`, po pełnej ścieżce.
1. **Do składu wyłącznie się dopisuje.** Żadnego `rm`, `rmtree`, `shutil.move` ani
   „sprzątania katalogu" na ścieżkach pod `zrodla_biblioteka/` — także wtedy,
   gdy celem jest poprawienie własnej wcześniejszej nazwy pliku albo katalogu.
   Zła nazwa jest wadą do naprawienia przemianowaniem pod nadzorem, nie powodem
   do skasowania katalogu i pobrania go od nowa.
2. **Pliki robocze leżą poza składem** — w katalogu tymczasowym albo roboczym sesji.
   Kasuje się wyłącznie je, po pełnej ścieżce, nigdy wzorcem obejmującym skład.
3. **Przed każdym kasowaniem** uruchamia się `python3 kontrola/straznik_zrodel.py`.
4. **Dwa biegi nie pracują nad tym samym publikatorem.** Tu zbiegły się dwa i drugi
   zastał katalog założony przez pierwszy — stąd pomysł, żeby go „wyczyścić".
   Zakres dzieli się przed startem, nie po kolizji.

Ubytek widać najszybciej po liczbie plików w gałęzi: `kontrola/kontrola_skladu.py`
wypisuje ją dla każdej gałęzi przy każdym uruchomieniu. Liczba, która spadła między
dwoma biegami, oznacza stratę i wymaga zajrzenia do `/danaco-server/danaco-trash`.

## Wytwór bez treści to też strata

Przy tej samej awarii wyszła rzecz osobna: 728 przywróconych plików ABW, GUM i UTK
nie zawierało aktów, tylko wydruk strony serwisu — nagłówek, adres, datę wydruku,
500–1000 bajtów zamiast treści. W tej rodzinie CMS-u adres strony aktu z końcówką
`.pdf` oddaje PDF, ale jest to wydruk strony, nie ogłoszony tekst; ten leży
w załączniku `/download/…`.

Taki plik jest gorszy od braku: przechodzi kontrolę składu, bo ma ponad 200 bajtów,
i blokuje ponowne pobranie, bo pobieracz widzi, że pozycja „już jest". Pokrycie
wygląda na pełne, a treści nie ma.

Dlatego przy nowym publikatorze sprawdza się nie tylko to, czy plik powstał, ale czy
niesie akt: czy zaczyna się od oznaczenia i tytułu aktu, a nie od nazwy serwisu
i daty wydruku. Plik, który okazał się wydrukiem strony, usuwa się wraz z jego
wierszem w bazie — inaczej zostaje jako fałszywe pokrycie.

## Cisza nie jest dowodem powodzenia

Przy dziennikach resortowych wyszły tego samego dnia cztery wady i żadna nie dała
komunikatu o błędzie. Bieg kończył się bez ostrzeżenia, dziennik nie miał ani
jednej linii z wyjątkiem, a materiału nie było albo był bezwartościowy:

- **wydruk strony zamiast aktu** — 728 plików ABW, GUM i UTK miało nagłówek
  serwisu i datę wydruku zamiast treści; przeszły próg 200 bajtów, więc kontrola
  składu ich nie zatrzymała, a pobieracz pomijał te pozycje jako „już zapisane";
- **nazwa kolumny** — rejestr GITD ma `Poz.` zamiast `Pozycja`, więc ścisłe
  dopasowanie po nazwie pomijało cały publikator: 192 pozycje, zero plików,
  zero błędów; przy okazji wyszło, że Ministra Sprawiedliwości nigdy nie został
  domknięty (583 z 2 388);
- **duplikat w drugim biegu** — więz unikalności działa w obrębie znacznika biegu,
  więc ten sam akt wczytany przez dwa biegi przechodzi bez alarmu: 508 par;
- **błędnie nadany numer pozycji** — MKiDN w rocznikach z zeszytami brał „Poz."
  z treści PDF-u, gdzie bywa to odwołanie do innego dziennika; dwa różne akty
  trafiały pod jeden adres, drugi ginął jako „już zapisany". Rocznik 2002:
  120 pozycji u wydawcy, 82 zapisane.

Stąd reguła obszaru: **sprawdzianem jest porównanie deklarowanego z pobranym
i składu z bazą, nie brak komunikatu o błędzie.** Po każdym publikatorze zestawia
się liczbę pozycji u wydawcy z liczbą plików w składzie i z liczbą wierszy
w bazie. Trzy liczby muszą się zgadzać; różnica jest wadą do wyjaśnienia, nawet
gdy bieg zakończył się czysto. Przy nowym publikatorze sprawdza się dodatkowo
pierwszy pobrany plik — czy zaczyna się od oznaczenia i tytułu aktu, a nie od
nazwy serwisu.

## Dowód poprawki liczy się na materiale, który poprawka rusza

Reguła powyżej mówi, **kiedy** bieg jest podejrzany. Ta mówi, **jak** sprawdzić
poprawkę, zanim wejdzie.

16.09.2026 zmiana o precyzji łącznej **0,978** została wdrożona i cofnięta tego
samego dnia. Precyzja policzona **wyłącznie na aktach, które zmiana dokładała**,
wyniosła **0,4195** — psuła co drugi akt, który wnosiła. Liczba łączna była
prawdziwa i bezużyteczna: rozcieńczyła wadę masą aktów, których reguła w ogóle
nie dotyczyła.

Stąd:

1. **Precyzję liczy się na delcie**, nie na populacji. Materiał nietknięty przez
   zmianę nie jest dowodem jej poprawności.
2. **Próbka losowa z całości**, nigdy z początku porządku identyfikatorów.
   Roczniki bywają ułożone chronologicznie, a wady mają rozkład dekadowy —
   próbka z początku mierzy inną epokę niż reszta zbioru.
3. **Zysk rzędu dwóch procent nie wchodzi.** Zamiast wdrażać, zawęża się powód
   w kolejce i idzie dalej. Tego dnia siedem „oczywistych" hipotez upadło po
   zmierzeniu i to jest normalny wynik pracy, nie porażka.

## Sprawdzian wbudowany bije próbkę

Najlepszy sprawdzian nie jest pomiarem po fakcie, tylko warunkiem w kodzie,
który da się policzyć **na każdym akcie**, nie na próbce z prawdą.

Przy rozcinaniu stron dziennika na pozycje warstwa złożona z dwóch rozluźnień
naraz przeszła ocenę precyzji, a mimo to pięć aktów nie zaczynało się od własnego
znacznika — część otwierająca niosła winietę gazety. Bramka „część musi zaczynać
się od znacznika własnej pozycji" złapała to **szybciej niż precyzja** i zamknęła
całą klasę wady zamiast jednego przypadku.

Sprawdziany tego rodzaju, użyte w tym projekcie:

- suma długości części po rozcięciu równa się długości strony;
- liczba części równa się liczbie pozycji wymienionych w paginie;
- część zaczyna się od znacznika własnej pozycji;
- akt rozcięty przestaje być bajtowo identyczny z sąsiadem;
- tekst ucięty musi w całości występować u sąsiada.

Ostatni z nich okazał się przy tym pouczający inaczej: **spełniony z konstrukcji,
a mimo to nie jest dowodem** — plik sąsiada ma tę samą wadę co nasz, więc
zanieczyszczenie jest symetryczne i sąsiad nie jest źródłem niezależnym.
Sprawdzian musi pochodzić spoza badanego materiału.

## Porównanie dwóch stron nie wykrywa wady wspólnej

Zestawienie składu z bazą pokazuje wyłącznie **rozjazd między nimi**. Wada, która
ucięła obie strony tym samym cięciem, jest dla takiego pomiaru niewidzialna.

16.09.2026: 87 aktów centralnych miało w składzie i w bazie ten sam urwany tekst —
sam tytuł aktu, bez treści. Pomiar rozjazdu ich nie zobaczył, bo obie strony były
tak samo niepełne. Znalazła je dopiero kontrola składu progiem objętości.

Stąd: **kompletność mierzy się progiem objętości i porównaniem ze źródłem u
wydawcy, a zgodność — porównaniem stron.** To dwa różne pomiary i żaden nie
zastępuje drugiego.

## Miara mierzy to, co mierzy — i nic ponadto

Reguła cięcia ma dwa niezależne wymiary: **gdzie przebiega granica** i **czy tekst
po jednej jej stronie jest czytelny**. Miara zbudowana na jednym nie mówi nic
o drugim.

16.09.2026 reguła przyjmująca jednostki z niezależnego rozbioru miała precyzję
**0,9920** mierzoną zgodnością zbiorów numerów z prawdą od wydawcy. Przegląd
wyniku pokazał, że w **36 %** przyjętych aktów treść jednostki jest zlepiona
z dwóch łamów: *„Nadzwyczajną daninę maiątkową obli-    4) O wysok"*. Numeracja
poprawna, zbiór potwierdzony, a do bazy weszłaby sieczka.

**Zgodność zbiorów numerów mierzy podział, nie treść.** Reguła cięcia potrzebuje
bramki na jedno i na drugie — tam doszła trzecia bramka licząca gęstość śladu
przeplecionych łamów w treści, i zdjęła 182 akty z 374.

Ta sama pułapka w innym miejscu: reguła cięcia tytułem z metryki miała po dacie
podjęcia precyzję 0,9947, bo **data nie rozróżnia pozycji z jednej strony**.
Zmierzona regułą już dowiedzioną — 0,8133.

Przed przyjęciem miary trzeba więc powiedzieć wprost, **czego ona nie mierzy**.
Jeżeli odpowiedź brzmi „treści", potrzebna jest druga.

## Kiedy miary się kończą

Obszar wolno zamknąć, gdy nie ma już czym mierzyć — ale trzeba to powiedzieć
wprost, a nie przyjąć reguły na ostatniej dostępnej mierze.

Przy rozcinaniu stron prawa miejscowego wydobycie po współrzędnych słów dało zysk
**24 %** — daleko powyżej progu odrzucenia. Miara niezależna od bramki (czy tekst
sąsiada zniknął z części) dała jednak **0,9182**: co dziewiąta część nadal niosła
cudzą pozycję. Pozostałe miary były wyczerpane: data podjęcia nie rozróżnia pozycji
z jednej strony, przedmiot własny zużywa bramka, a przedmiot sąsiada dałby
czystość 1,0 **z konstrukcji** — czyli mierzyłby własną bramkę, nie regułę.

Reguła nie weszła. **Brak miary jest powodem odrzucenia, nie powodem przyjęcia
na wiarę.**
