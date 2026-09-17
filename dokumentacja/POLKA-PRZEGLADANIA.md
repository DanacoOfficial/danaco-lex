---
name: POLKA-PRZEGLADANIA
description: Drzewo przeglądania aktów — kodeksy, hasła przedmiotowe wydawcy, terytorium; czego wciąż brakuje do pełnego drzewa dziedzin
product: Danaco LEX
version: 1.0.0
date: 17.09.2026
mark: pierwsza warstwa zbudowana
---

# Przeglądanie aktów bez znajomości numeru

## Czego brakowało

Baza umiała **szukać** (po treści, po adresie, po znaczeniu), ale nie umiała
**pokazać półek**. Użytkownik, który chce kliknąć „Kodeks cywilny" albo „podatki",
nie miał gdzie kliknąć: jedynym podziałem był publikator i rok (`DzU/2005/1398`).

## Kształt drzewa

Jedno kliknięcie **nie** prowadzi do kodeksu. Drzewo ma trzy piętra nad aktem:

```
Prawo krajowe — Dziennik Ustaw i Monitor Polski   164 434 akty
├── Dziedziny prawa                               1 363 pozycje
│     ordery, odznaczenia i odznaki  11 483 · umowy międzynarodowe 9 418
│     ochrona przyrody 2 039 · sędziowie 1 988 · pomoc finansowa 1 795 …
├── Rodzaje aktów                                 46 pozycji
│     Rozporządzenie 21 172 · Postanowienie 16 993 · Obwieszczenie 9 774 …
└── Ustawy kodeksowe                              14 pozycji
      „Ustawa z dnia 23 kwietnia 1964 r. — Kodeks cywilny" …
Prawo miejscowe                                   1 674 630 aktów
├── Województwa 16   └── Rodzaje aktów 22
Prawo Unii Europejskiej                           108 209 aktów  └── Rodzaje 29
Dzienniki urzędowe ministrów i urzędów centralnych 28 409        └── Publikatory 41
Samorządy zawodowe                                11 420         └── Izby 12
```

**Nazwy są urzędowe, nie skrótowe.** Kodeks stoi jako
„Ustawa z dnia 23 kwietnia 1964 r. — Kodeks cywilny", a nie „KC"; skrót zostaje
w polu `kod` jako klucz techniczny, do adresowania.

## Co zbudowano — wyłącznie z danych wydawcy

`wspolne.polka`, bieg `polka-przegladania-2026-09-17`
(`baza/indeksy/polka_przegladania.py`):

| półka | pozycji | skąd |
|---|---:|---|
| **Kodeksy** | **14** | akt w mocy ze skrótem własnym i słowem „kodeks" w tytule: KC, KK, KKS, KKW, KM, KP, KPA, KPC, KPK, KPSW, KRIO, KSH, KW, KWyb — każdy z adresem trwałym i numerem DanacoLex |
| **Hasła przedmiotowe wydawcy** | **1 363** | `wspolne.haslo_przedmiotowe` (ISAP), liczone aktami **w mocy**: ordery i odznaczenia 11 483, umowy międzynarodowe 9 418, ochrona przyrody 2 039, sędziowie 1 988, rolnictwo 1 794… |
| **Prawo miejscowe po terytorium** | **16** | województwa z liczbą aktów |

W usłudze: `GET /przegladaj` → półki, `GET /przegladaj/kodeksy` → kodeksy
z adresami, `GET /przegladaj/hasla` → hasła z licznikami,
`GET /przegladaj/haslo/<id>` → akty w mocy opisane tym hasłem.

**Żaden akt nie dostał tu klasyfikacji wymyślonej przez nas** — półka pokazuje
to, czym opisał go wydawca. Zasada z `KLASYFIKACJA-AKTOW.md` została.

## Czego nadal brakuje — i to jest realna dziura

1. **Gałąź prawa nad hasłami.** `wspolne.galaz` ma 10 gałęzi (cywilne, karne,
   administracyjne, pracy i ubezpieczeń, finansowe i podatkowe…), ale **żadne
   hasło ani akt nie jest do nich podpięty**. Bez tego nie ma górnej półki
   „prawo cywilne → …". Spięcie 2 476 haseł z 10 gałęziami jest do zrobienia
   i jest pomocą nawigacyjną, nie przeklasyfikowaniem aktów — ale wymaga decyzji
   Operatora, bo to nasza mapa, nie wydawcy.
2. **27 873 akty centralne nie mają żadnego hasła** wydawcy — nie wpadną na
   żadną półkę tematyczną.
3. **1,82 mln aktów spoza Dz.U. i M.P.** (prawo miejscowe, UE, resorty,
   samorządy) **nie ma haseł w ogóle**. Dla nich półkami są dziś: terytorium,
   organ, rodzaj aktu i rok — wszystkie mamy w komplecie.
4. Kodeksy stoją jako **akt**, nie jako drzewo „księga → tytuł → dział → art.".
   Jednostki są w bazie z numerami; brakuje tylko wykazu poziomów wyższych niż
   artykuł dla tych 14 aktów.
