---
name: POSTACIE-TEKSTU
description: Trzy postacie tekstu aktu — która skąd pochodzi, która stoi pod metryką aktu, którą wolno pokazać użytkownikowi i pod jakim podpisem
product: Danaco LEX
version: 1.0.0
date: 16.09.2026
mark: zasada obowiązująca
---

# Postacie tekstu aktu

| | |
|---|---|
| Stan | obowiązuje od 16 września 2026 r. |
| Podstawa | rozstrzygnięcie Operatora z 16 września 2026 r. |
| Zastępuje | trzymanie tekstu ujednoliconego w `akty.akt_tekst` obok tekstu ogłoszonego |
| Bieg wprowadzający | `baza/naprawy/37_postacie_tekstu.py`, etap `postacie-tekstu-2026-09-16` |

Dokument jest przeznaczony dla kogoś, kto buduje warstwę wyszukiwania. Rozstrzyga, co
wolno podać użytkownikowi jako tekst aktu, a czego nie wolno podać nigdy.

## Zasada

**Pod metryką aktu stoi wyłącznie to, co wydawca ogłosił pod tą pozycją dziennika.**

Tekst, którego nikt nie ogłosił — złożony przez rejestr ELI albo przez nas z brzmień
w bazie — jest brzmieniem nieurzędowym. Jest dostępny, ale nigdy nie występuje jako
tekst ogłoszony i nigdy nie stoi w tabeli tekstów urzędowych.

Zasada nie jest już konwencją: `akty.akt_tekst` ma ograniczenie `CHECK`, które wpisania
postaci nieurzędowej po prostu nie przyjmie.

## Trzy postacie

| Postać | Tabela | Kto złożył | Ma własną pozycję dziennika |
|---|---|---|---|
| `tekst ogloszony` | `akty.akt_tekst` | wydawca, pod tą właśnie pozycją | tak — tę |
| `tekst jednolity` | `akty.akt_tekst` | wydawca, obwieszczeniem | tak — obwieszczenia |
| `tekst ujednolicony (rejestr ELI)` | `akty.akt_tekst_zlozony` | rejestr ELI Kancelarii Sejmu | **nie** |
| `tekst ujednolicony (sklad Danaco LEX)` | `akty.akt_tekst_zlozony` | my, z brzmień w bazie | **nie** |

Nazwa postaci mówi sama, czym tekst jest i kto go złożył. Nawiasu nie wolno obcinać ani
skracać w warstwie prezentacji — to on niesie odpowiedzialność za tekst.

Obok nazwy postaci tabela pochodnych trzyma kolumnę `zlozyl` (`rejestr ELI` albo
`Danaco LEX`) — to samo rozstrzygnięcie w postaci nadającej się do filtrowania.

### tekst ogloszony

Brzmienie, które wydawca ogłosił pod tą pozycją Dziennika Ustaw albo Monitora Polskiego.
Stan prawny na dzień ogłoszenia — po nowelizacjach przepis może brzmieć inaczej.

Postać urzędowa. Wolno ją pokazać zawsze i bez zastrzeżeń.

### tekst jednolity

Urzędowy tekst jednolity ogłoszony obwieszczeniem Marszałka Sejmu. Ma własną pozycję
dziennika i własny plik w składzie — jest osobnym wydaniem aktu, nie jego wersją roboczą.

Postać urzędowa. Wolno ją pokazać zawsze; podpis ma wskazać pozycję obwieszczenia.

### tekst ujednolicony (rejestr ELI)

Tekst z naniesionymi zmianami, który rejestr ELI Kancelarii Sejmu utrzymuje przy akcie
(typ `U` w API ELI). **Nikt go nie ogłosił.** Nie ma pozycji dziennika, nie ma daty
ogłoszenia, nie jest źródłem prawa. Jego stan na dany dzień bywa nieaktualny — kolumna
`powod_oceny` mówi wprost, czy po dacie stanu weszły w życie nowelizacje.

Postać nieurzędowa. Wolno ją pokazać tylko na wyraźne pytanie o brzmienie po zmianach.

### tekst ujednolicony (sklad Danaco LEX)

Tekst złożony przez nas z brzmień przepisów obowiązujących na dzień biegu
(`baza/skladanie_tekstu_jednolitego.py`). Kolumna `powod_oceny` podaje, z ilu brzmień
i na jaki dzień. **Nikt go nie ogłosił** — powstał w naszej bazie.

Postać nieurzędowa. Wolno ją pokazać tylko na wyraźne pytanie o brzmienie po zmianach.

## Co wolno pokazać użytkownikowi

1. **Domyślnie — wyłącznie postać urzędową.** Zapytanie o tekst aktu, wynik
   wyszukiwania, cytat przepisu, zajawka w liście trafień: wszystko to bierze tekst
   z `akty.akt_tekst` i tylko stamtąd.
2. **Tekst ujednolicony wychodzi wyłącznie na wyraźne pytanie**, jak przepis brzmi po
   zmianach. Nie wchodzi do wyników wyszukiwania pełnotekstowego jako tekst aktu i nie
   zastępuje brakującego tekstu ogłoszonego.
3. **Zawsze pod podpisem.** Nad każdym tekstem nieurzędowym stoi zdanie:

   > Brzmienie nieurzędowe. Tekst nie został ogłoszony przez wydawcę; złożył go
   > *{rejestr ELI | skład Danaco LEX}*. Źródłem prawa jest tekst ogłoszony.

   Podpis idzie z kolumny `zlozyl`. Nie wolno go pominąć nawet wtedy, gdy użytkownik
   sam o tekst ujednolicony poprosił.
4. **Nigdy pod metryką aktu jako jego treść.** Tekst nieurzędowy nie występuje pod
   pozycją dziennika, nie dziedziczy jej daty ogłoszenia i nie jest cytowany jako ta
   pozycja.

## Akty bez postaci urzędowej

1 862 akty nie mają dziś ani tekstu ogłoszonego, ani urzędowego tekstu jednolitego —
ich jedyną treścią w bazie jest tekst ujednolicony w tabeli pochodnych. Po wejściu
zasady nie mają żadnego wiersza w `akty.akt_tekst`.

To dla warstwy wyszukiwania stan do obsłużenia wprost, nie awaria: akt istnieje, ma
metrykę i jednostki, ale jego treści urzędowej nie mamy. Wyszukiwarka pokazuje metrykę
i mówi, że tekstu ogłoszonego brak, a brzmienie nieurzędowe jest dostępne na żądanie.
Podstawienie tekstu ujednoliconego w miejsce brakującego tekstu ogłoszonego jest
dokładnie tą wadą, którą ta zasada zamyka.

## Dwa brzmienia nieurzędowe przy jednym akcie

1 730 aktów ma oba teksty ujednolicone naraz — rejestru ELI i nasz. Porównanie treści
pokazało, że **żadna z tych par nie jest tożsama**: to dwa różne złożenia, a nie kopia.
Dlatego klucz główny `akty.akt_tekst_zlozony` to `(akt_id, postac)`, a nie sam `akt_id`,
i oba brzmienia stoją obok siebie.

Gdy użytkownik pyta o brzmienie po zmianach, a dostępne są oba, pierwszeństwo ma
`tekst ujednolicony (rejestr ELI)` — pochodzi od Kancelarii Sejmu, choć nieurzędowo.
Nasze złożenie jest drogą zapasową i wolno je podać, gdy rejestr ELI tekstu nie ma
albo gdy użytkownik pyta o stan na dzień inny niż ten, na który rejestr utrzymuje tekst.

## Cofnięcie

Pełna kopia 1 862 wierszy zdjętych z `akty.akt_tekst` — wraz z treścią — leży
w `naprawy.cofniecie_postac_ujednolicony_20260916`. Cofnięcie zasady wymaga zdjęcia
ograniczenia `akt_tekst_postac_check` i przepisania wierszy z tego rejestru z powrotem.
