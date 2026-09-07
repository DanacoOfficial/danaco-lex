---
name: danaco-lex-audyt-20260904
description: >-
  Przeglad witryny danaco-lex.pl z 04.09.2026: 46 adresow mapy witryny, 159 odnosnikow
  wewnetrznych, liczby deklarowane wobec stanu bazy, model handlowy, wyszukiwarka
  w biegu pojedynczym i rownoleglym, naglowki, SEO i dostepnosc. Wszystko mierzone
  na produkcji. Dokument obiegu wewnetrznego.
product: Danaco Core CRS
version: v1.1.0
date: 04.09.2026
mark: Danaco Core CRS
---

# Przeglad danaco-lex.pl — 04.09.2026

Przejecie urwanej sesji audytu. Zakres: 46 adresow z mapy witryny, 6 stron
zywych poza mapa, 159 unikalnych odnosnikow wewnetrznych, dwie trasy API,
piec biegow wyszukiwarki (jeden pojedynczy, cztery rownolegle), naglowki
odpowiedzi, certyfikat, warstwa stylow dostarczana do przegladarki oraz
liczby deklarowane w tekscie wobec stanu `lex.db`. Wszystko sprawdzane
pomiarem na produkcji, nie z dokumentacji. **Zadnej zmiany nie wprowadzono.**

## 1. Usterki krytyczne — do decyzji Operatora

### 1.1. Witryna glosi dwa wykluczajace sie modele handlowe

Na tej samej witrynie, czesto na tej samej stronie, staja obok siebie:

| Twierdzenie | Gdzie |
|---|---|
| „Baza polskiego prawa · dostep bezplatny", „Dostep bezplatny, bez konta" | naglowek i sekcja glowna strony glownej |
| „Czy korzystanie jest bezplatne? **Tak.** Wyszukiwarka i cala baza sa dostepne bez oplat i bez zakladania konta" | `/faq` |
| „Korzystanie z wyszukiwarki jest bezplatne i nie wymaga konta" | `/dla-firm`, `/dla-kancelarii`, `/dla-uczelni` |
| „7 dni bezplatnie, potem **299 zl miesiecznie**" | strona glowna (nizej), `/cennik` |
| „Po 7 dniach repozytorium i wyszukiwarka **przestaja byc dostepne**, a konto zostaje" | `/cennik` |

Czytelnik nie ma jak ustalic, ile kosztuje usluga. Na witrynie prawniczej
to ta sama kategoria ryzyka co przy e-kancelarii (art. 5 ustawy
o przeciwdzialaniu nieuczciwym praktykom rynkowym): przekaz wprowadza w blad
co do ceny. Rozstrzygniecie nalezy do Operatora — model jest darmowy,
czy platny; dopiero potem mozna ujednolicic teksty.

### 1.2. Cennik sprzedaje funkcje, ktorych nie ma

`/cennik` opisuje pakiet Pro (299 zl/mc) i wymienia jako jego zawartosc:
historie wyszukiwan z powrotem do watku, zapisane akty i orzeczenia,
pobieranie orzeczen jako PDF, rezygnacje „w kazdej chwili z panelu",
potwierdzenie adresu poczty otwierajace 7 dni. Rownoczesnie `/rejestracja`
i `/zaloguj` mowia wprost: **„Konta jeszcze nie dzialaja"**. Nie istnieje
zaden panel, zadna rejestracja, zaden kanal platnosci — w kodzie witryny sa
tylko dwie trasy API (`/api/stan`, `/api/szukaj`), zadnego formularza.

Przycisk **„Wyprobuj 7 dni" stoi w naglowku kazdej strony** i prowadzi
do komunikatu, ze rzecz nie dziala. To jest lejek prowadzacy w sciane.

### 1.3. Oznaczenia artykulow bez indeksu gornego — kotwica niesprawdzalna

Wyszukiwarka odpowiada kotwica `art. 3851 § 1 KC`. Przepis o takim numerze
nie istnieje; chodzi o **art. 385¹ KC**. Zrodlo bledu jest w bazie, nie
w modelu: w `lex.db` kolumna `oznaczenie` przechowuje `art. 3851 KC`,
`art. 3852 KC`, `art. 3853 KC`. Zapytanie kontrolne:

```
select count(*) from artykuly where oznaczenie like '%¹%' or oznaczenie like '%²%';
-> 0
```

**Zero z 869 962 oznaczen ma indeks gorny** — notacja zostala splaszczona
na wejsciu, w calej bazie. Dotyczy calej rodziny przepisow „z indeksem"
(art. 385¹–385³ KC, art. 446¹ KC, art. 353¹ KC, art. 55¹ KC i dalej).
W produkcie, ktorego zasada nadrzedna brzmi „kazde zdanie ma kotwice",
kotwica wskazujaca nieistniejaca jednostke redakcyjna podwaza cala obietnice:
czytelnik nie odnajdzie przepisu w zadnym innym zrodle.

Naprawa jest po stronie zasilania bazy (przywrocenie indeksu gornego przy
imporcie albo pole `numer_indeks`), nie po stronie witryny.

### 1.4. Liczba autotez nie ma pokrycia w bazie

`/o-bazie`, `/o-nas`, `/orzecznictwo`, `/cennik` i `/repozytorium` podaja
za `src/data/baza.ts` wartosc **87 156 autotez** i zawezaja ja zdaniem
„Dla orzeczen **SN, SA i SO** baza zawiera 87 156 autotez". Pomiar:

```
select sad_typ, count(*) from orzeczenia where teza_pochodna=1 group by 1;
WSA 600 259 | NSA 141 467 | SO 79 624 | SR 30 645 | SA 30 148   (razem 882 143)
```

Rozbieznosc jest podwojna. Autotez jest **882 143, nie 87 156** — dziesiec
razy wiecej. Zakres podany w tekscie jest nieprawdziwy w obie strony:
**SN nie ma ani jednej autotezy**, a SA+SO daja 109 772, nie 87 156;
nie wymieniono za to sadow administracyjnych, ktore trzymaja 741 726 autotez,
czyli 84% calosci. Pozostale liczby na witrynie sa zgodne z baza (p. 4).

## 2. Usterki srednie

### 2.1. Trzy strony indeksowalne poza mapa witryny

`/cennik`, `/wyszukiwarka` i `/repozytorium` odpowiadaja 200, maja
`robots: index, follow`, wlasny `canonical` i sa linkowane z `/mapa-strony`,
ale **nie ma ich w `sitemap.xml`** (46 adresow zamiast 49). Wsrod nich strona
cennika i jedna z dwoch stron wejscia do wyszukiwarki.

### 2.2. Brak naglowka Content-Security-Policy

Odpowiedz niesie HSTS z `preload`, `X-Frame-Options`, `X-Content-Type-Options`,
`Referrer-Policy` i `Permissions-Policy`. **CSP nie ma zadnego.** To jedyna
luka w skadinad kompletnym zestawie.

### 2.3. Kolejkowanie wyszukiwan widoczne dla uzytkownika

Zamek serializujacy odczyty (naprawa bledu wspolbieznosci z 03.09) dziala
poprawnie merytorycznie (p. 4.4), ale czas rosnie liniowo z kolejka:

| bieg | czas |
|---|---|
| pojedynczy | 74 s |
| 1. z czterech rownoleglych | 67 s |
| 2. | 82 s |
| 3. | 142 s |
| 4. | **186 s** |

nginx dopuszcza 300 s, wiec zadanie nie ginie. Interfejs nie mowi jednak,
ze zadanie czeka w kolejce — po trzech minutach ciszy uzytkownik zamknie karte.
Do rozwazenia: komunikat o pozycji w kolejce albo wlasny nawigator na watek
(indeks ANN jest i tak mapowany na poziomie procesu).

### 2.4. Rotacja kont wyczerpuje sie po kilku wyszukaniach

Po pieciu biegach kontrolnych `/api/stan` pokazal **2 z 4 kont na karencji**.
Przy zapowiadanym ruchu komercyjnym cztery konta w rotacji to za malo;
strona `/status` uczciwie o tym informuje, ale to nie zastepuje przepustowosci.

### 2.5. Drobne

`/rejestracja` i `/zaloguj` maja `canonical` wskazujacy strone glowna zamiast
siebie. Sa `noindex`, wiec skutek jest niewielki, ale zapis jest bledny.

## 3. Sprawdzone i sprawne

| Kontrola | Wynik |
|---|---|
| `sprawdz.sh` — warstwy, nasluchy, izolacja sieciowa | **19/19 OK** |
| 46 adresow z `sitemap.xml` | **46 × 200**, mediana 0,057 s |
| 159 unikalnych odnosnikow wewnetrznych | **159 × 200**, zero zerwanych |
| tytul, opis i canonical na kazdej stronie | komplet, **zero duplikatow** |
| `lastmod`, `changefreq`, `priority` w mapie | na kazdym z 46 wpisow |
| `robots.txt` | poprawny, `/api/`, `/szukaj?` i `/status` wylaczone |
| favikona, `apple-icon`, obraz OG, manifest | **200** (pozycja z przekazania zamknieta) |
| certyfikat | wazny do 30.10.2026 |
| kontrola jezyka DL-TG-01 | **0 sformulowan zabronionych jako twierdzenie** |
| standard DL-CSS-01 | **zero literalow barwy** poza definicjami tokenow |
| warstwa komponentow w dostarczonym CSS (62 KB) | `.lx-pojemnik` 3, `.lx-karta` 8, `.lx-btn` 10, `.lx-stan` 8, `.lx-kotwica` 3, `.hero` 40 |
| dostepnosc strony glownej | `lang="pl"`, jedno `h1`, skip-link, wszystkie obrazy z `alt` |
| ochrona trasy wyszukiwania | obce `origin` → 403, 6 zapytan na minute → 429 |

### 3.1. Liczby zgodne z baza

| Twierdzenie na witrynie | Pomiar w `lex.db` |
|---|---|
| 3 165 187 orzeczen | **3 165 187** |
| 869 962 przepisy | **869 962** |
| 37 018 aktow | **37 018** |
| 3378 komentarzy | **3378** |
| 1115 linii orzeczniczych | **1115** |

Wszystkie poza autotezami (p. 1.4) zgadzaja sie **co do jednostki**. To jest
przeciwienstwo tego, co pokazal audyt e-kancelarii, i nalezy to odnotowac.

### 3.2. Blad wspolbieznosci z 03.09 nie wraca

Cztery wyszukiwania puszczone rownoczesnie — zachowek, przedawnienie faktury,
alimenty, klauzula niedozwolona. Kazda odpowiedz **pasuje do swojego pytania**:

| pytanie | kotwice |
|---|---|
| zachowek | art. 991 § 1 KC, art. 992 KC, art. 993 § 2 KC, art. 996 KC, V CSK 336/18 (SN) |
| przedawnienie faktury | art. 118 KC + komentarz, I C 39/07, IX GC 9/12 |
| alimenty | art. 138 KRO, III Cz 818/14, III RC 332/18 |
| klauzula niedozwolona | art. 385¹ § 1–3 KC, art. 385³ KC (podane jako „3851", „3853" — p. 1.3), II CSKP 163/23, II CSKP 690/23 |

**22 zdania odpowiedzi, 22 z kotwica, zero bez.** Slad kwerendy jawny
(3–5 zapytan na bieg, z liczba trafien). Zaden wynik nie wyciekl miedzy watkami.

## 4. Rekomendowana kolejnosc naprawy

1. **Rozstrzygniecie modelu handlowego** (1.1) — decyzja Operatora, blokuje 1.2.
2. **Indeks gorny w oznaczeniach** (1.3) — dotyka zasady nadrzednej produktu;
   naprawa w zasilaniu bazy, nie w witrynie.
3. **Liczba i zakres autotez** (1.4) — jedna wartosc w `src/data/baza.ts`
   i dwa zdania w `/o-bazie` oraz `/orzecznictwo`.
4. Cennik: albo ukryc do czasu uruchomienia kont, albo przepisac w czasie
   przyszlym i zdjac CTA z naglowka (1.2).
5. `sitemap.xml` o trzy adresy (2.1), CSP (2.2), canonical stron kont (2.5).
6. Kolejka i przepustowosc kont (2.3, 2.4) — do planu, nie na dzis.


---

# Aneks — stan na 04.09.2026, 02:20

Sprawdzenie po godzinie od przekazania przegladu. Trzy pozycje zamkniete
przez sesje sasiednia, pomiar na produkcji.

| pozycja | stan |
|---|---|
| 1.1 dwa wykluczajace sie modele handlowe | **ZAMKNIETA** |
| 1.2 cennik sprzedaje funkcje, ktorych nie ma | **ZAMKNIETA** |
| 1.3 oznaczenia bez indeksu gornego | otwarta |
| 1.4 liczba i zakres autotez | otwarta — `baza.ts:10` nadal `87_156`, nadal zdanie „SN, SA i SO" |
| 2.1 trzy strony indeksowalne poza mapa | **ZAMKNIETA** — mapa ma 50 adresow |
| 2.2 brak Content-Security-Policy | otwarta |
| 2.3–2.5 kolejka, konta w rotacji, canonical | otwarte |

**1.1** — wszystkie strony mowia teraz jedno: 7 dni bezplatnie, potem 299 zl
miesiecznie. Twierdzenia „dostep bezplatny, bez konta" zniknely ze strony glownej,
`/faq` i stron dla instytucji. Ryzyko z art. 5 upnpr zdjete.

**1.2** — konta dzialaja. W witrynie jest piec tras `api/konto/*` (link, sesja,
wyloguj, wypisz, zapisane), logowanie bez hasla jednorazowym odsylaczem,
a `/api/szukaj` zwraca `401 brak_sesji` niezalogowanemu. Bramka i teksty sa
zgodne — to wazne: sama bramka bez poprawienia `/faq` byłaby gorsza niz stan
sprzed poprawki.

## Uwaga wykraczajaca poza ten produkt

danaco-data pracuje na granicy pamieci: **20,9 z 23,4 GiB zajete, swap 2047/2047
wyczerpany, presja IO 25%**. Budzet uslug LEX:

| usluga | pamiec |
|---|---|
| `danaco-lex-web` (stara platforma `:8770`) | **8,46 GiB** |
| `danaco-lex-api` (zasila e-kancelarie) | 4,91 GiB |
| `danaco-lex-most-witryna` (zasila te witryne) | 4,87 GiB |
| pozostale siedem uslug LEX razem | 0,43 GiB |

Skutek zmierzony po stronie siostrzanego produktu: 66 stron przepisow
e-kancelaria.app **migocze** — losowo oddaja 404, po czym same wracaja.
Przyczyna w dzienniku `danaco-lex-api`: `sqlite3.OperationalError: database is
locked` przy zapisie licznika uzycia klucza, gdy dysk jest zaduszony.

`danaco-lex-web` to droga odwrotu opisana w przekazaniu jako „stoi na danaco-data
niezgodnie z podzialem serwerow, do decyzji Operatora". Ta decyzja ma teraz cene:
jej wygaszenie zwalnia **8,46 GiB, czyli 36% maszyny**. Nie wykonano — wygaszenie
drogi odwrotu nalezy do Operatora.

---

Danaco Core CRS v1.1.0 / © Danaco Holding Group
