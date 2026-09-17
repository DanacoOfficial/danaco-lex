# Cały zeszyt dziennika pod adresem jednej pozycji — prawo miejscowe

| | |
|---|---|
| Stan | znalezione 17 września 2026 przy ręcznym przeglądzie, **nienaprawione** |
| Dotyczy | dzienniki wojewódzkie sprzed 2012 r. |

## Co widać

Otworzyłem pliki wskazane przez kontrolę składu jako zbyt krótkie i trafiłem na
coś innego niż się spodziewałem. W opolskim z 2001 r. pozycje 1457 i 1458 mają
po **79 bajtów** i całą ich treścią jest żywa pagina:

```
Dziennik Urzędowy
Województwa Opolskiego Nr 131   - 5193 -   Poz. 1457-1458
```

Sąsiednia pozycja 1459 ma za to **46 934 bajty** i niesie pomieszane strony
z wielu pozycji naraz — nagłówki `Poz. 997`, `Poz. 829`, `Poz. 830`, `Poz. 1460`,
a nawet stronę z **innego zeszytu** (`Nr 100`). To nie jest akt nr 1459. To
zrzut stron całego zeszytu wrzucony pod adres jednej pozycji.

## Ile tego jest

Miara prosta i twarda: ile plików w roczniku ma **identyczną treść** co inny
plik tego samego rocznika (odcisk md5).

| województwo | rocznik | plików | w grupach o identycznej treści |
|---|---|---:|---:|
| opolskie | 2005 | 3 100 | **1 313** |
| śląskie | 2010 | 4 809 | 312 |
| podlaskie | 2010 | 4 067 | 252 |
| śląskie | 2005 | 4 525 | 144 |
| opolskie | 2001 | 1 438 | 102 grup |
| lubelskie | 2010 | 2 776 | 42 |
| opolskie | 2012 | 1 969 | **0** |

Największa pojedyncza grupa w opolskim 2005: **229 plików o tej samej treści**.
W podlaskim 2010 grupa zaczyna się od `…_21-00400.txt` i `…_21-00405.txt` —
oba po 646 806 bajtów, oba niosą spis treści zeszytu Nr 21 i wszystko, co w nim
ogłoszono.

Rocznik 2012 i późniejsze są czyste — od 2012 r. wydawcy ogłaszają pozycjami,
nie zeszytami, więc wada dotyczy wyłącznie materiału archiwalnego.

## Dlaczego to jest poważne

Akt pod takim adresem **jest nie do odczytania jako akt**: użytkownik pytający
o uchwałę nr 1457 dostanie żywą paginę albo cudzy zeszyt. Wyszukiwanie po
numerze artykułu nie ma czego znaleźć, rozbiór na jednostki nie ma czego ciąć,
a licznik aktów pokazuje pozycje, których treści w rzeczywistości nie mamy.

To ta sama wada, którą zamknięto dla aktów centralnych (5 780 aktów pociętych na
pozycje, precyzja 0,9953) i częściowo dla prawa miejscowego (618 aktów przyciętych
po granicy strony). W gałęzi wojewódzkiej sprzed 2012 r. **nie jest zamknięta**.

## Czego ta notatka nie przesądza

Nie wiem jeszcze, ilu aktów dotyczy w całej gałęzi — policzone są cztery
województwa i sześć roczników, nie 1,66 mln plików. Zanim cokolwiek się ruszy,
trzeba: policzyć zasięg na całej gałęzi, a potem ciąć zeszyt na pozycje po
spisie treści, który każdy zeszyt ma na pierwszej stronie i który podaje numer
pozycji, organ, datę i stronę początkową.

Nic nie usuwam i nic nie nadpisuję: plik z całym zeszytem jest dziś jedynym
nośnikiem treści tych pozycji i musi przetrwać do rozcięcia.

## Zasięg zmierzony szerzej — 17 września, godz. 04:30

Ta sama miara (pliki o identycznej treści w obrębie rocznika) na dalszych
województwach:

| rocznik 2010 | plików | w grupach powtórzonych |
|---|---:|---:|
| śląskie | 4 809 | 312 |
| podlaskie | 4 067 | 252 |
| lubuskie | 1 996 | 218 |
| świętokrzyskie | 3 944 | 181 |
| wielkopolskie | 2 954 | 97 |
| lubelskie | 2 776 | 42 |
| warmińsko-mazurskie | 2 924 | 19 |
| dolnośląskie | 4 240 | 15 |
| pomorskie | 2 574 | 5 |
| zachodniopomorskie | 2 574 | 5 |
| **łódzkie** | 3 853 | **0** |
| **kujawsko-pomorskie** | 2 966 | **0** |

| rocznik 2008 | plików | w grupach powtórzonych |
|---|---:|---:|
| opolskie | 2 470 | **786** |
| małopolskie | 6 723 | 418 |
| podkarpackie | 2 863 | 48 |

Wada nie jest równomierna: dwa województwa mają zero, a opolskie w 2008 r. ma
niemal co trzeci plik powtórzony. Zależy to od tego, jak wydawca udostępniał
archiwum — zeszytem w jednym pliku czy pozycjami.

Przykład z lubuskiego 2010: trzy pliki po 227 950 bajtów, każdy niesie cały
zeszyt Nr 38 z 6 maja 2010 r. wraz ze spisem treści.
