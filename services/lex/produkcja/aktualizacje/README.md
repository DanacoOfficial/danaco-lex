# Obieg aktualizacji bazy Danaco LEX

Katalog obsługiwany przez warstwę silników (`produkcja/silniki/`, runbook wczytania obok).

- `dodane/<data>/`   — źródło aktualizacji, która weszła na produkcję
- `cofniete/<data>/` — aktualizacja odrzucona przez test albo cofnięta po pogorszeniu, z powodem
- `dziennik.jsonl`   — wiersz na bieg: zakres, wynik testu, decyzja, czas
- `STOP`             — obecność tego pliku wstrzymuje cały łańcuch aktualizacji przed pobraniem

Migawka produkcyjna: `environments/production/databases/backups/<stempel>` — powstaje przed synchronizacją niepustej
aktualizacji (`produkcja/silniki/migawka.py`), data w manifeście. Warunek wejścia mierzy
`produkcja/bramka/wskaznik_trafien.py` na zbiorze `produkcja/bramka/zapytania-D.jsonl`.
