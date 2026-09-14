---
name: PRZEKAZANIE-SESJI
description: Przekazanie prac nad bazą Danaco LEX nowemu agentowi — stan, ustalenia, plan
product: Danaco LEX
version: 2.0.0
date: 14.09.2026
mark: przekazanie
---

# Przekazanie sesji

Dokument dla agenta przejmującego prace, także z innego konta. Zawiera wszystko, co
potrzebne, żeby ruszyć dalej bez odtwarzania ustaleń.

## 1. Dostęp i środowisko

| Rzecz | Stan |
|---|---|
| Serwer | `danaco-server`, Ubuntu 26.04, 24 wątki, 62 GiB RAM, **bez karty graficznej** |
| Katalog projektu | `/danaco/projekty/danaco-lex` — właściciel `danaco-root`, grupa `danaco-user`, setgid |
| Repozytorium | `git@github.com:DanacoGroup/DanacoLex.git`, prywatne, klucz `~/.ssh/id_ed25519_github` |
| Dostęp do `danaco-data` | **tylko z konta `danaco-user`**: `sudo -n -u danaco-user ssh danaco-user@vps-9cc5cfa6.vps.ovh.net` |
| `danaco-system`, `danaco-web` | **brak dostępu** — klucz odrzucany |
| Sekrety | `~/.sekrety/srodowisko` — OVH, Cloudflare, RunPod, Hugging Face, MCP |
| Qdrant | kontener na `127.0.0.1:6333`, kolekcja `pamiec_danaco` |
| Baza relacyjna | **nie zainstalowana** |

**Zasada bezwzględna: nic nie trafia na dysk systemowy.** Partycja `/` ma 9,6 GB i jest
w 72 % zajęta. Wszystko na `/danaco`.

## 2. Co jest na dysku

| Katalog | Zawartość |
|---|---|
| `zrodla/` | **447 581 plików, 51,4 GB** — materiał źródłowy, w każdym podkatalogu `METRYKA.md` |
| `zrodla/wyciag/` | treść rozebrana z bazy zastanej na JSONL, 34,9 mln wierszy |
| `zrodla/wyciag/naprawa/` | produkty pięciu gałęzi naprawczych |
| `stara-baza/` | migawka `lex.db` 106 GiB i paczki przenosin — materiał odniesienia |
| `dokumentacja/` | ustalenia, badania źródeł, projekt architektury, rejestr decyzji |
| `pozyskiwanie/`, `katalogowanie/`, `weryfikacja/`, `repozytorium/` | kod |

Wolne miejsce: 666 GB.

### Wykazy zbiorcze — to są główne produkty

| Plik | Zawartość |
|---|---|
| `zrodla/wyciag/akty-wykaz.jsonl` | **155 039 aktów** po scaleniu 164 434 pozycji rejestru; **35 302 z tekstem odpowiadającym stanowi bieżącemu** |
| `zrodla/wyciag/orzeczenia-wykaz.jsonl` | 3 027 565 pozycji; **2 726 832 po odjęciu 300 733 duplikatów** |
| `zrodla/wyciag/interpretacje-podatkowe-wykaz.jsonl` | 198 254 — to nie są orzeczenia |
| `naprawa/akty-wersje.jsonl` | **222 774 wersje** aktów; KPC ma 317 brzmień |
| `naprawa/przepisy-daty.jsonl` | **155 344 zmiany przepisów** z datami, dla 287 aktów |
| `naprawa/tezy-zebrane.jsonl` | 1 073 638 tez z oznaczeniem pochodzenia i pewności |
| `naprawa/kolejka-tez-do-przegladu.jsonl` | **944 597 tez do przeglądu ręcznego** |

Jakość orzecznictwa: z pewną datą 81,9 %, z konkretnym sądem 93,4 %, z gałęzią prawa
96,1 %, z tezą 755 676.

## 3. Ustalenia agentów — siedem rzeczy, które zmieniają budowę

**1. Stara baza stała na tekście ogłoszonym, nie ujednoliconym.** HTML z rejestru ELI to
brzmienie z dnia ogłoszenia. Kodeks cywilny figurował tam z tekstem z 1964 r. —
„stosunki cywilnoprawne między jednostkami gospodarki uspołecznionej" — jako prawo
obowiązujące. Tekst ujednolicony leżał przez cały czas w polu `U` tego samego rejestru.
**Nowa baza stoi na `U` i `T`, nigdy na `H`.**

**2. Wada dat jest zlokalizowana w jednej partii wsadowej.** Rozbicie po polu `zrodlo`:

| Partia | Pozycji | Dat sprzecznych z treścią |
|---|---:|---:|
| NSA \| `archiwum-danaco` | 141 895 | **62,37 %** |
| WSA \| `archiwum-danaco` | 600 369 | **31,75 %** |
| WSA \| `standardyprawa` | 1 202 129 | 5,87 % |
| SN \| `sn` | 137 202 | 0,23 % |

Cała partia `archiwum-danaco` (800 237 pozycji): 35,3 %. Reszta materiału: 4,23 %.
Mechanizm: stary parser brał datę i sygnaturę **orzeczenia cytowanego w sentencji**,
czyli zaskarżonego, zamiast własnej. Z 369 069 rozbieżności 271 630 potwierdzają dwa
niezależne odczyty.

**3. 78 % „tez" bazy zastanej to fragmenty uzasadnienia** — 747 362 z 950 371.
Rzeczywistych tez jest 203 007. To wyjaśnia, dlaczego publiczne kanały tłumaczą tylko
około 45 tysięcy.

**4. Bramka pokrycia cytatem sama wyprodukowała tę wadę.** Próg pokrycia słownego
premiował przepisywanie uzasadnienia zamiast syntezy. Zdjęta decyzją Operatora —
z 33 840 odrzuconych tez **33 354 były prawdziwymi tezami**, śmieci 486.
**Zasada zastępcza: bramka nie odrzuca, tylko kieruje do przeglądu ręcznego.**

**5. Klasyfikacja jest rozwiązana.** Kod repertorium odczytany z sygnatury daje gałąź
prawa dla **98 %** orzeczeń. Przypisano 97 %. Baza zastana miała 34 % — pusta kolumna
nie była brakiem danych, tylko brakiem ich odczytania.

**6. Brzmień przepisów „na dzień" nie ma w żadnym polskim źródle urzędowym.**
Sprawdzono wszystkie 29 ścieżek API ELI. Rozwiązanie: **odtwarzanie przez nakładanie
nowelizacji**, sprawdzane trafieniem w kotwicę — odtworzenie od tekstu jednolitego
z roku A ze wszystkimi późniejszymi zmianami musi dać tekst jednolity z roku B.

**7. Teksty ujednolicone nie niosą aparatu historycznego.** 69 % plików `U` nie ma
żadnego odnośnika nowelizacyjnego. Hipoteza obalona pomiarem na wszystkich 6 147 plikach.

### Projekt architektury — rozstrzygnięty i zmierzony

`dokumentacja/PROJEKT-ARCHITEKTURY-BAZY.md`, 98 kB, pomiary na żywym silniku:

- **PostgreSQL 18, jeden klaster, pięć schematów.** Argument rozstrzygający to nie
  wydajność, lecz wersjonowanie: `EXCLUDE USING gist` odrzuca nachodzące zakresy.
  SQLite i DuckDB nie mają typu zakresu ani ograniczenia wykluczającego.
- **Schematy, nie osobne bazy.** Klucz obcy przez `postgres_fdw` jest konstrukcyjnie
  niemożliwy, złączenie masowe kosztuje o 63 % więcej.
- **Reranker poza drogą zapytania** — 106–186 ms na kandydata; 32 kandydatów to 3,4 s.
  Zastępuje go złączenie RRF kosztujące 2,2 ms.
- Orzeczenia są **krótsze**, niż zakładano: mediana 8 904 znaki, razem 52 GB.
- Okno 8 194 żetonów BGE-M3 tnie liczbę fragmentów z 39,4 mln do **7,46 mln**.
- **Wada słownika polszczyzny**: „czyn dozwolony" trafia na zapytanie „czyn
  niedozwolony". Naprawa: usunięcie reguły `PFX b`.
- **Przeciążenie wątkami**: wektor zapytania 73,7 ms przy 16 wątkach, **1 728 ms przy 24**.
- Czas odpowiedzi: ~10 ms adresowane, ~90–120 ms opisowe, wobec zastanych 4,0–6,5 s.
- **Warstwa zapasowa jest konieczna** — etykieta 200 znaków niesie 5–15 pojęć; zapytanie
  innym pojęciem nie trafi.
- **Materiału na trzeci człon etykiety brakuje dla 70 % orzeczeń i 87,7 % przepisów.**

## 4. Co pracuje w chwili przekazania

| Bieg | Stan | Jak sprawdzić |
|---|---|---|
| Uzasadnienia SA, SO, SR | **240 282** orzeczenia, ~54 dok/s | `tail scratchpad/portal-tresc.log` |
| Kontrole dwóch gałęzi | `akty-tresc`, `orz-wyzsze` | przepływ `wf_580704b7-4a0` |

Wznawianie: pobieranie Portalu Orzeczeń idzie po oknach miesięcznych i pomija te już
gotowe — wystarczy uruchomić `pozyskiwanie/portal-ms/pobierz_tresc.py` ponownie.

**Zatrzymane świadomie:** SN (limiter `sn.pl` w trybie karnym), TSUE (wyczerpane),
skany typu `O` (decyzja Operatora).

## 5. Plan — co domknąć teraz, w kolejności

**1. Wznowić SN.** Zostało 27 miesięcy, około 44 tys. orzeczeń. Skrypt
`pozyskiwanie/sn/pobierz_sn.py` jest poprawiony i wznawialny.
**Warunki:** jeden proces, `SN_SZCZEGOLY=0`, `SN_ROWNOLEGLE=6`, odstęp między żądaniami
zamiast wysokiej równoległości. `sn.pl` stoi za Imperva i ma limit kubełkowy z **trwałą
karą**: przekroczenie progu wpycha serwis w tryb przepuszczający 3–4 żądania na ponad
godzinę, a odmowę chowa w `HTTP 200` z `success: true`.

**2. Rozstrzygnąć słownik gałęzi prawa.** Blokuje cztery etapy projektu architektury.
Propozycja dziesięciu gałęzi leży w `PROPOZYCJA-SLOWNIK-GALEZI-PRAWA.md`, wersja
dopracowana przez agenta w `naprawa/taksonomia-galezi-v2.json`.

**3. Naprawić partię `archiwum-danaco`** — 800 237 pozycji z datami z cudzego pisma.
Metoda sprawdzona: odczyt kotwiczony w nagłówku sentencji, reguła w `weryfikacja/wspolne.py`.

**4. Uruchomić weryfikatora projektu architektury.** Dokument gotowy, sprawdzenia brak.

**5. Zbudować parser nowelizacji** dla 1 793 aktów bez tekstu jednolitego mimo zmian.
To praca na dni, nie na godziny — i osobna decyzja, bo to już budowa narzędzia, nie
zbieranie źródeł.

**6. Przejrzeć kolejkę tez** — 944 597 pozycji, z czego 828 152 z bazy zastanej.
Kryteria kierowania do przeglądu: teza poniżej 150 znaków, bez powołanego aktu,
z imionami stron, z wielokropkiem.

## 6. Czego nie da się zdobyć — przyjąć jako warunek brzegowy

1. **NSA i WSA**: 2 248 466 orzeczeń, które mamy, zostają; **nowe nie będą dopływać**.
   CBOSA zamknięta dla pobierania maszynowego, `standardyprawa` wygaszana.
   Droga formalna: wniosek o ponowne wykorzystywanie do Prezesa NSA.
2. **TSUE przed rokiem 2000**: polskiej treści nie ma ani jednej — Polska weszła do Unii
   w 2004 i starszych wyroków nie tłumaczono wstecz. 12 952 dokumenty to praktycznie
   wszystko, co istnieje.
3. **905 tysięcy tez**: wyjaśnione — to fragmenty uzasadnienia, nie tezy redakcyjne.
4. **Czytelna treść 123 066 aktów**: mają wyłącznie skan, a OCR na nich jest bezużyteczny.

## 7. Zasady pracy, które obowiązują

- **Nic na dysk systemowy.**
- **Nie pobierać niczego bez konsultacji z Operatorem.**
- **Niczego nie kasować w `zrodla/`** — wady się oznacza, nie usuwa.
- **Pozycja bez rozstrzygnięcia dostaje jawny powód, nigdy cichej pustki.**
- **Ze starego drzewa nie przenosimy kodu** — wyłącznie materiał źródłowy.
- Wyniki biegów nie wchodzą do repozytorium; `.gitignore` to rozdziela.

Pełny rejestr 27 rozstrzygnięć Operatora, z uzasadnieniem i zgłoszonymi zastrzeżeniami:
`dokumentacja/DECYZJE-OPERATORA.md`.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
