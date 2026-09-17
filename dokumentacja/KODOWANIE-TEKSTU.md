# Wadliwe kodowanie tekstu — dwie różne wady i dwie różne naprawy

Stan na 16.09.2026. W bazie występują **dwie odrębne wady kodowania polskich znaków**.
Wyglądają podobnie — polskie litery zamienione na obce — ale mają różne przyczyny,
różne mapy i różne pułapki. Pomylenie ich psuje tekst.

| | Akty centralne (Dz.U., M.P.) | Prawo miejscowe (dzienniki wojewódzkie) |
|---|---|---|
| Przyczyna | czcionka PDF o własnym układzie glifów | bajty strony kodowej 1250 odczytane wedle 1252 |
| Objaw | `podró˝nych`, `ZAS¸UGI`, `ROZPORZÑDZENIE` | `Urzêdowy`, `Odp³atnoœæ`, `TREŒÆ`, `MA£OPOLSKIEGO` |
| Skąd mapa | **ustalona z kontekstów w samych tekstach** | **wyliczona z obu stron kodowych** |
| Zakres | akty centralne, roczniki ok. 1996–2008 | dzienniki wojewódzkie sprzed 2012 |
| Narzędzie | `pozyskiwanie/eli-sejm/narzedzia-tekstu/naprawa_kodowania.py` | `pozyskiwanie/eli-sejm/narzedzia-tekstu/kodowanie_cp1250.py` |
| Bieg | `baza/naprawy/22_kodowanie_calosc.py`, `23_kodowanie_sklad.py` | `baza/naprawy/24_kodowanie_prawo_miejscowe.py` |

## Wada pierwsza: własny układ glifów czcionki (akty centralne)

Czcionka w PDF-ie ma własny układ znaków, więc `pdftotext` oddaje litery wedle tego
układu, a nie wedle znaczenia. Nie wynika on z żadnej normy, **więc mapy nie da się
wyliczyć — trzeba ją ustalić z kontekstów w samych tekstach**:

| glif | znaczy | z czego odczytano |
|---|---|---|
| `∏` `¸` | ł Ł | `¸om˝y` = Łomży |
| `´` `¢` | ę Ę | `PRZEDSI¢BIORSTWA` |
| `˝` `˚` | ż Ż | `U˚YTECZNOÂCI` |
| `Ê` `Â` | ś Ś | `wysokoÊç`, `Ârodki` |
| `ƒ` `¡` | ń Ń | `PA¡STWOWEGO` |
| `Ñ` | Ą | `ROZPORZÑDZENIE` |

**Pułapka.** Przy pierwszym podejściu przyjęto `¸` jako `ż` i `Ñ` jako `Ń` — obie
z założenia, obie błędnie. Dało to `ZASŁUGI` → `ZASżUGI`. Wyłapał to sprawdzian
na próbce, zanim cokolwiek trafiło do bazy. **Żadnego glifu nie wolno przyjąć
z podobieństwa kształtu — tylko z kontekstu, w którym wyraz staje się polskim słowem.**

Glify wspólne z francuskim (`à`, `ç`, `ê`) podmienia się wyłącznie wtedy, gdy po
podmianie cały wyraz jest polskim słowem. Umowy międzynarodowe mają teksty równoległe
i francuskie `à travers` musi zostać nietknięte.

## Wada druga: pomylone strony kodowe (prawo miejscowe)

Tekst zapisano bajtami strony 1250 (środkowoeuropejskiej), a odczytano wedle strony
1252 (zachodnioeuropejskiej). Każdy bajt oddaje jeden znak, więc pomyłka jest
odwracalna co do znaku, a **mapa wynika wprost z obu stron kodowych i nie ma w niej
nic uznaniowego** — wylicza ją pętla po bajtach 0x80–0xFF. Pięćdziesiąt różnic,
w tym piętnaście polskich liter: `ê`→ę, `œ`→ś, `æ`→ć, `¿`→ż, `Œ`→Ś, `£`→Ł, `Ê`→Ę,
`Æ`→Ć, `¯`→Ż, `Ÿ`→ź, `¥`→Ą, `³`→ł, `¹`→ą.

### Czego nie wolno ruszać

**Jednostki miary z potęgą.** `m³` to metr sześcienny i jest **poprawny**. Co więcej:
**strona 1250 w ogóle nie zawiera znaku potęgi** — jej bajt B3 to małe `ł`. Obecność
`³` albo `²` **dowodzi więc, że fragment nie przeszedł przez pomyloną stronę kodową**.
Ślepa podmiana zrobiłaby z `10 m³` — `10 mł`, a z `1 m²` — `1 m˛`.

Stąd podział znamion:

- **pewne** (`ê œ æ ¿ Œ £ Ê Æ ¯ Ÿ ¥`) — litery zachodnioeuropejskie, w polskim akcie
  nieobecne; ich obecność dowodzi wady;
- **niepewne** (`¹ ³`) — potęgi; podmieniane tylko w wierszu, który ma już znamię pewne,
  i z pominięciem wzorca jednostki miary.

Znak potęgi dwa usunięto z mapy całkiem: na stronie 1250 jego bajt to ogonek, który
nigdy nie jest literą.

**Obce nazwiska.** `ñ` nie jest znamieniem pewnym, bo bywa w nazwiskach.

### Naprawa idzie wierszami, nie całymi plikami

Część plików jest **mieszana**: żywa pagina u góry strony bywa zepsuta, a treść pod nią
poprawna. Wiersze bywają też złożeniem dwóch szpalt, z których jedna jest zepsuta,
a druga nie — poprawna jednostka miary potrafi stać obok tekstu wadliwego w tym samym
wierszu. Dlatego wiersz bez znamienia pewnego zostaje nietknięty.

Wykrywanie wierszami znajduje **więcej** niż całoplikowe: **37,5 %** roczników sprzed
2012 ma choć jeden zepsuty wiersz, wobec **22 %** zepsutych w całości. Po 2012 wada
praktycznie nie występuje (0,2 %).

## Bezpiecznik: niezmienniki strukturalne, nie miara słownikowa

Obie naprawy podmieniają znak na znak, więc sprawdzian jest ten sam i twardy:

1. **długość tekstu musi zostać ta sama** — nic nie może zniknąć ani przybyć;
2. **po naprawie nie może zostać żadne znamię pewne**.

Tekst, który któregoś warunku nie spełnia, zostaje **nietknięty**, a jego oznaczenie
trafia do `kontrola/kodowanie-watpliwe.tsv` albo `kontrola/kodowanie-pm-odrzucone.tsv`.

**Czego nie używać.** Pierwotnie bezpiecznikiem był udział rozpoznanych słów polskich
w akcie. Miara okazała się zła i odrzuciła 922 naprawy **poprawne**: spada ona przy
dokumentach pełnych nazw obcych i nazwisk — załącznikach z wykazami miejsc, listach
odznaczonych — choć sama naprawa jest bez zarzutu. Najniżej oceniony akt miał jedyną
zmianę `Kaczyƒski` → `Kaczyński`.

## Baza i skład naprawiane razem

Treść stoi w dwóch miejscach i **oba trzeba naprawić w jednym biegu**, inaczej się
rozjadą:

- akty centralne — plik składu oraz `akty.akt_tekst.tekst`;
- prawo miejscowe — plik składu oraz `prawo_miejscowe_budowa.tekst_aktu.tekst`.

Rozjazd już raz w tym projekcie powstał i długo nie był widoczny: część aktów
centralnych ma w `zrodlo_plik` ścieżkę sprzed przemianowania gałęzi (`DU/` zamiast
`DzU/`), więc pliku nie da się odnaleźć po tej kolumnie. Dlatego skład naprawia
osobny bieg idący **od strony plików** (`23_kodowanie_sklad.py`).

Długość tekstu się nie zmienia, więc `liczba_znakow` w prawie miejscowym zostaje
zgodna sama z siebie i nie wymaga dotknięcia.

## Materiał przyrasta — naprawa jest pętlą

Pobieranie prawa miejscowego wciąż schodzi rocznikami do 1999, czyli dokładnie tam,
gdzie wada występuje najczęściej. Jeden przebieg nie wystarcza: podczas pierwszego
(64 781 plików) biegi pobierające dołożyły kolejne 5 525 plików z wadą.

`24_kodowanie_prawo_miejscowe.py` powtarza przebieg, dopóki cokolwiek znajduje,
a z opcją `--pilnuj <sekundy>` stoi na dyżurze i wraca po materiał dołożony
w międzyczasie. **Dopóki pobieranie trwa, dyżur ma chodzić.**

## Wynik biegów z 16.09.2026

| | Akty centralne | Prawo miejscowe |
|---|---:|---:|
| Aktów/plików z wadą | 12 836 | 70 306 |
| Naprawionych w bazie | 12 836 | 1 455 |
| Plików składu naprawionych | 9 381 | 70 306 |
| Odrzuconych | 0 | 0 |
| Pozostało z wadą | 0 | 0 |

Cofnięcie: `baza/robocze/kodowanie-*-20260916`.

## Wyrażenie regularne na kolumnie tekstu prawa miejscowego — zapora, nie sam warunek

**Wada zmierzona 17 września, 03:33.** Kontrola kodowania
(`baza/naprawy/24_kodowanie_prawo_miejscowe.py`) puszczała wzorzec po całej
kolumnie `prawo_miejscowe_budowa.tekst_aktu`. Najdłuższy akt ma **288 136 100
znaków**; dopasowanie wzorca do takiej wartości żąda bufora ponad 1 GB, a serwer
odmawia:

```
ERROR:  invalid memory alloc request size 1152593972
FATAL:  terminating background worker "parallel worker" due to administrator command
```

Skutek był gorszy, niż wygląda: padało **całe zapytanie**, więc kontrola nie
dawała wyniku dla żadnego aktu — nie tylko dla tego jednego. Zapis do bazy w tym
czasie żaden nie szedł, więc danych to nie ruszyło.

**Sam warunek `length(tekst) <= 40 000 000` nie wystarcza.** Planista może
policzyć wzorzec przed warunkiem i wtedy pada tak samo — zmierzone: wersja płaska
przewraca się po 29 sekundach. Działa dopiero zapora optymalizatora:

```sql
SELECT akt_id, tekst FROM (
  SELECT akt_id, tekst FROM prawo_miejscowe_budowa.tekst_aktu
   WHERE length(tekst) <= 40000000 OFFSET 0) z
 WHERE z.tekst ~ '[…]'
```

`OFFSET 0` blokuje przeniesienie warunku, więc wzorzec widzi wyłącznie wiersze
poniżej progu. Całą tabelę przechodzi wtedy w 4 min 33 s.

**Akty ponad progiem nie znikają w ciszy** — jest ich 100 i każdy trafia do
`kontrola/kodowanie-pm-odrzucone.tsv` z powodem `tekst-ponad-prog-kontroli-kodowania`.

Pozostałe kolumny tekstu są bezpieczne: najdłuższe brzmienie ma 6,6 mln znaków,
najdłuższa jednostka miejscowa 9,5 mln — rząd wielkości poniżej granicy alokacji.
