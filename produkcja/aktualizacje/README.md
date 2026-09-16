# Obieg aktualizacji bazy Danaco LEX

Katalog obsługiwany przez warstwę silników (`dokumentacja/PLAN-SILNIKOW-LEX.md`).

- `dodane/<data>/`   — źródło aktualizacji, która weszła na produkcję
- `cofniete/<data>/` — aktualizacja odrzucona przez test albo cofnięta po pogorszeniu, z powodem
- `dziennik.jsonl`   — wiersz na bieg: zakres, wynik testu, decyzja, czas
- `STOP`             — obecność tego pliku wstrzymuje cały łańcuch aktualizacji przed pobraniem

Migawka produkcyjna: `/danaco/projekty/danaco-lex/bazy-danych/lex-migawka` — jeden plik nadpisywany co tydzień,
data w manifeście. Powstaje tylko przed synchronizacją niepustej aktualizacji.
