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
