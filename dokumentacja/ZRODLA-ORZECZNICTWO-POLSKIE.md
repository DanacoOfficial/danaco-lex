---
name: ZRODLA-ORZECZNICTWO-POLSKIE
description: Drogi maszynowego pozyskania polskiego orzecznictwa — punkty, pomiary, pułapki, ograniczenia prawne
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: ustalenia z badania
---

# Orzecznictwo polskie — drogi pozyskania

Badanie z 14.09.2026, 114 rzeczywistych wywołań. Priorytet Operatora: SN, TK, SO, SA, SR.

## Rozstrzygnięcie

**Każdy szczebel z priorytetu ma sprawdzoną drogę maszynową z pełną treścią i pełną
metryką — bez rozpoznawania obrazu, bez captchy, bez kluczy dostępowych.**

| Punkt | Sądy | Orzeczeń | Tezy | Tempo | Czas kompletu |
|---|---|---:|---|---|---|
| `apiorzeczenia.wroclaw.sa.gov.pl/ncourt-api` | SA, SO, SR | **465 434** | **tak, pole `thesis`** | 58–142 dok/s przy P=32 | **1–3 h**, ~17 GB |
| `sn.pl` — proxy `snproxy` | SN | **205–215 tys.** (zmierzone) | nie | 7,5 dok/s przy P=8 | ~7,7 h |
| `ipo.trybunal.gov.pl/ipo/Sprawa?dokument=N` | TK | ~25 500 | nie | 0,6 dok/s przy P=6 | ~12 h |
| `orzeczenia.uzp.gov.pl` | KIO | **35 617** | nie | 1,21 PDF/s przy P=6 | ~8 h |

Komplet priorytetowy: **doba pracy ciągłej.**

## Portal Orzeczeń — pułapka w nazwie hosta

Host nazywa się `apiorzeczenia.wroclaw.sa.gov.pl`, ale **serwuje całą Polskę**: w próbce
widać SO Warszawa, SO Poznań, SR Bydgoszcz, SA Katowice, SR Brzesko, SR Ostrołęka.

Jednocześnie **żaden inny host tego wzorca nie działa**: osiem z jedenastu apelacji nie
ma rekordu DNS, Gdańsk i Katowice zwracają stronę sądu, Szczecin ma certyfikat wystawiony
na inną nazwę. Centralny `orzeczenia.ms.gov.pl/ncourt-api` nie działa w ogóle.

Kontrakt jest samodokumentujący: `GET /ncourt-api/application.wadl`.

Rzeczy, które trzeba zrobić dobrze:

- **Nie iterować po globalnym przesunięciu.** Zmierzone: `offset=0` — 0,8 s,
  `offset=150000` — 27,0 s, `offset=300000` — **46,8 s**. Naiwna pętla zamienia pobranie
  dwugodzinne w kilkudniowe. Tnij po zakresie dat, miesiącami.
- **Równoległość 16–32, nie więcej.** P=32 daje 58,5 dok/s, **P=64 spada do 44,6**.
- **1–5 % pozycji nie ma opublikowanej treści** — `/judgement/content` zwraca 404 dla
  poprawnego identyfikatora z indeksu. To stan normalny, nie usterka.

Objętość roczna: szczyt **49 484 w 2015 r.**, 2024 — 18 671, 2026 — 5 081 do września.
Najstarsze orzeczenie: 20 lipca 1994.

## Sąd Najwyższy — kanał wyczerpany

Zmierzona liczebność przez sumowanie okien miesięcznych:

| Rok | Orzeczeń | Rok | Orzeczeń |
|---|---:|---|---:|
| 1990 | **0** | 2015 | 9 194 |
| 1995 | 311 | 2020 | 12 894 |
| 2000 | 915 | 2023 | 20 236 |
| 2005 | 2 271 | 2024 | 18 975 |
| 2010 | 2 812 | 2025 | 18 920 |

**Baza SN zaczyna się między 1990 a 1995 rokiem** — starszego orzecznictwa w tym kanale
nie ma wcale. Całość to 205–215 tysięcy, a **my mamy już 203 454**. Poprzedni system
wyczerpał ten kanał niemal w całości; nowy zaciąg da przyrost głównie z lat 2024–2026,
rzędu 49 tysięcy.

Wolumen wystrzelił po 2020 roku: z 2 812 w 2010 do dwudziestu tysięcy rocznie. Ponad
połowa całej bazy pochodzi z ostatnich sześciu lat. Przyrost miesięczny to około
1 600 orzeczeń — **cztery minuty pobierania, żeby nadążać za bieżącym orzecznictwem**.

Pułapki: `www.sn.pl` zwraca **403 bez nagłówka User-Agent**; ścieżki bez przedrostka
`/pl/` idą na 404; wyszukiwarka tnie po cichu na 10 000 rekordach (`strona=101` zwraca
cztery rekordy zamiast błędu), więc dla lat 2019 i późniejszych trzeba ciąć miesięcznie;
API **nie podaje łącznej liczby wyników** — liczebność wyznacza się wyszukiwaniem
binarnym po numerze strony.

## SAOS — martwy tam, gdzie potrzebny

Liczniki wyglądają zachęcająco: 38 081 orzeczeń SN, 9 503 TK, 22 168 KIO. Nic nie
sygnalizuje, że zbiór jest zamrożony:

| Rodzaj sądu | Ostatnie orzeczenie |
|---|---|
| Sąd Najwyższy | **22 czerwca 2016** |
| Trybunał Konstytucyjny | **9 grudnia 2015** |
| Krajowa Izba Odwoławcza | **6 września 2018** |
| sądy administracyjne | **zero pozycji** |
| sądy powszechne | do 2025, ale z datami niemożliwymi w indeksie: `3013-12-04`, `2101-04-14` |

Wniosek: SAOS nadaje się wyłącznie na szybki start, nie jako źródło docelowe.

## Zrzuty z Hugging Face — sprawdzić zawartość, nie opis

| Zbiór | Rekordów | Objętość | Licencja | Ocena |
|---|---:|---|---|---|
| `overthelex/pl-court-decisions` | 2 830 029 | 13,3 GB | CC BY 4.0 (deklaracja wgrywającego) | **metryka wydrążona** |
| `JuDDGES/pl-court-raw` | 437 450 | 25,7 GB | **brak** | najlepszy jakościowo, ma `thesis` |
| `JuDDGES/pl-nsa` | ~1,8 mln | 31,3 GB | **brak** | jedyna droga do NSA i WSA bez własnego pobierania |

Pierwszy reklamuje 2,83 mln orzeczeń, ale w próbce 50 000 rekordów **wszystkie pola
metryki poza nazwą sądu, rodzajem i datą są puste**: sygnatura, wydział, sędzia,
podstawy prawne, hasła, ECLI. Bez otwarcia pliku Parquet nie da się tego wykryć.

## CBOSA — brak legalnej drogi maszynowej

`robots.txt` blokuje **dokładnie te ścieżki, które służą do enumeracji**: `/cbo/find`,
`/cbo/search`, `/cbo/do/*`, `/doc/*.txt`. Osobno zabrania wszystkiego robotowi GPTBot.

Sama treść pod `/doc/<id>` jest dostępna i działa — dwadzieścia kolejnych pobrań, sto
procent powodzenia, bez captchy. **Problemem jest brak identyfikatorów**: mapy witryny
zawierają **5 434 adresy z datą 2009 roku** przy bazie rzędu 2,3 mln, a identyfikatory
to dziesięcioznakowe ciągi szesnastkowe, których nie da się wyliczyć.

Droga formalna: wniosek o ponowne wykorzystywanie informacji sektora publicznego do
**Prezesa NSA**, na podstawie ustawy z 11 sierpnia 2021 r. Ustawa wskazuje interfejs
programistyczny jako formę preferowaną dla danych dynamicznych.

## Ograniczenie prawne dotyczące tez

Samo orzeczenie jest wyłączone spod ochrony prawnoautorskiej jako dokument urzędowy,
ale **teza redakcyjna opracowana przez zespół zbioru urzędowego może być odrębnym
utworem**. Przy repozytorium komercyjnym oznacza to:

- **nie kopiujemy tez** z OSNC, OSNKW ani z komercyjnych systemów informacji prawnej,
- bierzemy **autotezy z pola `thesis`** Portalu Orzeczeń — sprawdzone, występuje,
- albo generujemy własne, przez bramkę pokrycia cytatem.

To domyka wątek z badania źródeł tez: 950 371 tez w bazie zastanej wobec około 45 000
dostępnych publicznie.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
