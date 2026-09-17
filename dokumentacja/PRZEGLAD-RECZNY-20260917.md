# Przegląd ręczny plików składu — 17 września 2026

Sprawdzanie plik po pliku, przez otwarcie i przeczytanie treści, bez pośrednictwa
skryptów. Poniżej to, co zobaczyłem na własne oczy, plik po pliku.

## Sześć plików wskazanych przez kontrolę składu

Kontrola wskazuje dziś sześć plików poniżej progu 200 bajtów. Otworzyłem każdy.

### 1. `DzUrzWoj/wielkopolskie/2011/DzUrzWoj-wielkopolskie_2011_188-02956.txt`

Treść w całości:

> Arkusz: 5,6,7 · Dzielnica: NOWE MIASTO · **m mA EE 2** · **mm Ta a** ·
> Załącznik Nr 2 do uchwały Nr XI/122/VI/2011 RADY MIASTA POZNANIA
> z dnia 17 maja 2011 r. · **[Ż/ 4 > a, e A =. =) i SĘ |**

To **załącznik mapowy** — arkusz planu miejscowego Poznania. Warstwa tekstowa
niesie tylko legendę i metrykę; reszta strony to rysunek, a ciągi typu „m mA EE 2"
to resztki rozpoznania kresek i szrafury. Aktem nie jest i nigdy nie będzie
tekstem — treść tego załącznika jest rysunkiem.

### 2. `DzUrzWoj/lubelskie/2010/DzUrzWoj-lubelskie_2010_37-00802.txt`

> Załącznik do Uchwały Nr LIX/359/2010 Rady Miasta Dęblin · **1a · 1a ·
> 2010-r.- · 26 styczn · 'zdn · EE NIN · 6: 05 · s Rap**

To samo: załącznik graficzny. Widać nawet, jak rozpoznanie rozsypało datę
(„26 styczn", „2010-r.-", „'zdn" = „z dnia").

### 3. `DzUrzWoj/lubuskie/2010/DzUrzWoj-lubuskie_2010_87-01216.txt`

> R—LJ Załącznik Nr 4 do Uchwały Nr LIII/363/10 Rady Miejskiej w Sławie
> z dnia 29 lipca 2010 r. · **1/28€ · 27 · 7 · A · r · , · m · 11/G8E**

Załącznik Nr 4 — znowu rysunek, tu z resztkami oznaczeń działek („1/28",
„11/G8" wzięte za litery).

### 4 i 5. `DzUrzWoj/mazowieckie/2016/_puste.txt` i `…/2017/_puste.txt`

Nie są aktami. To robocze wykazy sąsiedniej sesji — dwie i kilka linii z nazwami
plików, np. `DzUrzWoj-mazowieckie_2017_05007.txt`. Sprawdziłem: pliku o tej
nazwie w składzie nie ma, więc wykaz mówi „te pozycje wyszły puste". Leżą
w składzie przez pomyłkę, ale należą do cudzej pracy w biegu i ich nie ruszam.

### 6. `DzUrzWoj/lubelskie/2010/DzUrzWoj-lubelskie_2010_59-01200.txt`

Ten sam kształt co 1–3: metryka załącznika i śmieci z rysunku.

## Wniosek z oględzin

Wszystkie krótkie pliki, które zostały po dzisiejszych naprawach, są **metrykami
załączników graficznych**: mapy, arkusze planów, tabele w postaci obrazu.
Wydawca ogłosił je jako rysunek, więc warstwa tekstowa niesie wyłącznie
nagłówek. Nie ma tu czego dociągać ani rozpoznawać ponownie — tekstu nie było
w oryginale.

To odróżnia je od przypadku sprzed kilku godzin, gdzie 10 614 PDF-ów **miało**
pełną warstwę tekstową, a my jej nie wyciągnęliśmy. Tam brakowało naszej pracy;
tu brakuje tekstu u wydawcy i żadna nasza praca tego nie zmieni.

## Zniknął plik środowiska PostgreSQL — odtworzony

W trakcie pracy `psql` przestał startować:

```
psql: error while loading shared libraries: libpq.so.5: cannot open shared object file
```

Przyczyna: zniknął `/danaco/programy/postgresql-18/srodowisko.sh`, a bez niego
powłoka nie zna ścieżki do bibliotek prefiksu. Sam PostgreSQL pracował przez
cały czas — to był wyłącznie brak środowiska dla klienta, nie awaria serwera.

Plik odtworzyłem z opisu w `baza/POLACZENIE.md` i z układu prefiksu: biblioteki
klienta leżą w `usr/lib/x86_64-linux-gnu`, wtyczki serwera w `lib`. Sprawdzone
uruchomieniem: `psql -d lex -U lex_budowa` odpowiada, `akty.akt` ma 164 434
wiersze.

Nie wiem, co ten plik skasowało — moje dzisiejsze usunięcia dotyczyły wyłącznie
ścieżek w katalogu projektu (`baza/dane-posrednie`), a ten plik leży poza nim,
w `/danaco/programy`. Zapisuję to jako zdarzenie, nie jako ustaloną przyczynę.
