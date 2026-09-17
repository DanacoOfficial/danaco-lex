# Jednostki miejscowe o powtórzonym oznaczeniu — znalezisko do zmierzenia

| | |
|---|---|
| Stan | otwarte, nie naprawiane |
| Wykryte | 17 września 2026 r., przy nadawaniu numerów DanacoLex |

## Co widać

Ścieżka jednostki nie jest w akcie jednoznaczna:

| | par |
|---|---:|
| jednostek dzielących ścieżkę z inną jednostką tego samego aktu | **94 680** |
| w tym załączniki | 84 381 |
| w tym paragrafy | 10 299 |
| **z tą samą ścieżką i tą samą kolejnością** | **14 624** |

Pierwsza liczba nie musi być wadą. Uchwała bywa nośnikiem dwóch załączników
o tym samym numerze: własnego i załącznika uchwały zmienianej, wklejonego
w treść. Przykład zmierzony: akt `/akty-miejscowe/lubelskie/2025/105` ma sześć
załączników o oznaczeniach 3, 4, 1, 2, 3, 4 — pierwsza para pochodzi z uchwały
zmienianej, druga jest własna.

**Druga liczba to już sygnał.** 14 624 jednostki mają nie tylko tę samą ścieżkę,
ale i tę samą kolejność w akcie — a kolejność nadaje rozbiór, nie wydawca. Dwie
jednostki na tym samym miejscu w tym samym akcie znaczą, że rozbiór przeszedł po
tym akcie dwa razy albo że cięcie zdublowało blok.

## Czego to nie blokuje

Numerów: adres trwały drugiego i dalszego wystąpienia dostaje przyrostek
z identyfikatorem wiersza, więc wszystkie 9 673 083 jednostki mają numer,
a adresów zdublowanych w rejestrze jest zero.

## Co trzeba zmierzyć, zanim cokolwiek się ruszy

1. Czy w parach o tej samej kolejności treści są identyczne co do bajtu — wtedy
   to duplikat rozbioru i wolno jeden zdjąć.
2. Czy różne — wtedy to dwa różne przepisy o jednym oznaczeniu i zdjęcie
   któregokolwiek zabrałoby treść.

Bez tego pomiaru nie wolno usunąć ani jednego wiersza.

## Pomiar wykonany 17 września

Porównanie treści w parach o tej samej ścieżce i tej samej kolejności:

| | |
|---|---:|
| grup (ścieżka + kolejność powtórzona w akcie) | 14 624 |
| jednostek w tych grupach | 29 248 |
| grup, w których treści **różnią się** | **0** |
| grup, w których treść jest identyczna co do odcisku md5 | **14 624** |

Czyli to nie są dwa różne przepisy o jednym oznaczeniu. To ten sam przepis
wstawiony dwa razy.

Skąd: te same akty przeszły rozbiór więcej niż raz, różnymi biegami.
Znaczniki biegów w tych grupach: `segmentacja-prawo-miejscowe-2026-09-16-cytaty`
23 136, `segmentacja-prawo-miejscowe-2026-09-16` 3 056,
`…-dobor` 2 503, `przeskok-numeracji-2026-09-16-b` 553.

## Dlaczego mimo to nic nie usunąłem

Duplikat nie jest pojedynczym wierszem, tylko korzeniem poddrzewa: **4 668
z 14 624 późniejszych kopii ma jednostki podrzędne** (ustępy, punkty, litery)
wskazujące na nie przez `rodzic_id`. Usunięcie samego korzenia zostawiłoby te
dzieci bez rodzica, a usunięcie poddrzewa to osobny bieg z własnym rejestrem
cofnięcia i własnym sprawdzianem, że po zdjęciu kopii akt ma komplet jednostek.

To jest zadanie do wykonania, nie do doklejenia na końcu innego biegu.
Numerów nie blokuje: wszystkie 9 673 083 jednostki mają numer DanacoLex,
a kopia ma własny, więc zdjęcie poddrzewa będzie musiało zdjąć też jego wpisy
z `wspolne.indeks`.

## Zdjęte 17 września — bieg `45_kopie_jednostek_miejscowych.py`

Warunek zdjęcia był podwójny i oba człony musiały być spełnione: treść korzenia
identyczna co do md5 **oraz** poddrzewo kopii o identycznym zbiorze par
(ścieżka, odcisk treści) jak poddrzewo jednostki zachowanej. Sprawdzian wypadł
tak: **14 624 kopie, wszystkie 14 624 z poddrzewem zgodnym, zero rozbieżnych**.
Kopia nie niosła więc ani jednej jednostki, której nie ma pod zachowanym
korzeniem.

| | |
|---|---:|
| zdjęte jednostki (korzenie wraz z poddrzewami) | **67 257** |
| zdjęte wpisy rejestru numerów | 14 624 |
| jednostek miejscowych po biegu | 30 285 490 |

Sprawdziany po biegu, wszystkie na całej tabeli:

| sprawdzian | wynik |
|---|---:|
| powtórzone (ścieżka + kolejność) w akcie | **0** |
| jednostki wskazujące na nieistniejącego rodzica | **0** |
| wpisy rejestru numerów bez wiersza jednostki | **0** |
| akty, które straciły wszystkie jednostki | **0** |

Zachowywana była zawsze jednostka o najmniejszym `id`, czyli wstawiona
najwcześniej.

**Cofnięcie:** rejestr `naprawy.jednostki_kopie_zdjete_20260917` trzyma każdy
zdjęty wiersz w całości jako jsonb wraz z jego wpisem w `wspolne.indeks`.
Przywrócenie to wstawienie ich z powrotem z tego rejestru.
