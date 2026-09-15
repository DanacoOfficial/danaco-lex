# danaco-lex

## Gdzie co leży

Wszystko, co należy do danaco-lex, leży pod `/danaco/projekty/danaco-lex`. Poza projektem nie
zakładaj katalogów tego projektu — Operator kasuje to, co nie stoi u swojego właściciela.

| Zasób | Ścieżka |
|---|---|
| Klaster PostgreSQL (baza `lex`) | `bazy-danych/postgresql-18` |
| Skład wektorowy Qdranta | `bazy-danych/qdrant/storage` |
| Migawki Qdranta | `bazy-danych/qdrant-migawki` |
| Archiwum WAL | `bazy-danych/wal-archiwum` |
| Kopie zapasowe (cel skryptu) | `bazy-danych/kopie` |
| Hasła i tokeny | `bazy-danych/sekrety` |
| Obieg aktualizacji | `produkcja/aktualizacje` |
| Odpisy jednostek systemd | `produkcja/jednostki` |

Poza projektem zostają tylko rzeczy, których przenieść się nie da: prawdziwe jednostki systemd
w `/etc/systemd/system` (w projekcie są ich odpisy) oraz obraz Qdranta w składzie dockera.

Połączenia: PostgreSQL `127.0.0.1:5432`, Qdrant `127.0.0.1:6333`, usługa zapytań `:8713`.

## Wejście na produkcję

**Zmiana nigdy nie idzie wprost na produkcję.** Obowiązuje układ: robocze → przedsionek → produkcja,
z poprzednim pokoleniem stojącym obok jako droga odwrotu.

1. **Buduj obok, nie w miejscu.** W PostgreSQL w schemacie z przyrostkiem `_budowa` (mechanizm
   `DANACO_LEX_SCHEMATY`, sprawdzian: `baza/indeksy/testy/test_podmiana_schematow.py`).
   W Qdrancie w kolekcji z przyrostkiem wersji.
2. **Sprawdź w przedsionku**, zanim cokolwiek zobaczy produkcja.
3. **Wejście to przestawienie wskaźnika, nie przepisanie danych** — przemianowanie schematu
   w PostgreSQL, alias kolekcji w Qdrancie. Operacja ma być atomowa i odwracalna w sekundy.
4. **Nie kasuj poprzedniego pokolenia** zaraz po podmianie. Dopóki stoi, cofnięcie jest natychmiastowe.

Zakazane na żywej bazie: `ALTER TABLE ... GENERATED` i inne przepisania tabeli (zamykają ją na
kilkadziesiąt minut), `DROP`/`TRUNCATE` bez kopii, indeksy bez `CONCURRENTLY`.

## Stan zabezpieczeń

Sprawdź, zanim ruszysz cokolwiek dużego: czy w `bazy-danych/kopie` jest pełna kopia i czy
`bazy-danych/qdrant-migawki` ma świeże migawki. Jeżeli nie — najpierw kopia, potem robota.
Kopię robi `baza/kopia/kopia_zapasowa.sh`, migawkę Qdranta `POST /collections/<nazwa>/snapshots`.

## Praca równoległa

Nad tą bazą bywa naraz kilka sesji. Przed dłuższym biegiem sprawdź `pg_stat_activity`, a zmiany
schematu uzgodnij — dwie równoległe podmiany tego samego schematu kończą się stanem pośrednim.
