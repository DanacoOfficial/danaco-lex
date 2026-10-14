# Akt dwóch organów — model wielu jednostek na akt

Ustalone: 2026-09-16. Biegi `terytorium-akt-dwustronny-2026-09-16`, `terytorium-simc-2026-09-16`.
Kod: `baza/czyszczenie/terytorium_strony_aktu.py`, `baza/czyszczenie/terytorium_akt_dwustronny.py`,
`baza/czyszczenie/terytorium_simc_rejestr.py`.
Sprawdziany: `baza/czyszczenie/test_terytorium_strony_aktu.py`.

## Czym jest ta grupa

37 256 pozycji, największa grupa otwarta. Porozumienia i aneksy między jednostkami
samorządu. Poprzedni bieg postawił wniosek: potrzebny model wielu jednostek na akt,
nie lepszy rozbiór nagłówka. Pomiar ten wniosek potwierdził i doprecyzował.

Kształt na próbce losowej 600 pozycji z całości:

| liczba jednostek odczytanych z aktu | pozycji |
|---|---:|
| dwie | 361 |
| trzy | 9 |
| cztery i więcej | 7 |
| jedna | 148 |
| żadna | 75 |

Poziomy stron: gmina 673, powiat 226, województwo 51. Strony nie zawsze są jednostkami
samorządu — 14,8 % aktów wiąże jednostkę z organem bez własnego terytorium (wojewoda,
związek międzygminny, nadleśnictwo, komenda policji, urząd pracy). To rozstrzygnięcie,
nie odrzucenie.

**Ról nie da się odczytać z komparycji.** Strony nazywają się w akcie „Powierzającym"
i „Przejmującym", „Liderem" i „Partnerem", „Organizatorem" i „Gminą" — nazwy umowne,
nadawane w treści, nie wynikające z podziału terytorialnego. Wszystkie strony zapisane
są więc z rolą `strona`; rola rzeczywista wymaga czytania przedmiotu aktu, nie komparycji.

## Schemat: `akt_miejscowosc` się nie nadaje

`prawo_miejscowe_budowa.akt_miejscowosc` wiąże akt z **miejscowością** rejestru SIMC
(klucz obcy do `miejscowosc.sym`), a nie z jednostką podziału terytorialnego. Do wielu
gmin i powiatów na akcie nie nadaje się wcale.

Założona została nowa tabela `prawo_miejscowe_budowa.akt_jednostka`
(`akt_id`, `teryt`, `poziom`, `rola`, `zrodlo`, `bieg`). Tabela jest nowa i pusta,
więc jej założenie niczego nie przepisuje i niczego nie blokuje; indeksy powstały razem
z nią, na zbiorze pustym. `akt_miejscowy.jednostka_teryt` zostaje nietknięta — akt
dwustronny nie ma jednej jednostki i wpisanie tam którejkolwiek byłoby półprawdą.

## Skąd brane są strony

Z komparycji: fragmentu od słowa wiążącego („zawarte **pomiędzy** X **a** Y") do części
normatywnej. Komparycja dzielona jest na bloki stron, a każdy blok ucinany przed danymi
reprezentanta (`reprezentowaną przez`, `w imieniu którego`, `przy kontrasygnacie`, NIP).
Bez tego cięcia nazwisko reprezentanta trafia na miejsce nazwy jednostki
(`Gminą Krzeszowice-Wacława Gregorczyka`).

Rozstrzyga rejestr, nie słownik własny:

* **nadmiar obcina rejestr** — brana jest najdłuższa postać nazwy, którą rejestr zna,
  od pełnej ku krótszej, po wyrazach i po członach łącznika;
* **postać wzmianki wskazuje rodzaj gminy** — `Miastem Rypin` to gmina miejska (1),
  `Gminą Rypin` wiejska (2), `Gminą i Miastem Szadek` miejsko-wiejska (3). To dwie różne
  jednostki o tej samej nazwie i bez tego rozróżnienia jedna z nich ginie;
* **strona bywa spoza województwa publikatora** — po nietrafieniu w województwie
  publikatora szukane jest trafienie jednoznaczne w całym kraju, ale już bez skracania
  nazwy: skrót trafia w obcą jednostkę zbyt łatwo (`Bielska-Białej` → `Bielsk`).

Trzy postacie materiału zostały wyłączone, bo nie są aktem dwustronnym: plik z kilkoma
pozycjami dziennika (cudza działka — bieg rozcinania stron), tekst bez komparycji oraz
wyraz „pomiędzy" w sprawozdaniu budżetowym, przy którym nie stoi słowo o zawarciu.

## Zysk i precyzja

Na próbce losowej 600 pozycji:

| wynik odczytu | udział |
|---|---:|
| wszystkie strony rozstrzygnięte, co najmniej dwie jednostki | 61,8 % |
| jedna jednostka i strona bez własnego terytorium | 14,8 % |
| rozpoznana tylko jedna strona | 6,3 % |
| część stron nierozstrzygnięta | 4,5 % |
| brak komparycji | 10,3 % |

Precyzja liczona na materiale, który zmiana dokłada — przegląd ręczny 22 aktów
zamkniętych tą drogą, każdy porównany z komparycją: **22 / 22 poprawne**, łącznie
z aktami wiążącymi gminę miejską i wiejską o tej samej nazwie (Rypin, Tomaszów Lubelski).

## Wynik biegu

| miara | przed | po |
|---|---:|---:|
| kolejka `terytorium` otwarta | 76 993 | **48 277** |
| kolejka `terytorium` rozstrzygnięta | 142 315 | **171 031** |

Grupa „akt dwóch organów" — 37 256 pozycji:

| rozstrzygnięcie | pozycji |
|---|---:|
| zamknięte, wszystkie strony przypięte | **27 847** |
| otwarte: rozpoznana tylko jedna strona | 3 682 |
| otwarte: brak komparycji wymieniającej strony | 2 507 |
| otwarte: część stron nierozstrzygnięta | 1 706 |
| otwarte: plik niesie całą stronę dziennika | 1 514 |

Powiązań w `akt_jednostka`: **52 325** na 27 847 aktów — gmina 36 470, powiat 13 065,
województwo 2 790.

**Pozycja połowiczna zostaje otwarta.** Akt, w którym jedna strona przypięła się do
rejestru, a druga nie, nie jest zamykany — przypisanie połowiczne wygląda na kompletne
i jest gorsze niż żadne. Powód takiej pozycji mówi wprost, ile stron przypięto.

---

# Rejestr SIMC — gmina niejednoznaczna rozstrzygnięta treścią aktu

Rejestr SIMC leżał już w `zrodla_biblioteka/poza-baza/teryt` razem z TERC-em; pobierać nie było
czego. Tabela `prawo_miejscowe_budowa.miejscowosc` była pusta — teraz ma **101 242**
miejscowości. Rejestr rozróżnia w gminie miejsko-wiejskiej część miejską (4) i wiejską (5),
a tabela jednostek zna samą gminę (3); miejscowość idzie wtedy do gminy.

Reguła rozstrzygania: liczy się wyłącznie miejscowość **rozróżniająca** — należąca do
dokładnie jednej gminy z kandydatów i o nazwie innej niż sama nazwa gminy. Miejscowość
o nazwie gminy nie rozstrzyga niczego, bo tę nazwę niesie już nagłówek aktu; jej użycie
podnosiło pozorny zysk z 22 % do 33 % i było rozumowaniem w kółko.

Wymagane są **dwie** różne miejscowości rozróżniające wskazujące tę samą gminę. Pomiar
progu przeglądem ręcznym:

| próg | zysk na próbce 400 | precyzja przeglądu ręcznego |
|---|---:|---|
| jedna miejscowość | 20,8 % | 13 / 14 — `Źródła finansowania` wzięte za miejscowość Źródła |
| dwie miejscowości | 14,2 % | **12 / 12** |
| trzy miejscowości | 10,8 % | — |

Przyjęto próg dwóch. Zysk zmierzony przed wdrożeniem, nie po.

| miara | wynik |
|---|---:|
| pozycji w grupie | 5 943 |
| rozstrzygniętych gminą | **869** (14,6 %) |
| otwartych z zawężonym powodem | 5 074 |
| powiązań `akt_miejscowosc` | 7 753 |

Pozycje otwarte mają powód zawężony do tego, co ustalono: w treści aktu **nie ma dwóch
miejscowości rejestru SIMC rozróżniających kandydatów**. To nie jest to samo zdanie co
przedtem — przedtem brakowało rejestru, teraz rejestr jest, a materiału w akcie nie ma.

## Droga odwrotu

Zapisy addytywne. Ślady biegów v2 i v3 (`bieg_v2`, `powod_przed`, `bieg_v3`,
`powod_przed_v3`, `droga_v3`) nie są nadpisane. Te biegi dokładają własne klucze
`bieg_v4` i `bieg_v5` wraz z powodem sprzed biegu. Cofnięcie w całości opisują
`baza/naprawy/rejestr-cofniecia/COFNIECIE-terytorium-akt-dwustronny-2026-09-16.json`
i `COFNIECIE-terytorium-simc-2026-09-16.json`; wpisy w `wspolne.dziennik_biegow`.

## Co z tego wynika dla następnego biegu

1. **Największa grupa otwarta to znów wydobycie nagłówka** (8 932 + 6 038 + 4 445 + 577).
   Terytorium nie ma tu już czego poprawiać — rozstrzyga rozbiór tekstu.
2. **Strona dziennika z kilkoma pozycjami urosła do 8 897** o akty dwustronne w takich
   plikach. To działka biegu rozcinania stron.
3. **Grupa „jedna strona rozpoznana" (3 682)** to jedyna reszta aktów dwustronnych warta
   pracy: druga strona jest w akcie, ale zapisana postacią, której komparycja nie niesie
   (organ zamiast jednostki, nazwa w załączniku). Miara istnieje — przegląd ręczny.

---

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

`zrodla_biblioteka/poza-baza/teryt` zawiera **wyłącznie stan bieżący** (`TERC_Urzedowy_2026-09-16`).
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
