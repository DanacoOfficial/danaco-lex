---
name: POLACZENIE
description: Dane połączenia z bazą lex Danaco LEX — adresy, role, środowisko powłoki i Pythona, obsługa serwera; haseł w tym pliku nie ma
product: Danaco LEX
version: 1.0.0
date: 15.09.2026
mark: dokument roboczy — haseł nie wpisywać
---

# Danaco LEX — połączenie z bazą `lex`

| | |
|---|---|
| **Produkt** | Danaco LEX |
| **Rodzaj** | Instrukcja połączenia i obsługi serwera bazy |
| **Opis** | Gdzie stoi PostgreSQL 18, jakimi rolami się łączyć, skąd brać hasła i jak zatrzymać albo wznowić serwer. |
| **Producent** | Danaco Holding Group Sp. z o.o. |
| **Status** | Obowiązujący |
| **Data** | 2026-09-15 |

> **Haseł w repozytorium nie ma i nie będzie.** Leżą w
> `/danaco-server/danaco-projects/danaco-lex/bazy-danych/sekrety/` z prawami `600`.

---

## 1. Adres i role

| | |
|---|---|
| Host | `127.0.0.1` |
| Port | `5432` |
| Gniazdo uniksowe | `/danaco-server/danaco-projects/danaco-lex/bazy-danych/postgresql-18/gniazdo` |
| Baza | `lex` |
| Uwierzytelnienie | `scram-sha-256` po pętli zwrotnej, `peer` lokalnie |

| Rola | Do czego | Hasło |
|---|---|---|
| `lex_budowa` | właściciel; ładowacze, indeksacja, publikacja | `/danaco-server/danaco-projects/danaco-lex/bazy-danych/sekrety/lex_budowa.haslo` |
| `lex_odczyt` | usługa zapytań (rozdz. 13); wymuszony tryb tylko do odczytu | `/danaco-server/danaco-projects/danaco-lex/bazy-danych/sekrety/lex_odczyt.haslo` |

Hasła są już wpisane do `~/.pgpass` konta `admin` (dawniej `danaco-root`), więc `psql`
i `psycopg` łączą się bez pytania.

## 2. Powłoka

```bash
. /danaco-server/danaco-services/postgresql/app/srodowisko.sh
# ustawia PATH, LD_LIBRARY_PATH, PGDATA, PGHOST, PGPORT

psql -d lex -U lex_budowa -h 127.0.0.1
psql -d lex -U lex_odczyt -h 127.0.0.1     # tylko odczyt
```

Bez wczytania `srodowisko.sh` binaria nie wystartują — biblioteki
(`libpq`, `libicu`) leżą w prefiksie programu, nie w systemie.

## 3. Python

Środowisko `lex` z psycopg 3:

```bash
/danaco-server/danaco-projects/danaco-lex/.venv-lex/srodowisko/bin/python3 -c "import psycopg; print(psycopg.__version__)"
```

```python
import psycopg

DSN = "host=127.0.0.1 port=5432 dbname=lex user=lex_budowa"
with psycopg.connect(DSN) as pol, pol.cursor() as cur:
    cur.execute("SELECT count(*) FROM wspolne.sad")
    print(cur.fetchone()[0])
```

Ładowacze czytają zmienną `LEX_DSN`, gdy jest ustawiona.

## 4. Obsługa serwera

Serwerem zarządza systemd — nie uruchamiaj go `pg_ctl`, bo jednostka
straci nad nim kontrolę.

```bash
systemctl status  danaco-postgresql-18.service
sudo systemctl restart danaco-postgresql-18.service
sudo systemctl reload  danaco-postgresql-18.service   # po zmianie konfiguracji
journalctl -u danaco-postgresql-18.service -n 50
tail -f /danaco-server/danaco-services/logs/danaco-lex/production/postgresql/postgresql-$(date +%F).log
```

Jednostka jest włączona (`enabled`) — serwer wstaje po restarcie maszyny.

## 5. Gdzie co leży

| Element | Ścieżka |
|---|---|
| Binaria | `/danaco-server/danaco-services/postgresql/app/bin` |
| Katalog danych | `/danaco-server/danaco-projects/danaco-lex/bazy-danych/postgresql-18/lex` |
| Nastawy (źródło prawdy) | `baza/konfiguracja/danaco-lex.conf` → kopiowane do katalogu danych |
| Kontrola dostępu | `baza/konfiguracja/pg_hba.conf` |
| Jednostka systemowa | `produkcja/jednostki/danaco-postgresql-18.service` (odpis) → `/etc/systemd/system/` |
| Dzienniki serwera | `/danaco-server/danaco-services/logs/danaco-lex/production/postgresql/` |
| Archiwum dziennika zapisu | `/danaco-server/danaco-projects/danaco-lex/bazy-danych/wal-archiwum/` |
| Sekrety | `/danaco-server/danaco-projects/danaco-lex/bazy-danych/sekrety/` |

Po zmianie `danaco-lex.conf` w repozytorium przenieś plik do katalogu danych
i przeładuj serwer:

```bash
cp baza/konfiguracja/danaco-lex.conf /danaco-server/danaco-projects/danaco-lex/bazy-danych/postgresql-18/lex/
sudo systemctl reload danaco-postgresql-18.service
```

## 6. Założenie bazy od nowa

```bash
./baza/zaloz_baze.sh              # role, rozszerzenia, schematy, tabele, sprawdzenia
./baza/zaloz_baze.sh --sprawdz    # same sprawdzenia
# Warstwa ładowania jest do napisania od nowa: dawni ładowacze czytali materiał
# pośredni, którego nie ma. Baza buduje się z biblioteki (zrodla_biblioteka/).
```

Wszystkie kroki są powtarzalne. Ładowacz słowników robi `TRUNCATE` i wczytuje
od nowa, a niepowodzenie sprawdzenia liczb wycofuje całą transakcję.
