# 45 541 uchwał odrzuconych przez bramkę „luka w numeracji" — rozpoznanie

| | |
|---|---|
| Stan | rozpoznane i **naprawione 17 września 2026** (poprawka w kodzie, zmierzona) |
| Powód w kolejce | `segmentacja: znacznik paragrafu został w treści jednostki — luka w numeracji` |
| Aktów | 45 541 — największa pojedyncza grupa odrzutów rozbioru prawa miejscowego |

## Co robi bramka

`baza/segmentacja/lokalne_jednostki.py`, funkcja `_znacznik_zostal`: jeżeli
w treści już wyciętej jednostki został kolejny znacznik `§ N.`, to znaczy, że
rozbiór go przeoczył — akt idzie do kolejki zamiast wejść z dziurawą numeracją.
Bramka jest słuszna i tego nie zmieniam.

## Czego bramka nie odróżnia

Uchwała zmieniająca budżet przytacza w swojej treści **cudzą numerację**.
Przykład zmierzony, `DzUrzWoj-mazowieckie_2022_03157.txt` (uchwała
nr XLVI/428/2022 Rady Miejskiej w Zakroczymiu):

```
§ 1. W uchwale nr XLIV/405/2021 Rady Miejskiej w Zakroczymiu z dnia
30 grudnia 2021 r. … wprowadza się następujące zmiany:
 1) §1 otrzymuje brzmienie:
   "§ 1. Ustala się dochody budżetu gminy w łącznej kwocie 40 904 772,57 zł …";
 2) §2 otrzymuje brzmienie:
   "§ 2. Ustala się wydatki budżetu gminy …";
 3) § 5 otrzymuje brzmienie:
  "§ 5. 1. Ustala się rezerwę ogólną …".
 § 2. Wykonanie powierza się Burmistrzowi Zakroczymia.
 § 3. Uchwała wchodzi w życie z dniem podjęcia …
```

Akt ma **trzy własne paragrafy** (1, 2, 3). Wewnątrz § 1 stoi pięć znaczników
cudzych: `§1`, `§ 1.`, `§2`, `§ 2.`, `§ 5.` — trzy z nich w cudzysłowie, dwa
w powołaniu bez cudzysłowu i bez kropki.

## Co reguła już umie, a czego nie

W kodzie stoją cztery zabezpieczenia:

| zabezpieczenie | co wyłapuje |
|---|---|
| `_bez_cytatow` | znacznik w cudzysłowie `„…”`, `"…"`, `»…«` |
| `WZ_ZNACZNIK_ZOSTAL` z `(?<![„"])` | znacznik tuż za znakiem cudzysłowu |
| `WZ_ZWROT_ZMIANY` / `…_PRZED` | `§ 4. otrzymuje brzmienie` po obu stronach znacznika |
| `WZ_JEDNOSTKA_ZMIENIAJACA` | jednostka mówiąca „w uchwale nr … wprowadza się następujące zmiany" |

Ostatnie z nich powinno przepuścić ten akt w całości, a mimo to akt **jest
w kolejce**. Znaczy to, że znacznik uznany za lukę stoi w **innej jednostce niż
ta, która niesie zwrot zmieniający** — rozbiór wyciął § 1 krócej, niż sięga
wyliczenie zmian, i ogon z cudzą numeracją trafił do kolejnej jednostki, gdzie
żadne z czterech zabezpieczeń go już nie tłumaczy.

## Co trzeba sprawdzić przed poprawką

1. Na którym znaczniku rozbiór tnie § 1 — czy nie na `§ 2.` z przytoczenia
   złożonego bez cudzysłowu (wiersz `2) §2 otrzymuje brzmienie:`).
2. Czy sygnał „akt jest zmieniający" nie powinien działać **na poziomie aktu**,
   a nie jednostki: skoro przedmiot mówi „zmieniająca uchwałę", cudza numeracja
   w treści jest spodziewana wszędzie, nie tylko w jednostce ze zwrotem.
3. Czy po zdjęciu bramki dla takich aktów numeracja własna (1, 2, 3) jest ciągła
   — jeżeli tak, rozbiór jest prawidłowy i akt może wejść.

**Poprawki nie wprowadzam bez tego sprawdzenia.** Bramka chroni przed aktem
z dziurawą numeracją wpuszczonym po cichu; jej rozluźnienie na ślepo zamieniłoby
45 541 aktów w kolejce na nieznaną liczbę aktów z niepełnym rozbiorem w bazie.
Sprawdzenie wymaga uruchomienia rozbioru na próbce, czego w tej chwili nie mogę
zrobić — zapisuję więc rozpoznanie, a nie zmianę w kodzie.

## Sprawdzenie i poprawka — wykonane 17 września

Sonda na przykładzie z tego opisu potwierdziła hipotezę co do joty: znacznik, który
zapala bramkę, stoi **nie w § 1**, lecz w jego punkcie:

```
punkt 2: „…dochody majątkowe w kwocie 6 890 971,84 zł."; 2) §2 otrzymuje brzmienie:
         "§ 2. Ustala się wydatki budżetu gminy w łącznej kwocie 45 402 095,34 zł…
```

Zwrot zmieniający („W uchwale nr … wprowadza się następujące zmiany") niesie rodzic,
a bramkę zapala dziecko — żadne z czterech zabezpieczeń nie sięgało w dół drzewa.

**Poprawka:** sygnał aktu zmieniającego dziedziczy się po rodzicu na całą gałąź,
ale **wyłącznie wtedy, gdy własna numeracja paragrafów jest ciągła 1..k**. Drugi
warunek jest sprawdzianem liczonym na każdym akcie, nie próbką: przy numeracji
ciągłej luki nie ma z definicji, więc znacznik w treści jest cudzą numeracją.

| próbka 2 000 aktów z kolejki (ziarno 20260917) | aktów |
|---|---:|
| przechodzi przed poprawką | 237 |
| przechodzi po poprawce | **358** |
| dołożonych przez poprawkę | +121 (+51 %) |
| z dołożonych — z dziurą we własnej numeracji | **0** |

Sam sygnał dziedziczony, bez warunku ciągłości, przepuszczał 360 aktów — dwa z nich
miały dziurę. Warunek ciągłości te dwa zatrzymał, kosztem niczego.

Przeniesione na całą grupę: poprawka odblokowuje **około 2 700 z 45 541** uchwał.
Reszta zostaje w kolejce, bo ma rzeczywistą dziurę w numeracji własnej — to inna
wada (paragraf bez znaku § albo paragraf wchłonięty przez poprzednika), nie ta.

Testy `baza/segmentacja/test_lokalne_jednostki.py` — 37 przechodzi, w tym
`test_paragraf_poza_kolejnoscia_odklada_akt`, który pilnuje, żeby akt z § 7 po § 1
nadal szedł do kolejki.

## Bieg na całości — wykonany 17 września

Grupa została otwarta na nowo (`powod` z przedrostkiem `ponowiony po dziedziczeniu
sygnalu zmiany:`, 45 601 wierszy) i rozbiór przeszedł po niej biegiem
`segmentacja-prawo-miejscowe-2026-09-17-luka`:

| | aktów |
|---|---:|
| wzięte do rozbioru | 45 567 |
| **pocięte** | **8 900** |
| jednostek redakcyjnych | **225 391** (§ 57 207, ust. 37 234, pkt, lit., zał.) |
| zostaje w kolejce — luka w numeracji własnej | 28 600 |
| zostaje — pominięty numer stoi jako wiersz treści | 7 917 |

Zasięg wyszedł wyżej niż szacunek z próbki (2 700): próbka trafiała w roczniki
z gorszym OCR. Reszta kolejki to dwie inne wady, opisane osobno.

## Paragraf, któremu zginął znak § — trzeci przebieg rozbioru (17.09.2026)

Druga co do wielkości grupa odrzutu, `pominięty numer stoi w korpusie jako wiersz
treści — paragraf bez znaku §`, to ta sama uchwała budżetowa widziana z drugiej
strony: skład albo OCR gubi sam znak, zostaje `2. Określa się limity wydatków…`.
Bramka słusznie nie pozwalała przykryć takiego wiersza treścią poprzednika — ale
zostawiała akt w kolejce zamiast odzyskać przepis.

**Rozstrzyga numeracja, nie kształt wiersza.** Trzeci przebieg rozbioru (wchodzi
tylko po odrzuceniu z tego jednego powodu) dopisuje `§` przed gołym numerem
**wyłącznie wtedy, gdy ten numer jest następnym oczekiwanym numerem paragrafu**
i nigdzie w korpusie nie stoi ze znakiem. Wiersz o numerze innym niż oczekiwany
zostaje nietknięty — to wyliczenie w treści ustępu, nie paragraf.

| próbka 2 000 aktów z tej grupy (ziarno 20260917) | aktów |
|---|---:|
| przechodzi przed zmianą | **0** |
| przechodzi po zmianie | **1 263** (63,2 %) |
| zostaje w kolejce | 720 |

Sprawdzone w treści na `DzUrzWoj-kujawsko-pomorskie_2016_04889`: wiersz
`2. Określa się limity wydatków na programy inwestycyjne…` stoi między `§ 1.`
a `§ 3.` i jest paragrafem drugim — rozbiór go odzyskuje. W tym samym akcie
wiersz `2. Ustala się wydatki w kwocie 5.000 zł…` stoi po `§ 8.`, gdzie numeracja
oczekuje 9 — znaku nie dostaje i zostaje ustępem, tak jak powinien.

Testy: `test_paragraf_bez_znaku_paragrafu_zostaje_odzyskany` (odzysk) oraz
`test_goly_numer_poza_kolejnoscia_nie_dostaje_znaku` (zakaz), 38 przechodzi.
