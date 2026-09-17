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

## Gałęzie prawa — piętro, którego wydawca nie prowadzi

Słownik ISAP jest płaski: 2 476 haseł bez nadrzędności. Piętro „prawo cywilne /
karne / administracyjne" **zrobiliśmy sami**, jawnie — cała mapa stoi w kodzie
(`baza/indeksy/mapa_haslo_galaz.py`), hasło rozpoznawane wzorcem nazwy, wzorce
czytane od najwęższego do najszerszego, pierwsze trafienie wygrywa.

| gałąź | haseł | aktów |
|---|---:|---:|
| Administracyjne | 146 | 33 907 |
| Konstytucyjne i ustrojowe | 64 | 30 470 |
| Finansowe i podatkowe | 120 | 19 193 |
| Gospodarcze | 133 | 19 054 |
| Międzynarodowe i europejskie | 32 | 16 723 |
| Pracy i ubezpieczeń społecznych | 60 | 9 655 |
| Zawodowe i dyscyplinarne | 30 | 6 466 |
| Karne | 28 | 4 040 |
| Cywilne | 34 | 3 995 |
| Rodzinne i opiekuńcze | 25 | 2 011 |
| **przypisane razem** | **672** | **145 514** |
| **bez gałęzi** | **691** | **32 493** |

### Trzy błędy złapane na własnej mapie

Pierwsze wydanie mapy miało wady, które widać było dopiero po przejrzeniu, co
złapał każdy wzorzec (`--diagnoza` pokazuje wzorzec → hasła → ciężar):

| błąd | skutek | poprawka |
|---|---|---|
| ogólne `umow` w gałęzi cywilnej | **„umowy międzynarodowe", 9 418 aktów, szło do prawa cywilnego** | gałąź międzynarodowa czytana przed cywilną |
| rdzeń `prac` | „współpraca zagraniczna" i „opracowanie" wpadały do prawa pracy | wzorce dokładne (`pracow`, `kodeks pracy`, `czas pracy`…) plus wyjątki `wspolprac`, `opracow` |
| rdzeń `cywiln` | „służba cywilna", „obrona cywilna", „lotnictwo cywilne" szły do prawa cywilnego | wyjątki gałęzi |

Stąd w kodzie trzeci element każdej pozycji leksykonu: **wyjątki**, które zdejmują
zachłanność rdzenia. Sprawdzian jest jawny i powtarzalny — `--diagnoza` wypisuje
dwadzieścia pięć najcięższych wzorców z tym, co złapały.

**82 % ciężaru zasobu ma gałąź.** Pozostałe 676 haseł to długi ogon (średnio
47 aktów na hasło) — stoją nadal na półce „Dziedziny prawa" i **nie dostają
gałęzi na siłę**: zgadywanie byłoby gorsze niż jawna luka. Mapa nie zmienia
przypisania aktu do hasła — akt należy tam, gdzie wstawił go wydawca; dokładamy
tylko piętro nad hasłami.

## Czego nadal brakuje

1. 676 haseł długiego ogona bez gałęzi — do domknięcia ręcznie, hasło po haśle.
2. **27 873 akty centralne nie mają żadnego hasła** wydawcy — nie wpadną na
   żadną półkę tematyczną.
3. **1,82 mln aktów spoza Dz.U. i M.P.** (prawo miejscowe, UE, resorty,
   samorządy) **nie ma haseł w ogóle**. Dla nich półkami są dziś: terytorium,
   organ, rodzaj aktu i rok — wszystkie mamy w komplecie.
4. Kodeksy stoją jako **akt**, nie jako drzewo „księga → tytuł → dział → art.".
   Jednostki są w bazie z numerami; brakuje tylko wykazu poziomów wyższych niż
   artykuł dla tych 14 aktów.
