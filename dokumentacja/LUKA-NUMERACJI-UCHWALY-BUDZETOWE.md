# 45 541 uchwał odrzuconych przez bramkę „luka w numeracji" — rozpoznanie

| | |
|---|---|
| Stan | rozpoznane 17 września 2026, **naprawa niewykonana** |
| Powód w kolejce | `segmentacja: znacznik paragrafu został w treści jednostki — luka w numeracji` |
| Aktów | 45 541 — największa pojedyncza grupa odrzutów rozbioru prawa miejscowego |

## Co robi bramka

`baza/segmentacja/lokalne_jednostki.py`, funkcja `_znacznik_zostal`: jeżeli
w treści już wyciętej jednostki został kolejny znacznik `§ N.`, to znaczy, że
rozbiór go przeoczył — akt idzie do kolejki zamiast wejść z dziurawą numeracją.
Bramka jest słuszna i tego nie zmieniam.

## Czego bramka nie odróżnia

Uchwała zmieniająca budżet przytacza w swojej treści **cudzą numerację**.
Przykład zmierzony, `DzUrzWoj-mazowieckie_2022_03157.txt` (uchwała
nr XLVI/428/2022 Rady Miejskiej w Zakroczymiu):

```
§ 1. W uchwale nr XLIV/405/2021 Rady Miejskiej w Zakroczymiu z dnia
30 grudnia 2021 r. … wprowadza się następujące zmiany:
 1) §1 otrzymuje brzmienie:
   "§ 1. Ustala się dochody budżetu gminy w łącznej kwocie 40 904 772,57 zł …";
 2) §2 otrzymuje brzmienie:
   "§ 2. Ustala się wydatki budżetu gminy …";
 3) § 5 otrzymuje brzmienie:
  "§ 5. 1. Ustala się rezerwę ogólną …".
 § 2. Wykonanie powierza się Burmistrzowi Zakroczymia.
 § 3. Uchwała wchodzi w życie z dniem podjęcia …
```

Akt ma **trzy własne paragrafy** (1, 2, 3). Wewnątrz § 1 stoi pięć znaczników
cudzych: `§1`, `§ 1.`, `§2`, `§ 2.`, `§ 5.` — trzy z nich w cudzysłowie, dwa
w powołaniu bez cudzysłowu i bez kropki.

## Co reguła już umie, a czego nie

W kodzie stoją cztery zabezpieczenia:

| zabezpieczenie | co wyłapuje |
|---|---|
| `_bez_cytatow` | znacznik w cudzysłowie `„…”`, `"…"`, `»…«` |
| `WZ_ZNACZNIK_ZOSTAL` z `(?<![„"])` | znacznik tuż za znakiem cudzysłowu |
| `WZ_ZWROT_ZMIANY` / `…_PRZED` | `§ 4. otrzymuje brzmienie` po obu stronach znacznika |
| `WZ_JEDNOSTKA_ZMIENIAJACA` | jednostka mówiąca „w uchwale nr … wprowadza się następujące zmiany" |

Ostatnie z nich powinno przepuścić ten akt w całości, a mimo to akt **jest
w kolejce**. Znaczy to, że znacznik uznany za lukę stoi w **innej jednostce niż
ta, która niesie zwrot zmieniający** — rozbiór wyciął § 1 krócej, niż sięga
wyliczenie zmian, i ogon z cudzą numeracją trafił do kolejnej jednostki, gdzie
żadne z czterech zabezpieczeń go już nie tłumaczy.

## Co trzeba sprawdzić przed poprawką

1. Na którym znaczniku rozbiór tnie § 1 — czy nie na `§ 2.` z przytoczenia
   złożonego bez cudzysłowu (wiersz `2) §2 otrzymuje brzmienie:`).
2. Czy sygnał „akt jest zmieniający" nie powinien działać **na poziomie aktu**,
   a nie jednostki: skoro przedmiot mówi „zmieniająca uchwałę", cudza numeracja
   w treści jest spodziewana wszędzie, nie tylko w jednostce ze zwrotem.
3. Czy po zdjęciu bramki dla takich aktów numeracja własna (1, 2, 3) jest ciągła
   — jeżeli tak, rozbiór jest prawidłowy i akt może wejść.

**Poprawki nie wprowadzam bez tego sprawdzenia.** Bramka chroni przed aktem
z dziurawą numeracją wpuszczonym po cichu; jej rozluźnienie na ślepo zamieniłoby
45 541 aktów w kolejce na nieznaną liczbę aktów z niepełnym rozbiorem w bazie.
Sprawdzenie wymaga uruchomienia rozbioru na próbce, czego w tej chwili nie mogę
zrobić — zapisuję więc rozpoznanie, a nie zmianę w kodzie.
