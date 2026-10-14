# Runbook wczytania domknięcia na produkcję

Dla każdego silnika domknięcia (G1–G7) zatwierdzonego przez orkiestrację
(`zielone_swiatlo=true`) koordynator wykonuje ten sam ciąg. Nie skracać.

## Krok po kroku

1. **Przeczytaj werdykt** orkiestracji: `komenda_produkcyjna`, `ryzyko_regresji`,
   `ryzyko_zamkniecia_tabeli`, `praca_pozostala`. Werdykt czerwony → nie wczytuj,
   wróć do wykonawcy z uwagą.
2. **Suchy bieg jeszcze raz** na próbie u siebie — potwierdź metryki wykonawcy,
   nie ufaj na słowo.
3. **Migawka**, gdy silnik pisze do tabel produkcyjnych z ryzykiem:
   `produkcja/silniki/migawka.py`. Wektory (nowa kolekcja) migawki nie wymagają —
   kolekcję da się skasować i policzyć od nowa.
4. **Stan przed**: `produkcja/silniki/test_aktualizacji.py --data <g> --zapisz-stan`.
5. **Wczytanie partiami** komendą z werdyktu. Zmiany schematu tylko
   `CREATE INDEX CONCURRENTLY`; nigdy `ALTER … GENERATED` na tabeli w użyciu.
6. **Rejestr luk**: `kontrola/rejestr_luk.py` — pozycja domykana ma zejść do granicy.
7. **Wskaźnik trafień**: `produkcja/bramka/wskaznik_trafien.py pomiar` — spadek > 1 pp
   w którymkolwiek zestawie A1/A2/A3/C = pogorszenie.
8. **Decyzja**:
   - poprawa lub bez zmian wskaźnika → zostaw, dopisz krok, commit narzędzia;
   - pogorszenie → cofnij (odtwórz z migawki / skasuj kolekcję), źródło do analizy,
     wróć do wykonawcy.
9. **Przeładuj usługę** `danaco-lex-zapytania.service`, gdy zmiana dotyka słownika,
   torów albo kolekcji, i sprawdź trzy zapytania kontrolne na żywo.

## Kolejność wczytań (zależności z PLAN-DOMKNIECIA-BAZY)

G3 norma tezy → G1 segmentacja (przed wektorami jednostek) → G7 podpięcie
(korzysta z norm) → G2 treść orzeczeń → G6 wektory+tytuły jednostek →
G4 wektory tez → G5 wektory orzeczeń. Wektory na końcu: liczenie przed rozbiorem
byłoby pracą do powtórzenia. Każdy krok osobno, z pełnym runbookiem.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
