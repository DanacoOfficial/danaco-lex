# Weryfikacja próby 200 pozycji — wykazy instytucji z 14.09.2026

Data: 14.09.2026 · Baza: `zrodla/instytucje/wykazy-20260914/` (jednostki.tsv + urzedy.tsv, 22 251 pozycji) · Baza nie była zmieniana.

## 1. Próba

Losowanie warstwowe proporcjonalne, min. 10 na rodzaj, `random.Random(20260914)` na liście posortowanej po `id` (`losuj.py`, wynik `proba.jsonl`).

| rodzaj | populacja | próba |
|---|---:|---:|
| sąd | 405 | 10 |
| prokuratura | 416 | 10 |
| kancelaria komornicza | 2 481 | 21 |
| notariusz (kancelaria notarialna) | 3 501 | 29 |
| urząd / organ | 15 448 | 130 |

## 2. Metoda i źródła

- Sądy, prokuratury, urzędy: pobranie strony instytucji z pola `www` (+ do 3 podstron „kontakt/adres/dane teleadresowe") oraz strony gov.pl prokuratury; porównanie pola po polu z tekstem strony (`weryfikuj.py`, 4 wątki, przerwy między żądaniami).
- Komornicy: usługa rejestru KRK (`search.php`) — bez parametrów zwraca tylko Izbę w Białymstoku (138 kancelarii); pełnego zapytania nie udało się ustalić w terminie. Pozostali komornicy: tylko przez `www`, jeśli było.
- Notariusze: wykaz kancelarii MS (dane.gov.pl, zbiór 22657, stan 31.12.2025) — **to samo wydanie, z którego zasilono bazę**, więc to kontrola wierności przepisania, nie niezależna aktualność. Rejestr KRN (rejestr.krn.org.pl) nie odpowiadał.
- Automatyczne „rozbieżne" przejrzano ręcznie (`przeglad.py`): 12 potwierdzono, ok. 35 przeniesiono do „niesprawdzalne" (strona pokazywała numery/adresy innych komórek, strony zbiorcze KAS/KRUS/policji, 403, timeout).

## 3. Zgodność per pole i per rodzaj

Odsetek = zgodne / (zgodne + rozbieżne); w nawiasie liczności i liczba niesprawdzalnych (n.).

| pole | sad | prokuratura | kancelaria_komornicza | notariusz | urzad_organ | * |
|---|---|---|---|---|---|---|
| nazwa | 100% (9/9; n.1) | 100% (10/10; n.0) | 100% (5/5; n.16) | 100% (29/29; n.0) | 100% (87/87; n.43) | 100% (140/140; n.60) |
| adres_ulica | 100% (8/8; n.2) | 100% (10/10; n.0) | 100% (5/5; n.16) | — (n.29) | 100% (84/84; n.46) | 100% (107/107; n.93) |
| adres_numer | 100% (8/8; n.2) | 90% (9/10; n.0) | 100% (4/4; n.17) | — (n.29) | 100% (81/81; n.49) | 99% (102/103; n.97) |
| adres_kod | 100% (9/9; n.1) | 100% (10/10; n.0) | 100% (5/5; n.16) | — (n.29) | 99% (86/87; n.43) | 99% (110/111; n.89) |
| adres_miejscowosc | 100% (9/9; n.1) | 100% (10/10; n.0) | 100% (5/5; n.16) | 100% (29/29; n.0) | 100% (94/94; n.36) | 100% (147/147; n.53) |
| telefon | 100% (6/6; n.4) | 100% (10/10; n.0) | 100% (5/5; n.16) | — (n.29) | 100% (84/84; n.46) | 100% (105/105; n.95) |
| email | 83% (5/6; n.4) | 100% (9/9; n.1) | 100% (4/4; n.17) | — (n.29) | 97% (29/30; n.100) | 96% (47/49; n.151) |
| www | 90% (9/10; n.0) | 100% (10/10; n.0) | 100% (3/3; n.18) | — (n.29) | 94% (102/109; n.21) | 94% (124/132; n.68) |
| nip | 100% (5/5; n.5) | 100% (2/2; n.8) | — (n.21) | — (n.29) | 100% (21/21; n.109) | 100% (28/28; n.172) |
| regon | 100% (6/6; n.4) | 100% (1/1; n.9) | — (n.21) | — (n.29) | 100% (19/19; n.111) | 100% (26/26; n.174) |
| istnieje | 100% (10/10; n.0) | 100% (10/10; n.0) | 100% (5/5; n.16) | 100% (29/29; n.0) | 100% (102/102; n.28) | 100% (156/156; n.44) |

Łącznie werdyktów: zgodne 1 092, rozbieżne 12, niesprawdzalne 1 096.

**Najważniejsze zastrzeżenie:** niesprawdzalnych jest ok. 50%. Wysoka zgodność dotyczy tylko tego, co dało się potwierdzić; dla komorników (16/21) i danych kontaktowych notariuszy (baza ich nie ma) próba nic nie mówi. Metoda „wartość występuje na stronie" może zawyżać zgodność (np. kod pocztowy obecny w stopce), a e-mail/telefon bywa niesprawdzalny, bo strona podaje centralę zamiast numeru z bazy.

## 4. Najczęstsze typy błędów (potwierdzone)

| typ | liczba | przykłady |
|---|---:|---|
| www nie działa (domena nie istnieje, 404, literówka) | 6 | GOPS Doruchów `https://www.doruchów.pl` (DNS); USC Kowale Oleckie `https://www.kowaloleckie.ue` (literówka .ue); WUOZ Katowice `https://www.wkz.katowice.pl` (DNS); PSSE Chojnice `https://www.psse.chojnice.pl` (DNS); UDT Koszalin (404); Drugi Wlk. US Kalisz (404, diakrytyki w URL) |
| www innej instytucji | 1 | GOPS Godziesze Wielkie (id 112908) → `mokotow.um.warszawa.pl/waw/opsmokotow/pracuj-z-nami` |
| www nieaktualne (przekierowanie) | 1 | SR w Grajewie `grajewo.sr.gov.pl` → `lomza.so.gov.pl/index.php?k=49` |
| e-mail błędny | 2 | SR Mrągowo: baza `boi.mragowo@mragowo.sr.gov.pl`, strona `boi@mragowo.sr.gov.pl` (https://mragowo.sr.gov.pl); UG Komarówka Podlaska: baza `komarowka@home.pl`, strona `komarowka@komarowka.home.pl` (https://komarowkapodlaska.pl/) |
| numer domu | 1 | PR w Pruszczu Gdańskim: baza 7B, gov.pl 7 |
| kod pocztowy / miejscowość pomylona z inną | 1 | GOPS w Kozłowie (id 113857): kod 13-124 (Kozłowo, warm.-maz.), www wskazuje gminę Kozłów (małopolskie, 32-241) |

Wzorzec: błędy skupiają się w polu `www` urzędów z KPP (7 z 12) — adresy nieistniejące, z literówką albo przypisane innej jednostce. Nazwy, adresy, NIP/REGON sądów, prokuratur i urzędów potwierdzone bez rozbieżności.

## 5. Niesprawdzone / do dalszej pracy

- 16 kancelarii komorniczych — ustalić parametr zapytania usługi KRK i powtórzyć.
- Notariusze — niezależna aktualność wymaga rejestru KRN.
- Pola z 403/timeout (np. USC Brzeźnica, UG Sejny) — ponowić.

## 6. Pliki

`wyniki.jsonl` (200 wierszy, werdykt per pole z dowodem), `proba.jsonl`, `wyniki_auto.jsonl` (przed przeglądem ręcznym), `losuj.py`, `weryfikuj.py`, `scal.py`, `przeglad.py`, `krk_odczyt.json`, `notariusze_ms.csv`.
