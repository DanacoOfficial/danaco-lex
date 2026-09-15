---
name: PUBLIKACJA
description: Jak uruchomić i sprawdzić opublikowaną warstwę Danaco LEX — usługa zapytań, repozytorium przeglądalne, punkt wejścia dla agenta, walidacja i kopia
product: Danaco LEX
version: 1.0.0
date: 15.09.2026
mark: runbook — polecenia do przepisania wprost
---

# Publikacja Danaco LEX — runbook

| | |
|---|---|
| **Produkt** | Danaco LEX |
| **Rodzaj** | Runbook publikacji i sprawdzenia zdrowia |
| **Opis** | Co jest opublikowane, jednym poleceniem uruchamiane i jednym sprawdzane: usługa zapytań dla agenta, repozytorium przeglądalne, walidacja przed publikacją, kopia. |
| **Producent** | Danaco Holding Group Sp. z o.o. |
| **Twórca** | Dariusz Naharnowicz |
| **Status** | Stan zmierzony 15.09.2026 03:45 UTC |

**Informacje szczegółowe dokumentu:**

| | |
|---|---|
| **Tytuł** | Publikacja Danaco LEX — runbook |
| **Klasa dokumentu** | Runbook |
| **Odbiorcy** | Operator · agent korzystający z bazy · dyżurny sesji |
| **Przeznaczenie** | Doprowadza rozdz. 15 planu do postaci wykonalnej: jedno polecenie startu, adres, sprawdzenie zdrowia, przykładowe zapytanie z wynikiem, a także jawny wykaz tego, czego do publikacji w rozumieniu litery planu brakuje |
| **Zakres** | usługa zapytań `uslugi/zapytania` · repozytorium przeglądalne rozdz. 14 · punkt wejścia dla agenta · walidacja rozdz. 15 · kopia |
| **Poza zakresem** | interfejs użytkownika · dobór modeli agenta · bieg tygodniowy aktualizacji |
| **Dokument nadrzędny** | [Plan budowy i indeksacji](PLAN-BUDOWY-I-INDEKSACJI.md) rozdz. 13–15 |
| **Dokumenty powiązane** | [Walidacja bazy](WALIDACJA-BAZY.md) · [Stan budowy](STAN-BUDOWY.md) · [Manifest bazy](MANIFEST-BAZY.md) · [Decyzje Operatora](DECYZJE-OPERATORA.md) · [Połączenie z bazą](../baza/POLACZENIE.md) |

---

## 1. Co w tym projekcie znaczy „publikacja”

Rozdz. 15 planu opisuje publikację jako **zamianę nazw schematów**:
`akty_budowa` → `akty` i tak dalej. Tego kroku **nie ma czego wykonać** —
budowa poszła wprost do schematów docelowych (`wspolne`, `akty`, `orzecznictwo`,
`pismiennictwo`, `repozytorium`); jedyny schemat roboczy to `orzecznictwo_budowa`,
który nie jest kopią cienia żadnego schematu produkcyjnego. Usługa czyta
schematy docelowe od razu, więc publikacją jest tu **udostępnienie warstwy
odczytu**, a nie przełączenie:

| Składnik publikacji | Gdzie | Stan 15.09.2026 03:45 |
|---|---|---|
| Usługa zapytań (rozdz. 13) | `uslugi/zapytania`, `127.0.0.1:8713` | **stoi, odpowiada z PostgreSQL** |
| Repozytorium przeglądalne (rozdz. 14) | punkt `/repozytorium/{drzewo}/{ścieżka}` tej samej usługi | **stoi, oba drzewa** |
| Punkt wejścia dla agenta | dziewięć punktów HTTP, JSON w obie strony | **stoi, osiem z dziewięciu sprawdzonych** |
| Walidacja przed publikacją (rozdz. 15) | `kontrola/walidacja_budowy.py` → [WALIDACJA-BAZY.md](WALIDACJA-BAZY.md) | **niespełniona — 5 kontroli czerwonych** |
| Kopia `pg_basebackup` i migawka Qdrant | `/danaco/bazy-danych/kopie/`, `/danaco/bazy-danych/qdrant-migawki/` | **nie wykonana** |

Wniosek jednym zdaniem: **warstwa odczytu jest uruchomiona i odpowiada, ale
w rozumieniu warunku z rozdz. 15 baza nie jest jeszcze dopuszczona do
publikacji** — powody w rozdz. 5 tego dokumentu.

---

## 2. Usługa zapytań — jedno polecenie

Usługa **nie ma interfejsu dla człowieka**: wejście i wyjście to JSON,
odbiorcą jest agent. Nasłuchuje wyłącznie na pętli zwrotnej.

```bash
cd /danaco/projekty/danaco-lex
./uslugi/uruchom.sh start          # podnosi w tle; gdy już stoi, drugiej nie uruchamia
```

| Element | Wartość |
|---|---|
| Adres | `http://127.0.0.1:8713` (wyłącznie pętla zwrotna — rozdz. 13.3) |
| Proces | `python -m uslugi.zapytania.usluga`, środowisko `/danaco/programy/srodowiska/wiedza` |
| Rola w bazie | `lex_odczyt` z wymuszonym `default_transaction_read_only` |
| Dziennik | `dzienniki/usluga-zapytan.log` |
| Rozgrzewanie | gniazdo otwiera się od razu, model zanurzeń BGE-M3 dogrzewa się w tle (~5 s) |
| Skład danych | wybierany samoczynnie: PostgreSQL, gdy `akty.jednostka` i `orzecznictwo.orzeczenie` są zapełnione; inaczej indeks przejściowy `uslugi/indeksy/lex.sqlite`. Każda odpowiedź niesie pole `zrodlo_danych` |

Pozostałe polecenia tego samego skryptu:

```bash
./uslugi/uruchom.sh stan                       # proces, port, GET /stan
./uslugi/uruchom.sh zapytanie "art. 415 kc" 3  # przykładowe zapytanie
./uslugi/uruchom.sh dziennik 40                # ogon dziennika
./uslugi/uruchom.sh restart                    # po zmianie kodu usługi
./uslugi/uruchom.sh stop
```

### 2.1 Sprawdzenie zdrowia

```bash
./uslugi/uruchom.sh stan
```

Zdrowa odpowiedź zaczyna się od `"zrodlo_danych": "postgresql"`, a dalej niesie
ostatni bieg **każdego** etapu z `wspolne.dziennik_biegow` — liczby nigdy nie są
liczone na żywo (rozdz. 13.3). Pomiar 15.09.2026 03:45: proces stoi, port
nasłuchuje, `GET /stan` odpowiada w rzędzie 1 ms.

Trzy rzeczy, które warto sprawdzić poza samą usługą:

```bash
curl -s http://127.0.0.1:6333/collections/lex_przepisy | jq .result.points_count   # 56 742
curl -s http://127.0.0.1:6333/collections/lex_akty     | jq .result.points_count   # 155 039
psql -h 127.0.0.1 -U lex_budowa -d lex -c 'SELECT * FROM wspolne.stan_budowy;'
```

### 2.2 Przykładowe zapytanie z wynikiem

```bash
./uslugi/uruchom.sh zapytanie "art. 415 kc" 1
```

Odpowiedź (skrócona; pełna waży ponad 60 KB, bo niesie dwadzieścia orzeczeń z tezami
w pełnym brzmieniu, wszystkie linie jednostki i wszystkie komentarze):

```json
{
 "zapytanie": "art. 415 kc",
 "rozbior": {"rodzaj": "przepis", "adresowane": true, "akt_skrot": "KC", "jednostka": "415"},
 "tor": "dosłowny",
 "pominieto": ["wektorowy — trafienie adresowane zwarło obwód",
               "pełnotekstowy — trafienie adresowane zwarło obwód"],
 "zrodlo_danych": "postgresql",
 "wynikow": 1,
 "wyniki": [{
   "nr": "[DanacoLex nr 0170892338]",
   "adresowane": true,
   "przepis": {
     "akt": {"eli": "DU/1964/93", "nazwa_potoczna": "Kodeks cywilny", "skrot": "KC"},
     "numer_kanon": "415",
     "brzmienie": "Art. 415. Kto z winy swej wyrządził drugiemu szkodę, obowiązany jest do jej naprawienia.",
     "obowiazuje": "[2016-02-17,)",
     "brzmienia_historyczne": 2
   },
   "orzeczenia": [{"nr": "[DanacoLex nr 0000265829]", "sygnatura": "III CK 271/02",
                   "sad": "Sąd Najwyższy", "organ": "SN", "data": "2003-11-21",
                   "stan_tezy": "z-teza", "cytowan": 32, "tezy": ["…"]}],
   "orzeczen_razem": 2057,
   "linie": [{"nr": "[DanacoLex nr 0173931634]", "rodzaj": "budowana", "orzeczen": 94,
              "pochodzenie": "linia_z_cytowan", "cytowan": 93, "wiazan_mocnych": 28,
              "ugruntowana": true, "orzeczenie_wiodace": "[DanacoLex nr 0000927553]"}],
   "komentarze": [{"…": "dwa komentarze w pełnej treści"}],
   "kolejka": {"orzeczen_bez_przepisu_glownego_w_akcie": 868296}
 }]
}
```

Trzy rodzaje zapytań sprawdzone tego samego dnia:

| Zapytanie | Rozbiór | Tor | Czas | Wynik |
|---|---|---|---:|---|
| `art. 415 kc` | przepis, adresowane | dosłowny | **91 ms** | art. 415 KC na pozycji 1; 2 057 orzeczeń z tym przepisem głównym, 461 linii (pierwsza ugruntowana, 28 mocnych wiązań), 2 komentarze |
| `III CZP 34/20` | sygnatura, adresowane | dosłowny | **1,3 ms** | orzeczenie SN z 2021-07-06 |
| `odpowiedzialność za szkodę wyrządzoną z winy` | opisowe | wektorowy | **308 ms** | art. 711 k.c. na pozycji 1 |

Czas zapytania adresowanego mieści się w budżecie planu (10 ms dla samego
wyszukania; 91 ms w tabeli to **całe** złożenie RAG — dwadzieścia orzeczeń
z tezami i komentarze). Zapytanie opisowe budżetu 90–120 ms **nie dotrzymuje**
i dotrzymać nie może: samo zanurzenie BGE-M3 na procesorze to rząd 150 ms,
a karty graficznej serwer nie ma.

---

## 3. Repozytorium przeglądalne (rozdz. 14)

Ten sam proces, punkt `/repozytorium/{drzewo}/{ścieżka}`. Liczniki są policzone,
nie liczone przy odsłonie.

```bash
curl -s http://127.0.0.1:8713/repozytorium/akty | jq '.drzewa[] | {drzewo, pozycji}'
curl -s http://127.0.0.1:8713/repozytorium/orzecznictwo/SN | jq .wezel
```

| Drzewo | Układ | Pozycji | Przekrój stanu tez na korzeniu |
|---|---|---:|---|
| `akty` | gałąź prawa → rodzaj aktu → akt → jednostka | 155 039 | z tezą 750 191 · z autotezą 44 235 · bez tezy 1 217 657 |
| `orzecznictwo` | rodzaj organu → apelacja → okręg → sąd → wydział → rocznik → orzeczenie | 2 871 304 | liczniki na każdym węźle; SN: 204 213 pozycji (11 945 · 27 039 · 165 229) |

Przekrój „bez tezy / z tezą / z autotezą" liczy `fragment-uzasadnienia`
jako **bez tezy** — decyzja 43.

---

## 4. Punkt wejścia dla agenta

Dziewięć punktów z rozdz. 13.3. Wejście i wyjście to JSON; treść prawa pochodzi
wyłącznie z bazy.

| Punkt | Stan 15.09 03:45 | Uwaga |
|---|---|---|
| `POST /zapytanie` | **działa** | `{"tekst": "…", "stan_na": "RRRR-MM-DD", "limit": 10}` |
| `GET /danacolex/{nr}` | **działa** | numer **dziesięciocyfrowy**, z zerami wiodącymi (`0000265829`) |
| `GET /akty/{eli}` | **działa** | akt z pełnym tekstem i wykazem jednostek |
| `GET /akty/{eli}/{jednostka}` | **działa** | np. `/akty/DU/1964/93/art-415` |
| `GET /akty/{eli}/{jednostka}/brzmienia` | niesprawdzone | |
| `GET /orzeczenia/{nr}` | **działa** | treść, tezy, przepis główny, liczba cytowań |
| `GET /orzeczenia/{nr}/linia` | **działa** | linie z decyzji 44–45 są już w bazie: 553 466, z tego 40 096 ugruntowanych |
| `GET /repozytorium/{drzewo}/{ścieżka}` | **działa** | rozdz. 14 |
| `GET /stan` | **działa** | liczby z ostatniego biegu każdego etapu |

Odpowiedź jest poprawnym JSON-em według RFC 8259 — sprawdzone parserem
ścisłym. Trafienie adresowane niesie `"adresowane": true` i `"wynik_rrf": null`
zamiast liczby (wcześniej wychodziła stąd stała `Infinity`, której JSON nie zna
i która wywracała ścisłe parsery).

---

## 5. Warunek publikacji z rozdz. 15 — czego brakuje

Walidację prowadzi `kontrola/walidacja_budowy.py`; jej wynik to
[WALIDACJA-BAZY.md](WALIDACJA-BAZY.md) oraz `bazy/WALIDACJA-20260915.json`.

```bash
python-lex kontrola/walidacja_budowy.py
```

Bieg z 15.09.2026 03:43: **76 kontroli — 59 zielonych, 5 czerwonych, 3 opisane,
9 pomiarów** → `warunek_publikacji.spelniony = false`. Czerwone:

1. **Gałęzie prawa niezatwierdzone** — 0 z 10 ma `zatwierdzony = true`.
   To warunek wprost z planu 15 i jedyny, którego nie zdejmie żaden bieg:
   wymaga rozstrzygnięcia Operatora.
2. `pismiennictwo.teza` — 887 679 z 1 107 478; brakujących **219 799 odłożonych tez
   nie ma w `wspolne.kolejka_reczna`**, są tylko w `dzienniki/tezy-wczytanie.json`.
3. `orzecznictwo.cytowanie` — 4 266 733 wobec 4 365 942 z metryki grafu.
4. **446 autotez wstrzymanych decyzją 35 dostało numer DanacoLex** — `autoteza.nr`
   wypełnione u wszystkich 46 967, a ma być u 46 521.
5. `orzecznictwo.cytowanie` nie ma kolumny `przeslanka`, więc reguły „do miar wpływu
   tylko 80 640 krawędzi” nie da się na bazie ani wymusić, ani sprawdzić.

Do tego jedna wada zmierzona przy sprawdzaniu punktów usługi, nieobjęta
walidatorem:

> **Adres trwały jednostki w `wspolne.indeks` nie zgadza się z aktem**:
> 365 480 z 374 584 jednostek (97,6 %) ma `adres_trwaly` wskazujący inny akt
> niż `(akty.akt.eli, akty.jednostka.numer_kanon)`. Numer DanacoLex i treść są
> poprawne — rozjeżdża się sam adres, bo rejestr zbudowano na `artykuly.id`
> sprzed wczytania `akty.jednostka`. Skutek: pole `adres` w odpowiedzi usługi
> wprowadza w błąd, a zasada „adres trwały jest tożsamością" (rozdz. 4.2 i 14)
> jest naruszona. Naprawa: przeliczyć `katalogowanie/rejestr_danacolex.py`
> na wczytanych tablicach i przeładować `./baza/importuj_indeks_danacolex.sh`
> (jedna transakcja, `setval` w środku). **Usługa nie rozwiązuje adresów po
> tym polu** — `/akty/{eli}/{jednostka}` chodzi po `(eli, numer_kanon)` — więc
> wada psuje wyświetlany adres, nie wyszukiwanie.

## 6. Kopia — do wykonania po zdjęciu warunku

Nie wykonana. Polecenia z planu 15, do uruchomienia dopiero po zielonej walidacji:

```bash
. /danaco/programy/postgresql-18/srodowisko.sh
pg_basebackup -h 127.0.0.1 -U lex_budowa -D /danaco/bazy-danych/kopie/lex-$(date +%Y%m%d) \
              -Ft -z -Xs -P                       # rząd 15 minut dla 39 GB
curl -X POST http://127.0.0.1:6333/collections/lex_przepisy/snapshots
curl -X POST http://127.0.0.1:6333/collections/lex_akty/snapshots
```

Sprawdzenie kopii: odtworzenie do katalogu tymczasowego i `SELECT count(*)`
z `akty.akt`, `orzecznictwo.orzeczenie`, `pismiennictwo.komentarz` zgodne
z produkcją.

---

## 7. Gdy usługa zawiedzie

| Objaw | Przyczyna | Co zrobić |
|---|---|---|
| `"blad": "UndefinedColumn: …"` | kod usługi rozmija się ze schematem po cudzym `ALTER TABLE` | `./uslugi/uruchom.sh dziennik`, poprawić zapytanie w `uslugi/zapytania/zlozenie.py`, `restart` |
| `"zrodlo_danych": "pliki"` mimo zapełnionej bazy | usługa sprawdza skład co 30 s | odczekać, potem `restart` |
| `GET /stan` nie odpowiada, proces stoi | trwa rozgrzewanie modelu | odczekać ~5 s; `dziennik` pokaże `rozgrzane: model zanurzeń` |
| port zajęty przy starcie | usługa już stoi | `./uslugi/uruchom.sh stan` — drugiej nie podnosić |

Danaco Core CRS v1.1.0 / © Danaco Holding Group
