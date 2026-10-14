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

## Drugie podejście, 19.09.2026 — co zostało po biegach 22–24

Po przebudowie składu (`zrodla_biblioteka/akty`) obie wady wróciły w pomiarze, bo biegi 22–24 zostawiły część materiału:

| | Akty centralne — naprawa 83 | Prawo miejscowe — naprawa 84 |
|---|---|---|
| Co zostało | 786 plików Dz.U./M.P. 2000–2009 i 788 tekstów w bazie: bieg 22 brał tekst tylko przy udziale glifów > 0,2 % | 72 tys. plików: bieg 24 zmieniał wyłącznie wiersze ze znamieniem pewnym, więc wiersze z samymi `¹ ³ ñ` („Za³¹cznik”, „s¹”, „zadañ”, „Rozdzia³”, „z³”) zostały zepsute |
| Nowa reguła | zamiana słowo po słowie (teksty kilkujęzyczne w kolumnach jednego wiersza); `ç ê` → ć ź zawsze, bo francuskie litery są w tych plikach zepsute inaczej (`è`→`¯`, `ê`→`˘`, `ç`→`˜`, `à`→ samodzielne `∫`); `à` → ą poza słowami francuskimi; w wierszu ze wzorem (`∑`, `∗`) tylko słowa z polskimi glifami | w pliku z pomyłką (≥ 3 słowa z `¹ ³ ñ` w środku) każde słowo z tymi znakami przy literze; w pozostałych tylko `¹ ³` w środku słowa (na końcu bywa przypisem: „lokalnych¹”); jednostka miary (`m³`, także sklejona „m³wody”) nietknięta |
| Baza | `akty.akt_tekst`, `akty.brzmienie`, `akty.jednostka.tytul`, `akty.akt_tekst_zlozony` (rejestry `naprawy.kodowanie_kroju_*_20260919`) | `prawo_miejscowe_budowa.tekst_aktu`, `…jednostka_redakcyjna`, `nadzor_budowa.tresc` (rejestr `naprawy.kodowanie_cp1250_20260919`) |
| Oryginały plików | kwarantanna `2026-09-19-kodowanie-kroju` | kwarantanna `2026-09-19-kodowanie-cp1250` (obie skasowane 21.09.2026 po weryfikacji napraw) |

Ta sama mapa glifów kroju co w `naprawa_kodowania.py` wyszła niezależnie z częstości znaków i słów — to potwierdza
tabelę wyżej. Pułapka nowa: apostrof `´` w nazwiskach („Oates´a”, „L´UNION”) — dlatego tekst całego aktu dostaje
zamianę tylko przy co najmniej 5 glifach kroju, a pojedyncze jednostki tylko z glifami `´ ˝ ƒ Ê` albo `∏` wewnątrz słowa.

## „ş” w miejscu „ż” i „°”, 19.09.2026 wieczorem — naprawy 114 i 116

Trzecia rodzina: krój PDF, w którym pdftotext oddaje „ż” jako „ş” (s z cedyllą, U+015F), „Ż” jako „Ş”, a w części
Dz.U. 2015–2021 także znak stopnia „°” jako „ş” („20şC”, „16ş42'”). Polszczyzna „ş” nie zna, ale znają je nazwy
rumuńskie w aktach UE i umowach („Timişoara”, „Bucureşti”) — dlatego:

- naprawa 114 (tylko dzienniki wojewódzkie): wyraz z „ş” zmienia się na wyraz z „ż”, gdy wynik jest w słowniku
  (wyrazy z 200 tys. treści orzeczeń); przy co najmniej trzech potwierdzonych wyrazach, stanowiących połowę wyrazów
  z „ş” w pliku, zmieniają się wszystkie (cząstki przeniesień, nazwy własne). Plik z literami rumuńskimi albo
  tureckimi obok „ş” (także mojibake UTF-8 „Ĺş” = „ź” w załącznikach XML) zostaje bez zmian. Wynik: 527 plików,
  207 723 zamiany; oryginały w kwarantannie `2026-09-19-s-cedilla` (skasowana 21.09.2026);
- naprawa 116 (cały skład aktów): „ş” zaraz po cyfrze → „°”; 296 wystąpień w 74 plikach; oryginały
  w kwarantannie `2026-09-19-s-cedilla-stopien` (skasowana 21.09.2026).

Bazę wyrównują naprawy 85, 86 i 103 z plików składu.
