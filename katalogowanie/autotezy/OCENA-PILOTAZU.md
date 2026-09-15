---
name: OCENA-PILOTAZU
description: Ocena jakości pilotażu Auto-Tez na próbie 100 tez losowanej warstwowo po instancji — werdykty, najczęstsze wady, rekomendacje zmian w prompcie i w popraw_tezy.py przed biegiem masowym
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: raport kontrolny; żadna teza nie została odrzucona ani zmieniona
---

# Ocena pilotażu Auto-Tez

## 1. Metryka próby

| Pozycja | Wartość |
|---|---|
| Zbiór | `katalogowanie/autotezy/wyniki-poprawione/*.jsonl` |
| Stan na moment próby | **2026-09-14T22:41Z** — 281 plików, 28 100 rekordów |
| Pliki wciąż dochodzą | tak; ostatni w chwili losowania: `tezy-9003-02.jsonl` |
| Ziarno losowania | **20260914** (`random.Random(20260914).sample`) |
| Dobór | warstwowy po organie, **równy: 34 SN + 34 SA + 34 SO = 102** |
| Ramka losowania | wyłącznie rekordy `status = "gotowa"` z niepustym polem `teza` (27 478) |
| Skrypt | `katalogowanie/autotezy/ocena_pilotazu.py` |
| Werdykty szczegółowe | `katalogowanie/autotezy/ocena-pilotazu-probka.jsonl` (pierwszy wiersz to metryka) |

Dobór równy, nie proporcjonalny: przy proporcjonalnym (SN 54,0 %, SO 29,6 %, SA 16,4 %)
warstwa SA liczyłaby 16 tez, co nie pozwoliłoby porównać instancji między sobą. Odsetki
dla całego zbioru podano niżej dodatkowo jako ważone liczebnością warstw.

Rekordy `blad-formatu` (619 z 28 100, **2,20 %**) nie weszły do próby — nie zawierają tezy.
Przy ocenie całego biegu należy je liczyć jako stratę.

## 2. Wynik — liczebności i odsetki

### 2.1. Werdykt według warstwy

| Warstwa | dobra | do-poprawy | zła | Razem |
|---|---:|---:|---:|---:|
| SN | 0 (0,0 %) | 22 (64,7 %) | 12 (35,3 %) | 34 |
| SA | 0 (0,0 %) | 27 (79,4 %) | 7 (20,6 %) | 34 |
| SO | 1 (2,9 %) | 18 (52,9 %) | 15 (44,1 %) | 34 |
| **Próba łącznie** | **1 (1,0 %)** | **67 (65,7 %)** | **34 (33,3 %)** | **102** |
| Po zważeniu liczebnością warstw | 0,9 % | 63,6 % | **35,5 %** | — |

Doliczając rekordy `blad-formatu`, udział materiału nienadającego się do publikacji
wynosi około **37 %** biegu.

### 2.2. Sposób oceny

45 tez ocenionych ręcznie z wglądem w treść orzeczenia (58 przeczytanych łącznie z samą
tezą i metryką), 57 regułą maszynową odtwarzającą kryteria przyjęte przy lekturze.
Ocena ręczna przeważa nad regułą; pole `ocena` w pliku JSONL wskazuje, która została użyta.

Kryteria werdyktu:

- **zła** — halucynacja podstawy (jednostka nie występuje w orzeczeniu), zły akt prawny,
  teza będąca rozstrzygnięciem sprawy albo streszczeniem stanu faktycznego, dane
  identyfikujące sprawę (sygnatura, kwota, data, inicjały).
- **do-poprawy** — treść wierna orzeczeniu, ale wada formy: teza szablonowa, przepisany
  fragment orzeczenia, długość poza limitem, mniej niż cztery zdania funkcyjne, skrót aktu
  w tezie, oznaczenie strony.
- **dobra** — cztery funkcje obecne, treść swoista dla orzeczenia, bez wad z listy wyżej.

## 3. Najczęstsze wady

### 3.1. Teza szablonowa o art. 233 § 1 k.p.c. — wada numer jeden

**7 383 tezy (26,87 % całego biegu) wskazują jako podstawę art. 233 § 1**, a 7 367 z nich
to **ten sam tekst** (w całym zbiorze występują dwa warianty). W próbie ten jeden szablon
objął 32 ze 102 tez, w tym 16 z 34 tez SA.

> Swobodna ocena dowodów oznacza ocenę dokonaną w granicach wyznaczonych zasadami logiki,
> doświadczenia życiowego oraz całokształtem zgromadzonego materiału, nie zaś ocenę dowolną. […]

Tekst jest poprawny prawniczo i pasuje do każdego orzeczenia odwoławczego — czyli spełnia
dokładnie opis z rozdziału IX pkt 5 promptu, przy którym model miał zwrócić `BRAK_PODSTAWY`.

Gorzej: szablon bywa przypisywany orzeczeniom, w których art. 233 § 1 w ogóle nie występuje.
Przykłady z próby:

| Nr | Sygnatura | Wada |
|---|---|---|
| 33 | SA II AKa 233/20 | sprawa karna, a wskazano **art. 233 § 1 k.p.c.**; w procedurze karnej odpowiednikiem jest art. 7 k.p.k. |
| 60 | SN I CSK 198/23 | postanowienie przedsądowe o kredycie; art. 233 § 1 nie pada w treści |
| 17 | SA I AGa 392/21 | sprawa o wierzytelność z wyciągu bankowego; przepis nie pada w treści |
| 98, 99 | SO II Ka 848/23, IX Ka 510/19 | sprawy karne z k.p.c. jako aktem |

### 3.2. Szablony przedsądowe

Kolejne **około 5 %** biegu to formuły o przyjęciu skargi kasacyjnej do rozpoznania
(art. 398⁹ § 1 — 2 306 tez plus warianty z `pkt`). Rozdział IX pkt 4 promptu zakazuje ich
wprost, jeżeli uzasadnienie tylko powtarza ustawowe przesłanki. Model ich nie odrzuca.

**Model ani razu nie zwrócił `BRAK_PODSTAWY`** — 0 rekordów na 28 100. Bramka
bezpieczeństwa promptu jest w praktyce martwa.

### 3.3. Teza jako rozstrzygnięcie albo streszczenie sprawy

**2 936 tez (10,68 %) zaczyna się od wyrazu „Sąd”**, czego rozdział VII pkt 2 zakazuje.
W próbie cztery tezy są wprost sentencją albo relacją sprawy:

- nr 80 (SO IV U 742/23): „Sąd zmienia zaskarżone decyzje i przyznaje wnioskodawcy prawo
  do emerytury pomostowej począwszy od dnia 26 maja 2023 r. […]” — sentencja z datą.
- nr 55 (SN II KK 332/23): „Kasacja podlegała oddaleniu jako oczywiście bezzasadna […],
  ponieważ Sąd Najwyższy uznał […]”.
- nr 68 (SN III KK 147/20): „Sąd Najwyższy oddalił kasację […] za spowodowanie wypadku
  drogowego […], którego skutkiem była śmierć pasażera” — streszczenie stanu faktycznego.
- nr 85 (SO II K 54/21): kwalifikacja prawna czynu w tej jednej sprawie zamiast normy.

### 3.4. Przepisywanie z orzeczenia

Flaga `cytat-8-wyrazow` obejmuje **12 012 tez** w zbiorze surowym. W próbie **54 tezy
(52,9 %) mają co najmniej ośmiowyrazowy ciąg wspólny z orzeczeniem, 39 (38,2 %) co najmniej
dwunastowyrazowy, a 8 co najmniej czterdziestowyrazowy** (miernik obcięty na 40 — faktyczne
ciągi bywają dłuższe). Prompt zakazuje już sześciu wyrazów. Najczęstszy wariant to
przepisanie brzmienia przepisu (nr 58, 64, 73, 95, 96, 97).

### 3.5. Długość poza limitem

**7 808 tez (28,42 %) ma poniżej 500 znaków, 621 (2,26 %) powyżej 1100** — łącznie
30,68 % poza zakresem, mimo że generator miał powtarzać generację w takim wypadku.
Skrajności z próby: 133 znaki (nr 89, jedno zdanie) i 1 720 znaków (nr 94).
Mediana długości w próbie: 641 znaków, przy zakresie docelowym 700–950.

Brak zdania o skutku prawnym jest wadą powszechną: **55 tez ze 102** ma mniej niż cztery
zdania o pełnej treści.

### 3.6. Skróty aktów i indeksy górne w jednostce redakcyjnej

- **6 382 jednostki redakcyjne (23,23 %) zawierają skrót aktu** („art. 481 k.c.”,
  „art. 398⁹ § 1 k.p.c.”), czego zakazuje rozdział III pkt 1.
- **6 142 tezy (22,35 %) zawierają skrót aktu w treści** — zakaz z rozdziału VII pkt 9.
- Indeks górny: `popraw_tezy.py` zamienił 6 254 zapisy na Unicode, ale **102 jednostki
  (0,37 %) nadal mają sklejony numer** („art. 3851”), a tylko 173 (0,63 %) zapisano
  daszkiem zgodnie z promptem. Zapis Unicode jest sprzeczny z rozdziałem III pkt 2, który
  wymaga daszka — prompt i `popraw_tezy.py` idą w przeciwne strony.
- **152 jednostki (0,55 %) to listy albo zakresy przepisów** („art. 65 ust. 1 i 2 oraz
  art. 66”), zakazane rozdziałem III pkt 3.

### 3.7. Dane osobowe

Wzorce twarde — nazwisko, inicjały, adres, PESEL — **nie wystąpiły w żadnej z 102 tez**.
Wykryte trafienia dotyczą kategorii miękkich i są to:

| Kategoria | Tez w próbie |
|---|---:|
| oznaczenie strony („powód”, „skarżący”, „ubezpieczony”) | 12 |
| nazwa sądu w tezie | 7 |
| data w tezie | 3 |
| sygnatura, kwota, inicjały | 0 |

Depersonalizacja jest zatem **najmocniejszym punktem pilotażu**. Ryzyko ujawnienia danych
osobowych oceniam jako niskie; problemem jest jakość jurydyczna, nie ochrona danych.

### 3.8. Powtarzalność w całym zbiorze

**14 771 tez (53,8 %) należy do grup, w których co najmniej dwie tezy mają identyczne
pierwsze 100 znaków.** Dwanaście najczęstszych szablonów pokrywa 33,0 % biegu.
Dla produktu komercyjnego oznacza to, że co druga pozycja bazy nie wnosi nic własnego.

## 4. Rekomendacje przed biegiem masowym

### 4.1. Zmiany w `prompt_systemowy.txt`

1. **Wymuszenie `BRAK_PODSTAWY` przez listę wyzwalaczy, nie przez zasadę ogólną.**
   Rozdział IX pkt 4–5 jest sformułowany jako zasada, którą model pomija. Zastąpić go
   zamkniętą listą sytuacji rozstrzyganych przed redakcją:
   - jedyną podstawą jest art. 233 § 1 k.p.c. albo art. 7 k.p.k. i sąd nie wykłada
     żadnego kryterium własnego — **zawsze `BRAK_PODSTAWY`**;
   - orzeczenie jest postanowieniem o przyjęciu albo odmowie przyjęcia skargi kasacyjnej
     (art. 398⁹ k.p.c., art. 535 § 3 k.p.k.) i uzasadnienie tylko powtarza przesłanki —
     **zawsze `BRAK_PODSTAWY`**.
   Te dwie reguły zdejmują z biegu około 30 % wadliwego materiału.
2. **Krok kontrolny „czy wskazana jednostka pada w tekście”** dopisać do procedury
   z rozdziału II jako krok 3a, z nakazem zwrotu `BRAK_PODSTAWY`, gdy nie pada.
3. **Reguła gałęzi:** przy sygnaturze karnej (Ka, AKa, KK, Kow, Kp, Kz, Ks) zakaz
   wskazywania k.p.c. i k.c.; przy cywilnej — zakaz k.p.k. i k.k. Dopisać do rozdziału III.
4. **Zakaz przepisywania obniżyć do progu sprawdzalnego maszynowo** i powiedzieć wprost,
   że dotyczy również brzmienia przepisu przytoczonego w orzeczeniu. Rozdział VI mówi
   o sześciu wyrazach, a generator mierzy osiem — ujednolicić na sześć w obu miejscach.
5. **Zdanie o skutku prawnym wymusić strukturalnie**: dodać do JSON pole
   `skutek_prawny` wypełniane osobno i doklejane do tezy, zamiast liczyć na samokontrolę.
   Przy 55 tezach ze 102 poniżej czterech zdań samokontrola z rozdziału XI nie działa.
6. **Rozstrzygnąć zapis indeksu górnego** — daszek (rozdział III pkt 2) albo Unicode
   (`popraw_tezy.py`). Rekomendacja: Unicode w danych, daszek tylko jako dopuszczalne
   wejście od modelu, i zapisać to w obu miejscach.
7. **Skrót aktu w jednostce redakcyjnej** — przenieść zakaz z rozdziału III do rozdziału XI
   jako punkt samokontroli z przykładem negatywnym; obecne sformułowanie jest ignorowane
   w co czwartym rekordzie.

### 4.2. Zmiany w `popraw_tezy.py`

Skrypt obecnie naprawia wyłącznie nazwę aktu i indeks górny. Do dodania, **wyłącznie jako
flagi i pola pomocnicze, bez odrzucania tez** (decyzja Operatora z 14.09.2026):

1. **`odetnij_skrot_aktu`** — usunięcie końcówki „k.c.”, „k.p.c.”, „k.k.”, „k.p.k.”, „k.s.h.”
   z pola `jednostka_redakcyjna` i przeniesienie jej do `akt_prawny`, gdy to pole jest puste
   albo niezgodne. Naprawa mechaniczna, 6 382 rekordy, ryzyko znikome.
2. **Flaga `teza-szablonowa`** — skrót SHA-1 z pierwszych 200 znaków tezy; rekord
   oznaczany, gdy ten sam skrót występuje w zbiorze więcej niż 20 razy. Pozwala odsiać
   szablony bez czytania.
3. **Flaga `podstawa-niezgodna-z-galezia`** — sygnatura karna przy akcie cywilnym
   i odwrotnie. W próbie wyłapuje wszystkie tezy z pkt 3.1.
4. **Flaga `teza-jest-rozstrzygnieciem`** — wzorzec na początek tezy: `^\s*Sąd\b`,
   „Kasacja podlegała”, „Apelacja została”, „podlegała oddaleniu”. 2 936 rekordów.
5. **Flaga `cytat-N`** z faktyczną długością najdłuższego wspólnego ciągu wyrazów zamiast
   binarnej `cytat-8-wyrazow`; pozwala oddzielić ciąg ośmiowyrazowy od czterdziestowyrazowego.
   Wymaga treści orzeczenia — do policzenia na etapie łączenia z paczkami.
6. **Flaga `jednostka-bez-pokrycia`** przeniesiona z generatora i policzona ponownie po
   naprawie indeksu górnego; obecna flaga `jednostka-niezakotwiczona` (6 091 rekordów)
   powstała przed poprawką i część trafień jest fałszywa.
7. **Naprawa 102 sklejonych indeksów**, których obecna reguła nie objęła — `indeks_gorny`
   wymaga, aby numer przekraczał ostatni artykuł kodeksu, więc nie łapie przypadków
   w ustawach spoza słownika `OSTATNI_ART`.

### 4.3. Decyzja o biegu masowym

Przy obecnym prompcie **około 35 % biegu to materiał zły, a 64 % wymaga poprawki** —
tez nadających się do publikacji bez ingerencji jest około 1 %. Zalecam **wstrzymanie
biegu masowego** do czasu wprowadzenia zmian z pkt 4.1.1–4.1.5 i powtórzenie pilotażu na
jednej paczce (1 000 orzeczeń). Próg odbioru proponuję ustawić na: tez szablonowych poniżej
5 %, tez z ciągiem dłuższym niż sześć wyrazów poniżej 10 %, tez poza limitem długości
poniżej 5 %, tez będących rozstrzygnięciem 0 %.

Materiał już wytworzony ma wartość jako zbiór do dalszej obróbki — nie zalecam jego
kasowania, lecz oznaczenie flagami z pkt 4.2 i odłożenie do przeglądu po poprawieniu promptu.

## 5. Pliki

| Plik | Treść |
|---|---|
| `katalogowanie/autotezy/ocena_pilotazu.py` | losowanie warstwowe i kontrole automatyczne |
| `katalogowanie/autotezy/ocena-pilotazu-probka.jsonl` | 102 werdykty szczegółowe z uzasadnieniem i wynikami kontroli |
| `katalogowanie/autotezy/OCENA-PILOTAZU.md` | niniejszy raport |

Żaden plik w `wyniki/`, `wyniki-odzyskane/` ani `wyniki-poprawione/` nie został zmieniony.
