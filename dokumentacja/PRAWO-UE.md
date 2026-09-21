# Prawo Unii Europejskiej w Danaco LEX

Stan: 16 września 2026 · biegi `prawo-ue-2026-09-16`, `prawo-ue-sektory-4E-2026-09-16`

## Co jest w zbiorze

Prawodawstwo Unii Europejskiej w polskiej wersji językowej — całość tego, co
Urząd Publikacji UE udostępnia po polsku. Zakres czasowy: **1951–2026**. Akty
sprzed akcesji są w zbiorze, bo dorobek prawny tłumaczono na potrzeby
przystąpienia — najstarsza pozycja pochodzi z 1951 r.

| Sektor CELEX | Co obejmuje | Po polsku wedle wydawcy | W składzie |
|---|---|---:|---:|
| 3 | rozporządzenia, dyrektywy, decyzje, zalecenia, opinie | 75 972 | 69 882 |
| 0 | wersje skonsolidowane | 21 480 | 21 442 |
| 2 | umowy międzynarodowe | 10 443 | 10 309 |
| 1 | traktaty założycielskie i zmieniające | 4 847 | 3 813 |
| E | akty Europejskiego Obszaru Gospodarczego | 2 043 | 2 043 |
| 4 | konwencje między państwami członkowskimi | 724 | 720 |
| | **razem** | **115 509** | **108 209** |

Różnica — 7 300 sygnatur — to akty, dla których CELLAR ma po polsku wyłącznie
zawiadomienie metadanych, bez żadnej postaci treści. Wykazy stoją w
`poza-baza/kanaly/akty-prawne/eurlex-wykazy/` (katalog ewidencji zdjęty 21.09.2026 — wykazy biegów poza projektem): `_bez-tresci-po-polsku.tsv` (7 296
sygnatur sektorów 0–3) i `_bez-tresci-sektory-4E.tsv` (4 sygnatury sektora 4).

## Sektory 4 i E — dociągnięte 16 września 2026

Pierwszy bieg wziął sektory 0, 1, 2 i 3. Poza zbiorem zostały dwa sektory prawa
wiążącego w Polsce, dociągnięte biegiem `prawo-ue-sektory-4E-2026-09-16`.

**Sektor 4** — konwencje i umowy zawierane między państwami członkowskimi, wraz
z aktami je przyjmującymi i protokołami. 724 sygnatury u wydawcy, 720 w składzie;
4 nie mają w CELLAR żadnej postaci treści po polsku (404 na wszystkich trzech
formatach). Rocznikowo 1967–2026. Najliczniejsze rodzaje wydawcy:
`REG_ADOPT_INTERNATION` 330, `DEC` 225, `RES` 57, `CONVENTION` 21.

**Sektor E** — dorobek Europejskiego Obszaru Gospodarczego: decyzje Wspólnego
Komitetu EOG, akty Urzędu Nadzoru EFTA i orzeczenia Trybunału EFTA. 2 043
sygnatury u wydawcy, 2 043 w składzie — komplet. Rocznikowo 2002–2026. Sektor
jest niejednorodny i taki zostaje, bo taki jest u wydawcy: `INFO_JUDICIAL` 644,
`NOTICE` 570, `COMMUNIC` 291, `DEC` 202.

Wykaz sygnatur nie wymagał nowego zapytania SPARQL: `wykaz_celex_ue.py` pyta
rocznikami po dacie dokumentu, więc oddaje **wszystkie** sektory naraz — sektory
4 i E leżały w plikach `eurlex-wykazy/<rok>.tsv` od pierwszego biegu, wraz
z metadanymi w `eurlex-metadane/`. Do dociągu wystarczyło wywołanie
`pobierz_akty_ue.py --sektory 4E`.

Pokrycie EuroVoc: sektor 4 — 717 z 720, sektor E — 2 043 z 2 043.

Orzecznictwo TSUE (sektor 6) jest osobnym zbiorem, w
kanał CELLAR orzecznictwa TSUE (`zrodla_biblioteka/orzeczenia/TSUE`), i tej dokumentacji nie dotyczy.

## Licencja

© Unia Europejska. Ponowne wykorzystanie na warunkach **Creative Commons
Attribution 4.0 International** (CC BY 4.0), na podstawie decyzji Komisji
**2011/833/UE** w sprawie ponownego wykorzystywania dokumentów Komisji.

Wolno wykorzystywać także **komercyjnie**. Warunkiem jest wskazanie źródła
i oznaczenie wprowadzonych zmian. Zbiór nadaje się do produktu odpłatnego.

## Konwencja nazw plików

```
zrodla_biblioteka/akty/DzUrzUE/<rok>/DzUrzUE_<rok>_<CELEX>.txt
```

Nazwa pliku to **CELEX** — oznaczenie nadane przez Urząd Publikacji UE, np.
`32016R0679.txt`. Nic poza nim: żadnych naszych kodów, przyrostków ani nazwy
Danaco.

**Dlaczego CELEX, a nie ELI unijne.** CELEX ma każdy akt w zbiorze; ELI dostały
dopiero akty nowsze, więc na ELI nie da się oprzeć nazewnictwa całości. CELEX
jest też kluczem, pod którym odpowiada punkt REST CELLAR, z którego treść
pochodzi — nazwa pliku prowadzi więc wprost do źródła.

Ukośnik, którego nie przyjmuje system plików, zapisujemy podkreśleniem:
`11957E/TXT` → `11957E_TXT.txt`.

Wersja skonsolidowana ma własny CELEX z datą, na którą tekst jest ujednolicony
(`02016R0679-20160504`), więc jest **osobnym plikiem i osobnym aktem** — tak jak
tekst jednolity Dziennika Ustaw jest osobną pozycją dziennika.

Wykazy sygnatur i metadane leżą **poza składem**, w `poza-baza/kanaly/akty-prawne/` (katalog ewidencji zdjęty 21.09.2026 — wykazy biegów poza projektem)
(`eurlex-wykazy/`, `eurlex-metadane/`). Skład trzyma wyłącznie treść.

## Punkty dostępowe

| Punkt | Adres | Do czego |
|---|---|---|
| SPARQL | `https://publications.europa.eu/webapi/rdf/sparql` | wybór sygnatur, tytuły, rodzaj aktu, EuroVoc, powiązania |
| REST CELLAR | `http://publications.europa.eu/resource/celex/<CELEX>` | treść, z negocjacją języka `Accept-Language: pol` |

**Zapytania SPARQL pytaj rocznikami po dacie dokumentu** (`cdm:work_date_document`),
nie po przedrostku napisu CELEX. Filtr napisowy zmusza punkt końcowy do
przejrzenia całego zbioru: rocznik liczy się wtedy 20 sekund zamiast 2.

**Treść bierz łańcuchem formatów, nie jednym żądaniem:**

```
application/xhtml+xml  →  text/html  →  application/pdf
```

Poprzedni bieg pytał wyłącznie o `application/xhtml+xml` i dostawał 404 na
każdym akcie, który ma w CELLAR tylko starszą postać HTML — stąd 23 680 błędów
„brak datastreamu". Odpowiedź **300 Multiple-Choice** znaczy, że polska postać
jest rozbita na kilka strumieni (akt ogłoszony w kilku częściach dziennika);
w ciele odpowiedzi stoi wykaz odnośników do części, które trzeba złożyć.
PDF jest ostatecznością: wyciągamy tekst, PDF nie zostaje na dysku.

## Zmierzony sufit równoległości

| Wątków na jednym adresie | Tempo |
|---:|---:|
| 4 | 10,0 dok./s |
| 8 | 10,4 dok./s |
| 16 | 11,4 dok./s |

Limit stoi **po stronie adresu IP, nie liczby połączeń**: mniej więcej
**11 dokumentów na sekundę na adres**, i podnoszenie liczby wątków tego nie
przesuwa. Liczą się więc maszyny, nie wątki — trzy adresy naraz (serwer główny,
`danaco-data`, `danaco-web`) dały 40–60 dok./s i cały zbiór zszedł w około 2,5
godziny. Odmów ani kodów 429/503 nie było na żadnym stopniu.

`danaco-system` do takich biegów się nie nadaje: ma dysk zapełniony w 100 %.

## Klasyfikacja

Wyłącznie **EuroVoc** — własnej nie tworzymy. Pokrycie odpowiada temu, co
wydawca opisuje:

| Sektor | Aktów | Z deskryptorami |
|---|---:|---:|
| 3 prawodawstwo wtórne | 69 882 | 98,2 % |
| 2 umowy | 10 309 | 99,4 % |
| 0 wersje skonsolidowane | 21 442 | 99,2 % |
| 1 traktaty | 3 813 | 0,3 % |
| E akty EOG | 2 043 | 100 % |
| 4 konwencje między państwami członkowskimi | 720 | 99,6 % |

Traktatów wydawca EuroVoc-iem nie opisuje. Wersji skonsolidowanych też nie —
ale wskazuje, na którym akcie podstawowym każda stoi, predykatem
`act_consolidated_based_on_resource_legal`. Deskryptory przeniesione tą drogą
mają osobny `bieg` (`…-eurovoc-z-podstawy`), więc pochodzenie jest rozłączne
i wpis cofa się jednym `DELETE`.

## Schemat w bazie

`prawo_ue_budowa` (plik `baza/schematy/41_prawo_ue.sql`), osobny od `akty.akt`:
inny wydawca, inny publikator, inny identyfikator, inne życie prawne.

| Tabela | Zawartość | Wierszy |
|---|---|---:|
| `akt_ue` | CELEX, sektor, rodzaj, data, tytuł, wersja skonsolidowana | 108 209 |
| `tekst_aktu` | treść | 108 209 |
| `deskryptor_eurovoc` | klasyfikacja wydawcy | 667 897 |
| `powiazanie_ue` | zmienia, uchyla, przyjmuje, wersja skonsolidowana | 310 883 |
| `odeslanie_polskie` | polski akt → wdrażana dyrektywa | 42 936 |

Każdy akt ma numer DanacoLex i wpis w `wspolne.indeks` pod rodzajem `akt_ue`,
z adresem trwałym `/prawo-ue/<CELEX>`.

Odesłania polskich aktów do dyrektyw pochodzą z pola `directives` rejestru ELI
Sejmu (`poza-baza/kanaly/akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json` (katalog ewidencji zdjęty 21.09.2026 — wykazy biegów poza projektem)) —
to deklaracja polskiego wydawcy, że akt wdraża daną dyrektywę.

## Narzędzia

| Plik | Co robi |
|---|---|
| `pozyskiwanie/eurlex/wykaz_celex_ue.py` | wykaz sygnatur CELEX po polsku, rocznikami |
| `pozyskiwanie/eurlex/metadane_ue.py` | tytuł, rodzaj, EuroVoc, powiązania |
| `pozyskiwanie/eurlex/pobierz_akty_ue.py` | treść; wznawialny, dzielony na maszyny |
| `pozyskiwanie/eurlex/dociag_ue.py` | dociąg: odpowiedzi 300 i akty tylko w PDF |
| `baza/schematy/41_prawo_ue.sql` | schemat `prawo_ue_budowa` |
| `baza/ladowanie/prawo_ue_wczytaj.py` | wczytanie partiami z commitem |
| `baza/ladowanie/prawo_ue_eurovoc_z_podstawy.py` | EuroVoc dla wersji skonsolidowanych |

Wszystkie są wznawialne i pomijają to, co już leży — bieg da się przerwać
i podjąć bez strat.

## Co zostaje otwarte

1. **7 300 aktów bez treści po polsku.** Sprawdzone, nie do pobrania z CELLAR:
   na każdym z trzech formatów odpowiada 404, zostaje samo zawiadomienie
   metadanych. W większości decyzje w sprawach koncentracji (`…M…`), których
   Urząd Publikacji po polsku nie ogłosił. Wykaz:
   `poza-baza/kanaly/akty-prawne/eurlex-wykazy/_bez-tresci-po-polsku.tsv` (katalog ewidencji zdjęty 21.09.2026 — wykazy biegów poza projektem).
   **Nie szukać tego drugi raz w CELLAR** — jeżeli kiedyś, to w EUR-Lex WWW
   albo w wersji angielskiej z tłumaczeniem, co jest osobną decyzją.

2. **Jednostki redakcyjne aktów UE** (artykuł, ustęp, litera) nie są wydzielone.
   Tekst stoi w całości. Segmentacja to osobne zadanie — struktura jest w XHTML-u
   źródłowym, ale skład trzyma już tekst czysty, więc segmentacja pójdzie
   z tekstu albo z ponownego pobrania Formexu.

3. **Wektory i indeksy pełnotekstowe** dla prawa UE nie są policzone —
   odłożone rozstrzygnięciem Operatora razem z całym indeksowaniem.

4. **Powiązanie aktu podstawowego z jego wersjami skonsolidowanymi po stronie
   zapytań** istnieje w `powiazanie_ue`, ale nie ma widoku, który dla danego
   CELEX-u wskazuje brzmienie na dzień. To robota warstwy zapytań, nie zbioru.

5. **Odświeżanie.** Dziennik Urzędowy UE wychodzi codziennie. Bieg przyrostowy
   nie jest jeszcze wpięty w obieg aktualizacji — `wykaz_celex_ue.py` trzeba
   puścić na bieżącym roczniku (plik rocznika usunąć, żeby przeliczył), potem
   `pobierz_akty_ue.py` i `prawo_ue_wczytaj.py`, które biorą wyłącznie nowe.
