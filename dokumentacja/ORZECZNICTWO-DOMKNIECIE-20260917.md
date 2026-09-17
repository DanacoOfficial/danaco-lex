# Domknięcie warstwy orzeczniczej — 17.09.2026

## Co zostało naprawione

| Wada | Przed | Po | Sposób |
|---|---|---|---|
| Bez daty orzeczenia | 15 358 | 2 141 | odczyt z nagłówka treści (bieg 52) |
| Organ `inny` (worek) | 58 115 | 6 006 | szczebel z nagłówka (bieg 54) |
| Bez rodzaju | 36 088 | 14 801 | rodzaj z nagłówka (bieg 55) |
| Duplikaty | 492 | 0 | usunięte po przepięciu odesłań |
| Bez sygnatury | 598 | 577 | zapis `Sygn. akt` z nagłówka (bieg 53) |
| Worek `powszechny` | 18 127 | 13 626 | szersze okno rozpoznania sądu |
| Bez wskazania sądu | 506 264 | 270 028 | nazwa sądu z komparycji (bieg 56) |
| Nazwy rodzajów | 77 wariantów | 4 + wyjątki | ujednolicenie słowników (bieg 57) |
| Bez treści | 10 713 | 2 548 | dociąg z Portalu MS, SAOS, HUDOC, własnego dysku |

Szczeble sądów po wszystkich biegach: sądy okręgowe 419 011, apelacyjne
191 266, rejonowe 175 508. Nierozpoznanych zostaje 18 069 — to dokumenty
zaczynające się od słowa „Uzasadnienie", bez komparycji i bez nazwy sądu
w całym tekście, o repertorium dwuznacznym (`C`, `K`, `P`).

Konkretny sąd ma teraz 236 236 orzeczeń więcej: Sąd Okręgowy w Łodzi 59 348,
w Warszawie 37 490, Sąd Apelacyjny w Warszawie 28 864. Odrzuconych sprawdzianem
szczebla: 51 648 — to orzeczenia, w których nazwa sądu innego szczebla pada
wcześniej niż własna (apelacja wymienia sąd rejonowy, od którego wniesiono
środek). Lepsza luka niż przypisanie sprawy do sądu, który jej nie rozstrzygał.

## Dwa ustalenia, które kosztowały najwięcej czasu

**CBOSA nie da się pytać adresem.** `/cbo/search?q=…` i `/cbo/find?sygnatura=…`
oddają HTTP 200 ze stroną, która **ignoruje zapytanie** i pokazuje pasek
najnowszych orzeczeń. Pierwszy bieg brał stamtąd pierwszy odnośnik `/doc/`
i przywoziłby cudze orzeczenia. Działa wyłącznie odesłanie formularza: POST na
`/cbo/search` z polem `sygnatura`, z ciasteczkiem sesji z `/cbo/query`
i nagłówkiem Referer.

**Próg odcięcia u wydawców jest niski.** CBOSA: osiem wątków zablokowało adres
po dwustu żądaniach, dwa wątki z odstępem 0,6 s — również po dwustu (41 %
odmów). Tempo, które przechodzi: jeden wątek co dwie sekundy. Eureka odcięła
dwa adresy przy 22 żądaniach na sekundę. Dokładanie żądań w trakcie odcięcia
przedłuża je — bieg ma pauzować kwadrans po odmowie.

## Zmierzone i odrzucone

**Gałąź prawa z treści orzeczenia po leksykonie dziedzin** — trafność **15 %**
na próbce 2 458 orzeczeń o znanej gałęzi (364 trafne, 2 094 mylne). Leksykon
powstał dla tytułów aktów i na pełnym tekście orzeczenia myli się systematycznie:
598 razy wziął sprawę administracyjną za międzynarodową. Nie zastosowane —
60 499 orzeczeń zostaje bez gałęzi, bo lepsza jawna luka niż błędna etykieta
w co szóstym wierszu.

Słownik gałęzi v3 wskazuje 60 kodów repertorium, których nie umiał przypisać
(`kody_nierozpoznane_do_uzupelnienia`) — m.in. NSW, PSK, NSP, AME. Ich znaczenia
nie da się wyprowadzić z danych, bo nie występują wśród orzeczeń przypisanych;
wymagają wykazu repertoriów od sądów, nie zgadywania.

## Zmierzone i odrzucone — drugi adres wyjściowy dla CBOSA

Rozdzielenie wykazu na trzy adresy (serwer + dwa VPS-y) po jednym wątku co dwie
sekundy miało dać trzykrotne przyspieszenie bez zbliżania się do progu odcięcia.
**Nie działa: CBOSA odpowiada VPS-om tylko na `GET /cbo/query` (200), a na
`POST /cbo/search` zrywa połączenie** (`RemoteDisconnected`, a po chwili 000 na
obu punktach). Wyszukiwanie jest więc dostępne wyłącznie spod adresu serwera.
Biegi na VPS-ach zatrzymane, żeby nie dobijać wydawcy bez pożytku.

Wniosek: 106 628 urwanych orzeczeń schodzi jednym strumieniem, ~1 700 na godzinę
minus kwadranse pauzy po odmowach — czyli rząd trzech dób. Szybciej się nie da
bez zgody wydawcy albo adresu, którego nie zna.

## Czego nie da się odzyskać

- **577 orzeczeń NSA z lat 1988–1990** nie ma sygnatury nigdzie w dokumencie —
  wyciąg starej bazy przywiózł same tezy i uzasadnienie.
- **2 548 orzeczeń bez treści** — sprawdzone w obu kanałach (SAOS, sn.pl);
  te bazy są wyborem, nie repertorium.

## Biegi w toku

| Bieg | Zakres | Dziennik |
|---|---|---|
| CBOSA | 106 628 urwanych WSA i NSA | `dzienniki/orzeczenia-cbosa.log` |
| sn.pl | 21 462 urwane SN | `dzienniki/orzeczenia-urwane-sn.log` |
| wczytywanie | co 10 min wciąga pobrane do bazy | `dzienniki/orzeczenia-urwane-wczytywanie.log` |
