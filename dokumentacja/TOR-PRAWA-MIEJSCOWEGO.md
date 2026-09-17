---
name: TOR-PRAWA-MIEJSCOWEGO
description: Prawo miejscowe wchodzi do wyszukiwania — osobny tor usługi zapytań, indeksy pełnotekstowe gałęzi spoza aktów centralnych
product: Danaco LEX
version: 1.0.0
date: 17.09.2026
mark: opracowanie wykonawcze
---

# Prawo miejscowe wchodzi do wyszukiwania

## Co było nie tak

Usługa zapytań (`uslugi/zapytania`) pytała **wyłącznie** o akty centralne
(`akty.brzmienie`, `akty.jednostka`), orzecznictwo i tezy. Cztery gałęzie stały
w bazie niewidzialne dla wyszukiwania:

| gałąź | aktów | jednostek |
|---|---:|---:|
| prawo miejscowe | 1 668 323 | 11,5 mln |
| prawo Unii Europejskiej | 108 209 | — |
| dzienniki resortowe | 28 409 | — |
| samorządy zawodowe | 11 420 | — |

Sprawdzone wprost: `grep` po nazwach schematów w `uslugi/zapytania/*.py` nie
zwracał nic, a w `pg_indexes` żadna z tych gałęzi nie miała indeksu GIN. Prawnik
pytający „opłata targowa Czempiń" dostawał ustawę o opłatach lokalnych i nigdy
uchwały, która tę opłatę ustala.

## Co zrobiono

**Indeksy pełnotekstowe** (wszystkie `CREATE INDEX CONCURRENTLY`, słownik
`polski`, bez przepisywania tabel):

| indeks | tabela |
|---|---|
| `jednostka_miejscowa_tekst_tsv` | `prawo_miejscowe_budowa.jednostka_redakcyjna` (treść jednostki) |
| `akt_miejscowy_przedmiot_tsv` | `prawo_miejscowe_budowa.akt_miejscowy` (przedmiot + organ) |
| `akt_resortowy_tytul_tsv` | `dzienniki_resortowe_budowa.akt_resortowy` |
| `samorzady_akt_tytul_tsv` | `samorzady_budowa.akt` |
| `akt_ue_tytul_tsv`, `tekst_ue_tsv` | `prawo_ue_budowa` |

**Prawa odczytu**: użytkownik usługi `lex_odczyt` nie miał `USAGE` na tych
schematach — pierwsze uruchomienie toru kończyło się `permission denied`.
Nadane `USAGE` + `SELECT` wraz z `ALTER DEFAULT PRIVILEGES`, żeby nowe tabele
gałęzi nie wymagały powtórki.

**Tor `TorPrawaMiejscowego`** (`uslugi/zapytania/tory.py`) — osobna lista
składana RRF-em razem z pełnotekstowym i wektorowym, nie domieszka do listy
centralnej: prawo miejscowe odpowiada na inne pytania niż ustawa i nie ma się
z nią przepychać o ten sam wiersz wyniku. Trafienia mają
`rodzaj='jednostka-miejscowa'`, więc złożenie RAG składu aktów centralnych ich
nie dotyczy i nie zgłasza braku. Numer DanacoLex dokłada `wspolne.indeks`
(w tabeli jednostek miejscowych kolumny `nr` nie ma).

Schemat gałęzi bierze się z `LEX_SCHEMAT_PRAWO_MIEJSCOWE` (domyślnie
`prawo_miejscowe_budowa`) — po przemianowaniu na produkcję wystarczy zmienna,
bez zmiany kodu.

## Czego ten dokument jeszcze nie mówi

Pomiaru trafności toru — jest do wykonania po dobudowaniu indeksów, tym samym
zestawem odniesienia co `ZAPYTANIA-ODNIESIENIA.md`, ale z pytaniami o materię
lokalną (opłaty, plany zagospodarowania, statuty, regulaminy).
