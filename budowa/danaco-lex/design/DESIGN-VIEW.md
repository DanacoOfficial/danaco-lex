# Danaco LEX — DESIGN-VIEW

| | |
|---|---|
| **Dokument** | DL-DV-01 |
| **Status** | wiążący dla wszystkich widoków produktu |
| **Wersja** | 1.0.0 · 2026-09-03 |
| **Docelowe położenie po scaleniu** | `danaco-lex/design/DESIGN-VIEW.md` |
| **Makieta odniesienia** | `danaco-lex/design/makieta-odniesienia.html` |
| **Dokument nadrzędny** | `DESIGN-SYSTEM.md` |
| **Powód powstania** | makieta odniesienia powołuje ten dokument w pięciu miejscach (rozdz. 4, 5, 7, 8, 12); dokument nie istniał |

Numeracja rozdziałów jest wiążąca — makieta odniesienia odsyła do niej po numerze.
Zmiana numeracji wymaga jednoczesnej zmiany podpisów w makiecie.

## 1. Zakres

Dokument opisuje **widoki** produktu: co jest na ekranie, w jakiej kolejności i dlaczego.
Wartości barw, stopni i odstępów pochodzą z `DESIGN-SYSTEM.md`; konstrukcja znaku
z księgi znaku. Ten dokument ich nie powtarza.

## 2. Zasada nadrzędna

**[NIENEGOCJOWALNE]** Treść generowana bez kotwicy do jednostki redakcyjnej nie pojawia się
na ekranie. Nie ma widoku, w którym system twierdzi coś o prawie bez wskazania źródła.

Z tej zasady wynika budowa wszystkich widoków odpowiedzi: najpierw jest źródło,
potem zdanie — nigdy odwrotnie.

## 3. Układ trójkolumnowy

| Kolumna | Szerokość | Zawartość |
|---|---|---|
| Lewa | 236 px | akty w odpowiedzi, akty powiązane, zakres wyszukiwania |
| Środkowa | elastyczna | zapytanie, odpowiedź, karty źródeł, pokrycie, działania |
| Prawa | 300 px | stan prawny, cytowana jednostka, oś wersji |

Układ ma trzy przełomy, opisane w `DESIGN-SYSTEM.md`, rozdz. 11. Tutaj liczy się to,
**co czytelnik traci** na każdym z nich:

| Poniżej | Co znika z pola widzenia | Gdzie trafia | Czego nie wolno stracić |
|---|---|---|---|
| 1200 px | kolumna prawa | pod treść, po odpowiedzi | znacznik stanu prawnego zostaje **przy** treści, nie schodzi na dół |
| 900 px | kolumna lewa | szuflada wywoływana z paska | data odniesienia zostaje w pasku, zawsze widoczna |
| 600 px | — | ciaśniejsze marginesy | kotwica przy każdym zdaniu odpowiedzi |

**[NIENEGOCJOWALNE]** Znacznik stanu prawnego i data odniesienia nigdy nie chowają się
za interakcją. Wzięcie brzmienia archiwalnego za obowiązujące to najpoważniejsze ryzyko
tego produktu, a na wąskim ekranie jest najbardziej prawdopodobne — czytelnik widzi
mniej kontekstu i rzadziej sprawdza. Dlatego na każdym przełomie chowa się nawigacja
i materiał towarzyszący, nigdy oznaczenie stanu.

Przełomy wyznacza miara wiersza (62 znaki odpowiedzi, 68 znaków tekstu aktu — zmierzone
496 px i 544 px), a nie rozmiary popularnych urządzeń. Każdy wypada 72 px **powyżej**
granicy, przy której miara pękłaby: przełączenie ma nastąpić, zanim wiersz zrobi się
ciasny. Wyprowadzenie tabelą w `DESIGN-SYSTEM.md`, rozdz. 11.

## 4. PoleZapytania

Jedno pole obsługuje cztery tryby: pytanie w języku naturalnym, sygnaturę orzeczenia,
oznaczenie jednostki (`art. 118 KC`), pozycję dziennika (`Dz.U. 1964/16/93`).

**[REGUŁA]** Tryb rozpoznawany jest z postaci wpisu i sygnalizowany żetonem po lewej,
zanim użytkownik naciśnie Enter. Użytkownik ma widzieć, jak system zrozumiał wpis.

**[REGUŁA]** Pole stoi w pasku górnym na desktopie i przy dolnej krawędzi na urządzeniu
mobilnym. W obu miejscach jest widoczne od pierwszej klatki, bez przewijania.

Podpowiedzi są dwuwarstwowe: trafienia dosłowne u góry, pytania pokrewne pod separatorem.

Obok pola stoją żetony zakresu i żeton daty odniesienia (rozdz. 6.7).

## 5. OdpowiedzZrodlowa

Budowa, w kolejności pionowej:

1. wiersz zapytania z rozpoznanym trybem;
2. nagłówek odpowiedzi — krój szeryfowy, miara `--measure-odpowiedz`;
3. treść odpowiedzi z **Kotwica** przy każdym zdaniu niosącym twierdzenie;
4. lista **KartaZrodla** — po jednej na powołaną jednostkę;
5. **PokrycieZrodlami**;
6. zastrzeżenie (rozdz. 11);
7. pasek działań.

### 5.1 Kotwica

Indeks górny w kroju `--font-legal`, na tle o kryciu 10 %, przypisany do pozycji listy źródeł.
Najechanie podświetla odpowiadającą kartę; kliknięcie otwiera jednostkę z wyróżnionym fragmentem.

**[NIENEGOCJOWALNE]** Zdanie z twierdzeniem o treści prawa ma kotwicę. Zdania łączące
i wprowadzające jej nie mają i są odróżnione typograficznie.

Nazwa dostępna kotwicy to `źródło N: <oznaczenie jednostki>`, nie sam numer.

### 5.2 KartaZrodla

Numer, tytuł jednostki, pozycja dziennika, stan prawny, cytowany fragment.
Karta odpowiadająca wskazanej kotwicy dostaje złotą krawędź i cień `--shadow-sm`.

### 5.3 PokrycieZrodlami

**Jeden słupek na zdanie z twierdzeniem.** Wskaźnik pokazuje, na ilu zakotwiczonych
twierdzeniach opiera się odpowiedź — czyli szerokość podstawy dowodowej, nie stopień pewności.

**[NIENEGOCJOWALNE]** To nie jest miara pewności ani trafności i nie wolno jej tak nazywać
w interfejsie ani w materiałach.

**[NIENEGOCJOWALNE]** Odpowiedź jest składana wyłącznie wtedy, gdy **każde** zdanie
z twierdzeniem ma kotwicę — wskaźnik złożonej odpowiedzi zawsze pokazuje komplet.
Jeżeli choćby jedno twierdzenie zostaje bez podstawy, odpowiedź nie powstaje, a widok
przechodzi w stan „brak podstawy" (rozdz. 12). Wynika to wprost z zasady nadrzędnej (rozdz. 2).

Wskaźnik ma `role="img"` i nazwę dostępną w postaci `N z N twierdzeń zakotwiczone` —
sam pasek jest nieczytelny dla czytnika ekranu.

## 6. ZnacznikStanuPrawnego

Zbiór zamknięty czterech wariantów: **obowiązujący**, **uchylony**, **wejdzie w życie**,
**wersja archiwalna**. Nazwy są wiążące — makieta odniesienia używa dokładnie tych.

### 6.5 Kolor nie jest jedynym nośnikiem

**[NIENEGOCJOWALNE]** Stanowi zawsze towarzyszy słowo. Znacznik złożony z samej kropki
lub samego tła jest błędem — wyklucza odbiorcę rozróżniającego barwy inaczej.

### 6.6 Data przy stanie

Znacznik niesie datę w kroju `--font-legal`, oddzieloną kropką środkową: dzień wejścia
w życie (`· od 1965-01-01`), dzień uchylenia (`· 2026-01-01`) albo **zakres** obowiązywania
wersji archiwalnej (`· 2018-07-09 – 2025-12-31`). Stan bez daty nie niesie informacji, którą użytkownik
może sprawdzić.

### 6.7 Data odniesienia

**[NIENEGOCJOWALNE]** Każdy widok niesie żeton „stan na *dzień*" w pasku górnym.
Żeton jest elementem sterującym, nie metadaną. Przy dacie innej niż bieżąca pasek zmienia
barwę na złotą, a wszystkie znaczniki stanu przeliczają się wstecz.

Najpoważniejsze ryzyko produktu to wzięcie wersji archiwalnej za obowiązującą; ten żeton
jest jedynym zabezpieczeniem przed nim na poziomie widoku.

## 7. OsWersji i porównanie brzmień

Oś: jeden pasek na okres obowiązywania, chronologicznie, wersja bieżąca wyróżniona barwą marki.

Wybranie dwóch punktów otwiera porównanie ułożone **chronologicznie od lewej do prawej**.

**[NIENEGOCJOWALNE]** Różnica oznaczona jest barwą **i** krojem jednocześnie:
dodane — podkreślenie, usunięte — przekreślenie. Sama barwa nie wystarcza.

## 8. Zestawienia

Listy orzecznictwa i wyników pełnotekstowych. Gęstość domyślna: zwarta.

**[REGUŁA]** Sygnatury i daty składane są krojem `--font-legal`. Sygnatura w kroju
proporcjonalnym rozjeżdża się w kolumnie i uniemożliwia porównanie wzrokiem.

Budowa wiersza: sygnatura (140 px) · teza z przycięciem · metryka wyrównana do prawej.
Wiersz jest w całości polem klikalnym; najechanie podnosi tło, nie krawędź.

Przełącznik zakresu (SN / sądy powszechne / TK / TSUE) stoi w pasku nad listą,
razem z przełącznikiem gęstości.

## 9. Czytnik aktu

Jednostka redakcyjna jest obiektem: ma własny adres, stan, historię brzmień i wyróżnienie
trafienia. Wskazana jednostka dostaje złotą krawędź i tło o kryciu 5 %.

**[NIENEGOCJOWALNE]** Brzmienie uchylone pokazywane jest przekreśleniem, nigdy ukrywane.
Czytelnik musi widzieć, że przepis istniał i kiedy przestał obowiązywać.

## 10. Gęstość widoku

Trzy ustawienia sterowane atrybutem `data-gestosc`: zwarta (32 px), domyślna (40 px),
przestronna (48 px). Domyślna wartość zależy od rodzaju widoku, nie od użytkownika:
zestawienie otwiera się zwarte, czytnik aktu przestronny.

## 11. Granice systemu

Zastrzeżenie jest komponentem o stałym miejscu: pod odpowiedzią, nad listą źródeł,
w kroju interfejsu, bez zmniejszania stopnia względem treści odpowiedzi.

Treść mówi trzy rzeczy w tej kolejności: co system zrobił, czego nie zrobił, co powinien
zrobić użytkownik.

**[NIENEGOCJOWALNE]** Sformułowania zabronione w całym produkcie: „porada prawna",
„masz szansę", „wygrasz", „to oznacza, że w Twojej sprawie". System nie zna sprawy użytkownika.

## 12. Stany widoku

**[NIENEGOCJOWALNE]** Każdy widok ma komplet **pięciu** stanów. Widok bez kompletu
nie przechodzi odbioru.

| Stan | Kiedy | Co pokazuje |
|---|---|---|
| **Spoczynkowy** | wynik gotowy | treść docelowa; stan, od którego liczy się każdy inny |
| **Ładowanie** | zapytanie w toku | szkielet o wymiarach treści docelowej — nigdy wskaźnik obrotowy w miejscu tekstu |
| **Brak podstawy** | znaleziono za mało, by złożyć odpowiedź | co sprawdzono (zakres), źródła częściowe, wskazanie, czego system nie zrobi |
| **Pusty** | zbiór użytkownika bez pozycji | jedno zdanie i jedno działanie |
| **Błąd** | treść niedostępna | co się stało i co można zrobić; zapytanie i filtry zachowane |

**[REGUŁA]** Żaden komunikat nie kończy się na stwierdzeniu problemu — każdy wskazuje
następny krok. Stan „brak podstawy" wymienia sprawdzony zakres, bo bez tego użytkownik
nie wie, czy pytać inaczej, czy szukać gdzie indziej.

## 13. Lista kontrolna widoku

1. Odpowiedź nie renderuje się bez listy źródeł.
2. Każde zdanie z twierdzeniem ma kotwicę; zdania łączące są odróżnione typograficznie.
3. Pokrycie opisane jako udział zdań, nie jako pewność.
4. Żeton daty odniesienia obecny i sterujący.
5. Znacznik stanu ze słowem i datą.
6. Różnica w porównaniu oznaczona barwą i krojem.
7. Sygnatury i daty krojem `--font-legal`.
8. Komplet pięciu stanów wdrożony.
9. Zastrzeżenie w stałym miejscu, bez pomniejszenia.
10. Widok obsłużony w całości z klawiatury.
