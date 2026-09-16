# Kolejka `terytorium` prawa miejscowego — czym naprawdę jest i co ją domyka

Ustalone: 2026-09-16. Bieg `terytorium-odmiana-2026-09-16`.
Kod: `baza/czyszczenie/terytorium_nazwy_odmiana.py`, `baza/czyszczenie/terytorium_domkniecie_kolejki.py`.
Sprawdziany: `baza/czyszczenie/test_terytorium_nazwy_odmiana.py`.

## Założenie, które pomiar obalił

Poprzednia sesja przyjęła, że gros pozycji w grupie „gmina: nazwa nieznaleziona
w rejestrze TERC" to **nazwy historyczne** — gmina zniesiona, połączona albo
przemianowana po dniu ogłoszenia aktu — więc nie błąd, tylko stan faktyczny.
Założenie nie było zmierzone.

Próbka losowa 600 pozycji tej grupy (nie z początku porządku identyfikatorów):

| ustalenie | udział |
|---|---:|
| ogon doklejony do nazwy przy wydobyciu nagłówka | 56,3 % |
| odmiana i postać nazwy (miejscownik, dopełniacz, nazwa dwuczłonowa, wtręt, skrót) | ok. 25 % |
| nazwa naprawdę nieobecna w rejestrze wedle stanu bieżącego | **poniżej 10 %** |

Nazwy historyczne są marginesem, nie gros. Po domknięciu biegu grupa kandydatów
na nazwę historyczną liczy **5 107 pozycji** wobec 218 tysięcy, od których zaczynano.

## Co psuło dopasowanie

1. **Ogon w nazwie organu.** Wydobycie nagłówka dokleja do nazwy `Public key:`,
   `Data: 2012-03-16`, numer pozycji albo dalszy ciąg zdania z korpusu
   (`Rady Gminy Tymbark określonych w programie, o którym mowa w § 1.`).
   To ta sama wada wydobycia, którą opisuje `WADA-ZYWA-PAGINA-OCR.md`.
2. **Równa liczba wyrazów.** `_zgodne` w `lokalne_terytorium.py` porównuje nazwy
   tylko wtedy, gdy mają tyle samo wyrazów, a wspólny przedrostek musi objąć nazwę
   z rejestru bez dwóch końcowych liter. `Białegostoku` wobec `Białystok` daje
   wspólny przedrostek czterech liter przy progu siedmiu — nie ma trafienia.
3. **Remis na nazwie podobnej.** `OLSZTYNA` trafiało jednakowo w `Olsztyn`
   i w `Olsztynek`, więc pozycja szła do kolejki jako niejednoznaczna.
4. **Nazwa powiatu jest przymiotnikowa.** `RADY POWIATU W NOWYM MIEŚCIE LUBAWSKIM`
   nie da się porównać wprost z `nowomiejski`.

## Czym to zastąpiono

**Szkielet spółgłoskowy.** Nazwa sprowadzana jest do samych spółgłosek po uzgodnieniu
polskich wymian (`st`/`ść`, `d`/`dz`, `t`/`ć`, `zd`/`źdź`) i zdjęciu końcówek
fleksyjnych. `Mieście` i `Miasto` dają `mst`, `Ujeździe` i `Ujazd` dają `jzd`.
Przyjmowane jest wyłącznie trafienie jednoznaczne w województwie publikatora.

**Powiat po siedzibie.** Siedziba powiatu jest gminą w rejestrze, a powiat jej
rodzicem — `Nowe Miasto Lubawskie` prowadzi do powiatu `nowomiejski`. Rejestr
rozstrzyga sam; nazwy nie bierzemy z własnego słownika.

Zysk zmierzony warstwami na próbce 418 pozycji z jednym organem:

| warstwa | narastająco | przyrost |
|---|---:|---:|
| stan przed biegiem | 0,0 % | — |
| obcięcie ogona, wtręty, skróty | 54,1 % | +54,1 pkt |
| ogon zdaniowy | 69,4 % | +14,8 pkt |
| powtórzona nazwa organu | 70,1 % | +0,7 pkt |
| szkielet spółgłoskowy | 84,0 % | +13,9 pkt |
| dopiski, dopełniacz przymiotnikowy | 85,2 % | +1,2 pkt |

Powiat wskazany siedzibą: 87,8 % na próbce 377 pozycji.

Trafność sprawdzona przeglądem 50 par „napis w akcie → jednostka TERC" (25 najczęstszych
i 25 losowych z 3 519 różnych): **50 / 50 poprawnych**, łącznie z rozstrzygnięciem
`OLSZTYNA → Olsztyn` wobec `Olsztynek`.

## Organ spoza samorządu to rozstrzygnięcie, nie odrzucenie

W dzienniku wojewódzkim ogłaszają też organy bez własnej jednostki w podziale
terytorialnym. Dostają własny rodzaj organu i pozycja jest zamknięta:

| rodzaj | pozycji |
|---|---:|
| sąd administracyjny | 13 947 |
| regionalna izba obrachunkowa | 13 927 |
| związek międzygminny i komunalny | 5 657 |
| inspekcja weterynaryjna | 4 642 |
| regionalny dyrektor ochrony środowiska | 3 575 |
| komisarz wyborczy | 456 |
| zarząd gospodarki wodnej | 176 |
| pozostałe organy administracji rządowej | 30 |

Pozycje z nagłówkiem `W IMIENIU RZECZYPOSPOLITEJ POLSKIEJ` to wyroki sądów
administracyjnych uchylające akty prawa miejscowego — nie akty organu samorządu.

## Co zostaje otwarte i dlaczego

| powód zawężony | pozycji | co by to ruszyło |
|---|---:|---|
| brak nazwy organu w nagłówku | 41 132 | wydobycie nagłówka, nie dopasowanie nazwy |
| akt dwóch organów (porozumienie, aneks) | 17 744 | jedno terytorium tam nie istnieje — potrzebny model wielu jednostek |
| napis nie pasuje do wzorca nazwy organu | 11 260 | rozszerzenie wzorców albo wydobycie nagłówka |
| nagłówek nie jest nazwą organu | 7 581 | wydobycie nagłówka |
| nazwa wskazuje kilka gmin w województwie | 6 480 | rozstrzyga powiat albo siedziba organu, nie sama nazwa |
| nazwa nieobecna w rejestrze bieżącym | 5 107 | rejestr TERC z historią |

Żadna z tych pozycji nie została zamknięta na siłę.

---

# Wada wydobycia nagłówka — przyczyna ustalona pomiarem

Ustalone: 2026-09-16. Bieg `terytorium-kotwica-2026-09-16`.
Kod: `baza/czyszczenie/terytorium_kotwica_naglowka.py`,
`baza/czyszczenie/terytorium_powiat_rozstrzyga.py`,
`baza/naprawy/44_terytorium_wada_naglowka.py`.
Sprawdziany: `baza/czyszczenie/test_terytorium_kotwica_naglowka.py`.

## Przyczyna nie była żadną z podejrzewanych

Sprawdzano cztery podejrzenia: żywą paginę po OCR, czytanie w poprzek dwóch łamów,
nagłówek na poprzedniej stronie skanu, akt zaczynający się preambułą. Żadne nie jest
przyczyną. Przyczyną jest **kotwica bloku tytułowego**.

`lokalne_naglowek` szuka początku bloku tytułowego wyrażeniem `\bPoz\.\s*(\d+)`
bez rozróżnienia wielkości liter i bierze trafienie pierwsze. Gdy tekst aktu nie
niesie żywej paginy dziennika — a tak jest wszędzie tam, gdzie plik zaczyna się
wprost od `UCHWAŁA Nr …` — pierwsze `poz.` wypada w podstawie prawnej:

```
Na podstawie art. 18 ust. 2 pkt 8 ustawy z dnia 8 marca 1990 r. o samorządzie
gminnym (Dz. U. z 2001 r. Nr 142, poz. 1591, z późn. zm.) uchwala się, co następuje:
```

Blok tytułowy zostaje wtedy PRZED kotwicą, a rozbiór czyta środek akapitu z podstawami
prawnymi. Wypada z tego nie tylko organ, ale i typ aktu, data podjęcia i województwo.
Adres `Dz. U. z 2001 r. Nr 142, poz. 1591` to ustawa o samorządzie gminnym, powoływana
w co drugiej uchwale rady gminy — stąd skala.

Próbki losowe po 600 pozycji, udział pozycji, w których kotwica trafiła w cytat:

| grupa | udział | w tym `poz. 1591` |
|---|---:|---:|
| brak nazwy organu w nagłówku | **62,8 %** | 136 |
| nagłówek nie jest nazwą organu | 39,8 % | 1 |
| napis nie pasuje do wzorca | 7,0 % | 4 |

Ponowny rozbiór tym samym kodem — na tekście z bazy i na pliku źródłowym — dawał
organ w **0 na 600** pozycji. Plik nie niesie więcej niż baza; wada jest w kotwicy.

## Kotwica sprawdzona numerem pozycji

Numer pozycji publikacyjnej znany jest z adresu aktu, nie z treści, więc kotwicę da się
**sprawdzić zamiast zgadywać**: kotwicą jest wyłącznie wiersz niosący TEN numer —
`Poz. N` wielką literą albo samotny `N` nad blokiem tytułowym. Gdy takiego wiersza
nie ma, blok tytułowy zaczyna się od pierwszego wiersza pliku.

Zysk na próbce 600 pozycji grupy „brak nazwy organu": organ odzyskany z nagłówka
w 34,2 %, z tego przypięte do TERC 22,3 %, zamknięte rodzajem organu 7,5 %.

Precyzja liczona **na materiale, który zmiana dokłada** — przegląd ręczny 14 pozycji
przyjętych tą drogą: **14 / 14 poprawnych**. Sprawdzian wsteczny na 1 500 aktach JUŻ
przypiętych: 619 razy ta sama jednostka, **2 razy inna (0,13 %)**, reszta bez
rozstrzygnięcia z tej drogi. Oba rozjazdy to strony dziennika z kilkoma pozycjami.

## Odczyt nazwy organu z korpusu — zmierzone i odrzucone

Nazwa organu stoi w treści aktu: w zwrocie wiążącym („Rada Gminy X uchwala,
co następuje") i w podpisie przewodniczącego. Na próbce 600 pozycji grupy „brak nazwy
organu" korpus wskazywał **jedną jednostkę zgodnie w 61,7 %** pozycji (gmina 315,
powiat 40, województwo 15). Liczba kusząca — i nieprawdziwa jako miara.

Przegląd ręczny 16 aktów, które ta droga DOKŁADA: **około 10 poprawnych na 16**,
czyli precyzja ~0,63 wobec progu 0,98. Dwa kształty porażki:

1. **Pozorna jednomyślność.** Odsiew po województwie publikatora milcząco gubi
   wzmiankę spoza województwa. Porozumienie powiatu płońskiego ze wschowskim wskazywało
   sam Płońsk, bo Wschowa leży w lubuskim — jednomyślność z jednego głosu.
2. **Plik niosący całą stronę dziennika.** Przy kilku pozycjach na stronie
   (`Poz. 570, 571, 572`) wzmianki mieszają się między sąsiednimi aktami.
   `pomorskie-2001-571` dostałoby gminę Rumia przy nagłówku Rady Miasta w Kościerzynie.

Po zawężeniu — wszystkie wzmianki muszą się przypiąć, co najmniej trzy, bez stron
zbiorczych i bez aktów dwustronnych — zysk spadł do **3,7 %** i **0,2 %**, czyli poniżej
progu, przy którym zmiana wchodzi. Droga odrzucona; jej rozpoznanie służy już tylko
do zawężenia powodu w kolejce.

To ten sam kształt porażki, co rozplot łamów w `WADA-ZYWA-PAGINA-OCR.md`: warunek
zgodności jest spełniany przez materiał uszkodzony równie łatwo, jak przez poprawny.

## Gmina niejednoznaczna — rozstrzyga powiat z treści

Grupa „nazwa wskazuje kilka gmin" (6 480) ma inną naturę: nazwa odczytana poprawnie,
tylko niejednoznaczna (Czarna w trzech powiatach, Spytkowice w dwóch, Rogowo, Adamów,
Bolesław, Biskupiec, Świętajno). Przyjmowane jest wskazanie powiatu pasujące do
DOKŁADNIE JEDNEGO kandydata — z nawiasu przy nazwie organu (`(pow. bieszczadzki)`)
albo z treści aktu (`Powiatu Dębickiego`).

Zysk **4,1 %**, precyzja przeglądu ręcznego **12 / 12**, każde trafienie poparte
jawnym nazwaniem powiatu. Reszta jest nieusuwalna tym rejestrem: wśród pozycji
nierozstrzygniętych tylko **19 %** zawiera w ogóle wyraz „powiat", a w typowej uchwale
podatkowej gminy Spytkowice powiat nie pada ani razu.

**Czego brakuje, żeby domknąć resztę:** rejestru miejscowości SIMC. Tabela
`prawo_miejscowe_budowa.miejscowosc` istnieje i jest **pusta** (0 wierszy). Sołectwa,
obręby i ulice wymienione w uchwale wskazują gminę jednoznacznie. To jedyna droga,
która tę grupę rusza — nie kolejne wzorce tekstowe.

## Wynik biegu

| miara | przed | po |
|---|---:|---:|
| kolejka `terytorium` otwarta | 90 304 | **76 993** |
| kolejka `terytorium` rozstrzygnięta | 129 004 | **142 315** |
| akty prawa miejscowego z jednostką | 89,12 % | **89,72 %** |

Przypiętych do jednostki: **9 767** (gmina 8 477, powiat 913, województwo 152,
gmina rozstrzygnięta powiatem 225). Zamkniętych rodzajem organu: **3 544**.
Razem rozstrzygniętych **13 311**.

Zawężonych i pozostawionych otwartymi — **39 188**:

| powód zawężony | pozycji |
|---|---:|
| akt dwóch organów (porozumienie, aneks) | 19 512 |
| plik niesie całą stronę dziennika z kilkoma pozycjami — wada rozcięcia stron | 7 383 |
| podejrzenie organu spoza samorządu — nazwa organu poza nagłówkiem | 6 038 |
| nazwa wskazuje kilka gmin, powiatu nie ma w treści aktu | 5 943 |
| nazwa wskazuje kilka gmin, powód sprzed biegu nie wymienia kandydatów | 312 |

Pozostałe 13 954 pozycje zostały **z powodem bez zmiany** — kotwica nie odzyskała
organu i nic pewnego o akcie nie wiadomo. Powtórzenie tego samego zdania innymi
słowami nie jest zawężeniem.

## Co z tego wynika dla następnego biegu

1. **Największa grupa otwarta to teraz akt dwóch organów (37 256).** Nie jest to wada
   wydobycia — porozumienie i aneks mają dwie strony i jedno terytorium w nich nie
   istnieje. Potrzebny jest model wielu jednostek na akt, nie lepszy rozbiór nagłówka.
2. **Strona dziennika z kilkoma pozycjami (7 383) należy do rozcinania stron**, nie do
   terytorium. Dopóki plik niesie sąsiednie akty, żadna droga po treści nie rozstrzyga,
   który fragment jest czyj.
3. **Rejestr SIMC rusza 5 943 pozycje** grupy niejednoznacznej i nic innego ich nie ruszy.

## Droga odwrotu

Zapisy addytywne. Ślad biegu v2 (`szczegoly.bieg_v2`, `powod_przed`) **nie jest
nadpisany** — sprawdzone, zachowany na wszystkich 66 453 dotkniętych wierszach.
Ten bieg dokłada własne klucze `bieg_v3`, `powod_przed_v3`, `droga_v3`, a organy
zakłada z własnym znacznikiem `bieg`. Cofnięcie w całości — dwa `UPDATE`, nic
do skasowania — stoi w `baza/naprawy/rejestr-cofniecia/COFNIECIE-terytorium-kotwica-2026-09-16.json`
i w `wspolne.dziennik_biegow` (wpis 381).

## Rejestr TERC z historią — po co i na ile

`zrodla/90-poza-baza/teryt` zawiera **wyłącznie stan bieżący** (`TERC_Urzedowy_2026-09-16`).
Historii z GUS nie dociągnięto, bo pomiar wskazał na nią **5 107 pozycji**, czyli
2,3 % kolejki, z której bieg wyszedł. Przykłady w tej grupie są prawdziwe —
`Stargard Szczeciński` przemianowany na `Stargard` w 2016 r., `Sitkówka-Nowiny`
na `Nowiny` w 2018 r., powiat `jeleniogórski` na `karkonoski` w 2021 r., gmina
`Ostrowice` zniesiona w 2019 r. — ale grupa jest teraz zawężona i osobna.
Wracać do niej warto dopiero z rejestrem historycznym w ręku, nie zgadywaniem.

**Uwaga do modelu danych:** `jednostka_terytorialna` jest ładowana z rejestru
bieżącego, więc przypięcie aktu do gminy zniesionej wymaga najpierw miejsca na taką
jednostkę w bazie. To rozstrzygnięcie poprzedza pobranie historii.

## Wynik biegu

| miara | przed | po |
|---|---:|---:|
| kolejka `terytorium` otwarta | 169 409 | **89 304** |
| kolejka `terytorium` rozstrzygnięta | 48 853 | **129 004** |
| akty prawa miejscowego z jednostką | 86,80 % | **89,12 %** |

Przypiętych do jednostki: **37 741**. Zamkniętych rodzajem organu: **42 410**.
Zawężonych i pozostawionych otwartymi: **89 304**.

## Droga odwrotu

Zapisy addytywne. Każdy dotknięty wiersz kolejki niesie w `szczegoly` klucz
`bieg_v2` oraz `powod_przed` z powodem sprzed biegu; `akt_miejscowy.bez_terytorium_powod`
zaczyna się od `v2-`. Przy powtórzeniu biegu `powod_przed` nie jest nadpisywany —
zachowuje powód pierwotny. Cofnięcie w całości opisuje nagłówek
`terytorium_domkniecie_kolejki.py`: dwa `UPDATE` po znaczniku, nic do skasowania.
