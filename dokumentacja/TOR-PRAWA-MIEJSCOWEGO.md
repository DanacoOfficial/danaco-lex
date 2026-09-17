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

## Zestaw odniesienia — gotowy, pomiar czeka na indeks

`kontrola/zapytania-odniesienia-miejscowe.tsv` — 200 pytań z **prawdą znaną
z materiału**, nie wymyślonych: zapytaniem jest przedmiot losowo wybranego aktu
(45–120 znaków, bez uchwał zmieniających, tylko akty z rozbiorem redakcyjnym),
a poprawną odpowiedzią ten właśnie akt. Ziarno losowania `20260917`, dobór
`ORDER BY md5(id || '20260917')`, żeby zestaw dał się odtworzyć co do wiersza:

```sql
SELECT a.id, a.wojewodztwo, a.rok, a.pozycja, a.typ, left(a.przedmiot, 90)
  FROM prawo_miejscowe_budowa.akt_miejscowy a
 WHERE a.przedmiot IS NOT NULL AND length(a.przedmiot) BETWEEN 45 AND 120
   AND a.przedmiot !~* 'zmian|zmieniaj'
   AND EXISTS (SELECT 1 FROM prawo_miejscowe_budowa.jednostka_redakcyjna j
                WHERE j.akt_id = a.id)
 ORDER BY md5(a.id::text || '20260917') LIMIT 200;
```

Miara do policzenia po dobudowaniu `jednostka_miejscowa_tekst_tsv`: udział pytań,
w których właściwy akt stoi w pierwszej dziesiątce toru, i średnie miejsce
trafienia — tak samo jak w `ZAPYTANIA-ODNIESIENIA.md` dla aktów centralnych.


## Pierwszy pomiar — poziom aktu, 17.09.2026

Zestaw odniesienia (200 pytań, prawda z materiału) przepuszczony przez indeks
`akt_miejscowy_przedmiot_tsv` — czyli po **przedmiocie i organie aktu**, bo
indeks nad treścią jednostek jeszcze się buduje.

| miara | wynik |
|---|---:|
| pytań | 200 |
| pytań bez `tsquery` (same stopwordy) | 0 |
| **trafienie w pierwszej dziesiątce** | **0,5250** |
| średnie miejsce trafienia | **2,09** |

Dla porównania tor centralny na własnym zestawie: 0,919 trafienia i 1,32 miejsca
(`ZAPYTANIA-ODNIESIENIA.md`) — ale tam pytanie idzie po brzmieniach przepisów,
a nie po samym opisie aktu.

Odczyt: gdy właściwy akt w ogóle wpada do dziesiątki, stoi w niej wysoko
(średnio drugi). Połowa pytań go nie znajduje, bo przedmiot jednego aktu bywa
co do słowa taki sam jak przedmiot kilkuset innych („uchwalenia budżetu gminy
na 2017 rok") — na poziomie aktu nie ma czym rozróżnić. To jest dokładnie ta
praca, którą wykona indeks nad treścią jednostek: rozróżnia nie opis, lecz
przepis. Pomiar do powtórzenia po jego dobudowaniu.
