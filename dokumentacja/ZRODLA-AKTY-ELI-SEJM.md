---
name: ZRODLA-AKTY-ELI-SEJM
description: Rejestr ELI Sejmu jako źródło aktów — procedura pobrania, pomiary, pułapki
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: ustalenia z badania
---

# API ELI Sejmu — procedura i pomiary

Badanie z 14.09.2026, wszystkie liczby zmierzone rzeczywistymi wywołaniami.

## Rozstrzygnięcie

Metadane **wszystkich 164 434 aktów** pobiera się **34 żądaniami w 13 sekund**:

```
GET https://api.sejm.gov.pl/eli/changes/acts?since=1900-01-01T00:00:00&limit=5000&offset=N
```

To zastępuje 164 434 pojedyncze zapytania — odpowiedź niesie pełny rekord aktu wraz
z `texts[]` i `references{}`. Zbiór jest identyczny co do rekordu ze zbiorem złożonym
ze 197 wykazów rocznych, bez ani jednego duplikatu.

## Pułapka merytoryczna, która przesądza o wszystkim

**HTML z API ELI to tekst OGŁOSZONY, nie ujednolicony.** Dowód na Kodeksie cywilnym:

| Źródło | Brzmienie art. 1 |
|---|---|
| `text.html` | „reguluje stosunki cywilnoprawne między **jednostkami gospodarki uspołecznionej**…" — brzmienie z 1964 r. |
| `text/U/D19640093Lj.pdf` | „reguluje stosunki cywilnoprawne między **osobami fizycznymi i osobami prawnymi**" — stan bieżący |

Fraza `Art. 2. (uchylony)` jest w PDF-ie ujednoliconym i **nie ma jej w HTML-u**.

Znaczenie dla nas: **nasze 39 109 plików HTML to brzmienia historyczne**, a baza zastana
została na nich zbudowana. Kto zbudował korpus wyłącznie z HTML, ma zbiór brzmień
sprzed dekad podanych jako obowiązujące.

## Rodzaje treści w rejestrze

| Typ | Znaczenie | Dz.U. | M.P. | Razem |
|---|---|---:|---:|---:|
| `O` | oryginał publikatora | 97 781 | 66 513 | 164 294 |
| `I` | **bajtowo identyczny z `O`** — pomijać | 97 781 | 66 513 | 164 294 |
| `H` | HTML strukturalny (tekst ogłoszony) | 39 110 | **0** | 39 110 |
| `T` | tekst jednolity, skład Kancelarii Sejmu | 12 824 | 343 | 13 167 |
| `U` | **tekst ujednolicony — stan bieżący** | 6 136 | 17 | 6 153 |
| `W` | RTF, odpowiednik `T` | 828 | 0 | 828 |

Kolejność pobierania według wartości treści: **`U` → `H` → `T` → `W` → `O`**.

## Budżet czasu — zmierzony

| Zestaw | Plików | Objętość | Czas |
|---|---:|---|---|
| metadane | 164 434 rekordy | 190 MB | **13 s** |
| `U` | 6 153 | 3,7 GB | 2 min |
| `T` | 13 167 | 4,4 GB | 5 min |
| `W` | 828 | 0,2 GB | 21 s |
| `H` | 39 110 | 6,6 GB | 14 min |
| **zestaw roboczy** | **59 258** | **15,0 GB** | **22 min** |
| `O` | 164 294 | 166 GB | 114 min |
| **komplet** | 223 552 | **181 GB** | **2 h 20 min** |

Wymóg „komplet w godzinę" jest spełniony dla zestawu roboczego. Pełnych oryginałów nie
da się w godzinę zmieścić — ogranicza objętość, nie tempo serwera.

## Tempo i równoległość

| Zbiór | Zalecana równoległość | Zmierzone |
|---|---|---|
| JSON | 8–32 | 222 żądania/s przy P=128, zero błędów |
| PDF | **32** | 51 plików/s dla `U`, 24 pliki/s dla `O` |
| HTML | 32–64 | 43 pliki/s przy P=64, 47 przy P=128 — wąskie gardło po stronie serwera |

Serwer **nie zgłasza limitu tempa**: brak `X-RateLimit-*`, `Retry-After`, `ETag`,
`Last-Modified`. Kompresja HTTP nie działa — `Accept-Encoding` jest ignorowane.

## Pułapki, które trzeba obsłużyć w kodzie

1. **Cicha awaria zamiast błędu.** Sporadyczne HTTP 500 i pliki zerowej długości bez
   sygnału. Bez ponowień i kontroli rozmiaru zbiór będzie dziurawy, a nic tego nie pokaże.
2. **Zapora serwera oddaje HTTP 200 z wyzwaniem JavaScript** — odpowiedź poniżej 10 kB
   ze zwrotem „support ID". Blokada jest lepka dla adresu. Obejście potwierdzone:
   ten sam zasób pod `https://eli.gov.pl/api/...` zwraca poprawną treść.
3. **`text.html` dla aktu bez HTML zwraca 200 i zero bajtów**, nie 404.
4. **`textHTML: true` nie gwarantuje treści** — około 2,5 % plików to zaślepki poniżej
   3 000 B z zepsutym odsyłaczem.
5. **`limit` w `/changes/acts` milcząco obcina do 5000** przy kodzie 200.
6. **Typ `I` jest duplikatem `O`** — sprawdzone na wszystkich 164 294 aktach.
7. **`text.pdf` zwraca typ `O`, nie najlepszy dostępny.** Po tekst ujednolicony trzeba
   iść jawnie przez `/text/U/{nazwa}`.
8. **ISAP jest niedostępny maszynowo** — Imperva, nieskończona pętla przekierowań.

## Czego tym źródłem nie da się dostać

**Brzmień jednostek redakcyjnych „na dzień" nie ma i nie da się ich wziąć z żadnego
polskiego źródła urzędowego.** Sprawdzone: `text.html` ignoruje parametry `?date=`,
`?version=`, `?stan=`; w OpenAPI nie ma żadnego parametru czasowego w 29 ścieżkach.

**Co jest zamiast — łańcuch migawek konsolidacyjnych.** Plik `U` przypięty do
obwieszczenia o tekście jednolitym zostaje zamrożony w chwili wydania kolejnego
obwieszczenia. Z 6 153 plików `U` aż **4 217 wisi przy obwieszczeniach**. To daje
historię wersji w cyklu tekstów jednolitych — zwykle co rok do trzech lat — a nie
w cyklu nowelizacji.

**Szkielet chronologii — graf 747 248 powiązań** z datami wejścia w życie: akty
zmienione i zmieniające po 74 869, uchylenia po 31 497, podstawa prawna 136 217,
nowelizacje po tekście jednolitym 1 229. Relacje niosą datę, **nie niosą wskazania
jednostki redakcyjnej**.

**Czytelnej treści brak dla 123 066 aktów (74,8 %)** — mają wyłącznie typ `O`.
Z tego 8 559 to akty obowiązujące. Dla roczników od około 2002 `O` ma natywną warstwę
tekstową. Dla wcześniejszych to skan z warstwą OCR **nienadającą się do użytku**:

```
HTML: Art. 1. (1) Upoważnia się Ministra Skarbu do pobierania do podatku spożywczego
PDF : , ' I K US; 31 grudnia 4 RZECZYPOSPOLITEJ POLSKIEJ N9 110*). ... o unormowaDlu
```

**Monitor Polski jest praktycznie bez czystego tekstu** — 66 646 pozycji, zero HTML,
343 teksty jednolite, 17 ujednoliconych. Cała reszta to `O`.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
