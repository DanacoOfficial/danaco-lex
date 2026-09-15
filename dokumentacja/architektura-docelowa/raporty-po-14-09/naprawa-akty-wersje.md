Gałąź wersjonowania zamknięta. Raport:

## Co powstało

**Produkty** (`/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa/`)
- `akty-wersje.jsonl` — 222 774 wiersze, 141 MB, 0 uszkodzonych
- `przepisy-daty.jsonl` — 204 287 wierszy, 132 MB, 0 uszkodzonych (+ dwa pliki części jako ślad audytowy)
- `METRYKA-akty-wersje.json`, `METRYKA-przepisy-daty.json`, `METRYKA-kompletnosc-osi.json`, dwie metryki cząstkowe

**Kod** (`/danaco/projekty/danaco-lex/weryfikacja/akty/`): `reguly_osi_czasu.py`, `os_czasu_aktow.py`, `przypisy_ujednoliconych.py`, `przepisy_daty_bieg.py`, `przepisy_daty_z_wersji.py`, `przepisy_daty_scal.py`, `raport_kompletnosci.py`; dzienniki w `dziennik/`.

## Zadanie 1 i 3 — oś czasu aktu i tożsamość łańcucha

Z 164 434 wpisów rejestru ELI wydzielono **9 395 kopii tekstów jednolitych** (krawędź „Tekst jednolity dla aktu", rozwiązywana przechodnio z blokadą cyklu) i zwinięto je do aktów macierzystych. Zostaje **155 039 łańcuchów**, dla nich 222 774 wersje.

- początek z `entryIntoForce`/`validFrom`: 135 029; wyprowadzony z ogłoszenia: 20 003; brak jakiejkolwiek daty: 7
- koniec z `repealDate`/`expirationDate`: 61 081; z krawędzi uchylającej: 136; brak, bo akt obowiązuje: 66 263; **brak, choć akt wygaszony: 27 559** (jawny powód w polu `powod_konca`)
- `obowiazuje_do` wypełnione w 128 952 wersjach — wobec 12 aktów w bazie zastanej
- 19 538 łańcuchów ma więcej niż jedną wersję; najdłuższe: KPC 317, UPDOF 312, UPDOP 215, ustawa o świadczeniach opieki zdrowotnej 208
- odrzucone jako niespójne: 1 344 krawędzie zmiany z datą przed wejściem aktu w życie (scalone w wersję 1), 3 574 z datą po uchyleniu, 47 krawędzi bez daty

## Zadanie 2 — daty na poziomie przepisu

**Założenie z polecenia okazało się nieprawdziwe i zostało zmierzone.** Teksty ujednolicone Kancelarii Sejmu w `eli-U` w większości **nie mają** odnośników nowelizacyjnych przy przepisach — mają tylko odnośniki objaśniające („Obecnie…"). Kontrola surowa (grep) na wszystkich 6 147 plikach: odnośnik nowelizacyjny występuje w **174 plikach** wg samego grepu, **232 wg parsera**. Kodeks pracy ma 15 odnośników, wszystkie objaśniające; Kodeks karny, KC, KPC, ustawa o VAT — zero nowelizacyjnych. Próba na 50 aktach (ziarno stałe): 2 pliki z odnośnikiem, 1 rekord.

Pełny bieg po trzech rundach poprawek parsera: **1 155 odnośników nowelizacyjnych → 1 162 rekordy**, w tym 712 z datą dzienną (61,3%), 791 ze wskazanym aktem zmieniającym — wszystkie 791 potwierdzone w rejestrze ELI, 98,7% z ustaloną jednostką redakcyjną. To sufit tego źródła.

Dlatego dołożono **drugie źródło**, którego polecenie nie przewidywało: porównanie brzmień tej samej jednostki w kolejnych tekstach jednolitych (`artykuly_historyczne` × `akty_wersje`, 370 964 brzmienia, 287 aktów, 47 781 jednostek). Daje **203 125 wyróżnionych brzmień i 155 344 wykryte zmiany**. Data wersji to data ogłoszenia tekstu jednolitego, więc sama daje tylko górne ograniczenie — zawężono ją, nakładając na przedział między dwoma tekstami jednolitymi wykaz nowelizacji z osi czasu aktu:

- **12 593 zmiany z datą dzienną** (w przedziale dokładnie jedna nowelizacja, akt zmieniający znany)
- 140 436 zmian z przedziałem i wykazem kandydatów
- 2 315 (1,5%) bez kandydata — tekst się różni, rejestr nie zna nowelizacji w tym oknie; oznaczone `pewnosc: niska` z powodem

Razem `przepisy-daty.jsonl`: 204 287 wierszy dla **369 aktów**; 13 305 z pewnością wysoką, 188 217 średnią, 2 315 niską, 450 bez daty z powodem.

## Zadanie 4 — kompletność

| | cały rejestr (155 039) | repozytorium (33 971) |
|---|---|---|
| oś kompletna | 109 431 (70,6%) | 29 009 (85,4%) |
| oś częściowa | 45 601 | 4 958 |
| brak osi | 7 | 4 |

Powody niepełnej osi: **25 598** aktów wygaszonych bez daty zakończenia w rejestrze; **20 003** bez `entryIntoForce` i `validFrom` (początek wyprowadzony z ogłoszenia, pewność średnia); **7** bez jakiejkolwiek daty.

## Nierozstrzygnięte

1. **27 559 aktów ma status wygaszony, a rejestr ELI nie podaje daty końca.** Nie da się tego wyprowadzić z materiału na dysku — potrzebna jest treść aktu uchylającego.
2. **140 436 zmian przepisów zostaje przedziałem.** Rozstrzygnięcie wymagałoby czytania tekstu aktów zmieniających i dopasowania jednostek — to osobna gałąź.
3. **2 315 zmian bez kandydata nowelizacji** — albo luka rejestru, albo zmiana redakcyjna tekstu jednolitego bez nowelizacji. Wymaga oględzin Operatora.
4. **245 odnośników z eli-U nie znalazło kotwicy w treści** (z 1 155) — pdftotext gubi część indeksów górnych.
5. **Ryzyko podstawienia w odnośnikach odsyłających** („o której mowa w odnośniku N"): gdy dwa wiersze konkurują o ten sam numer i mają tę samą rangę, wygrywa wcześniejszy. Dotyczy tych rekordów, które mają `jakosc_publikatora` z dopiskiem „(przez odesłanie)".
6. **6 148 plików eli-U wobec 155 039 łańcuchów** — tekst ujednolicony istnieje dla 4% aktów. Daty przepisowe dla pozostałych nie mają w tym materiale żadnego źródła.
