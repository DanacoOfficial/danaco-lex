---
name: ROZCIECIE-STRON-DZIENNIKA
description: Rozbiór stron Dziennika Ustaw i Monitora Polskiego na pozycje — znacznik wydawcy jako jedyne źródło granicy, zmierzony zasięg i co zostaje
product: Danaco LEX
version: 1.0.0
date: 17.09.2026
mark: opracowanie wykonawcze
---

# Rozcięcie stron dziennika na pozycje

Pod 25 885 aktami centralnymi leżał tekst całej strony dziennika, a nie treść
pozycji — wada `tekst-strony-dziennika-nie-aktu` nazwana biegiem
`zrodlo-plik-i-wady-skladu-2026-09-16` i opisana w
`ROZJAZD-SKLAD-BAZA-20260916.md`, rozdział 3. Ten dokument opisuje bieg
`rozciecie-stron-dziennika-2026-09-17`, który rozciął z nich **4 387 aktów**
w **2 786 grupach**.

Pięć wcześniej sprawdzonych dróg odczytania granicy pozycji opisuje
`SEGMENTACJA-AKTOW-CENTRALNYCH.md`. Wszystkie odczytywały granicę z tego samego
zanieczyszczonego skanu i wszystkie odpadły pomiarem: numeracja jednostek
(0,42–0,75), tekst pozycji sąsiedniej (0,54), własny tytuł aktu (0,36), ponowny
OCR z cięciem łamów (1 akt na 24), kształt znacznika (264 akty).

## Reguła: dwa elementy składu wydawcy muszą powiedzieć to samo

Granicę bierzemy wyłącznie z tego, co wydawca **wydrukował**:

| Element | Co mówi |
|---|---|
| pagina strony — `Monitor Polski Nr 64 — 2606 — Poz. 558, 559 i 560` | które pozycje stoją na tej stronie i w jakiej kolejności |
| samodzielny numer pozycji w osobnym wierszu — `228` przed `OBWIESZCZENIE MINISTRA GOSPODARKI` | w którym miejscu strony pozycja się zaczyna |

Żaden z nich sam nie wystarcza: pagina nie mówi, gdzie na stronie przebiega
granica, a goły numer w wierszu wygląda tak samo jak pozycja wyliczenia w treści.
Cięcie wchodzi **tylko wtedy, gdy oba mówią to samo** — kolejność nagłówków
znalezionych na stronie zgadza się co do joty z wykazem z paginy, z pozycją
przeniesioną z poprzedniej strony na pierwszym miejscu.

Podział pokrywa cały plik bez reszty: suma długości części równa się długości
strony. To nie jest próbka, tylko sprawdzian na każdym rozciętym pliku.

### Czego nie wolno zapisać

Pozycja **przeniesiona** z poprzedniej strony (brak własnego nagłówka w pliku)
i pozycja **ostatnia** w pliku (biegnie dalej na stronę, której plik nie
obejmuje) są urwane — ich części nie zapisujemy. Warunek zdejmuje między innymi
te przypadki, w których część otwierająca plik niesie spis treści numeru albo
ogon pozycji poprzedniej.

### Warstwa dokładana: pagina wymienia pozycję, której nagłówek zżarł OCR

Gdy nagłówki są **podciągiem** wykazu z paginy, pozycja bez nagłówka zostaje
zlana z poprzedniczką. Zapisujemy wtedy wyłącznie te pozycje, których początek
i koniec są dowiedzione nagłówkiem własnym i nagłówkiem następniczki z paginy —
reszta byłaby zanieczyszczona tekstem pozycji, której nagłówka nie widać.

## Zmierzony kształt znacznika

Losowa próbka 400 grup z całości wykazu (ziarno `20260916`, nie początek
porządku identyfikatorów):

| Znaczniki `Poz.` w pliku | Grup |
|---|---:|
| dla wszystkich członków grupy | 224 |
| dla części członków | 49 |
| są, ale żaden nie dotyczy członka grupy | 14 |
| brak znacznika `Poz.` w ogóle | 113 |

Warianty zapisu w kolejności częstości: `Poz. N.`, `Poz. N, N`, `Poz. N`,
`Poz. N i N`, `Poz. N, N, N`. Poza tym warianty przekręcone przez OCR — `Poi.`,
`PO,z.`, `Póz.`, `poz.` w paginie bocznej — oraz zapis zakresem
`Nr A-93/poz. 1169 - 1174`. Wysuw strony (`\f`) stoi w 276 z 400 plików
i daje granicę strony wprost; w pozostałych granicą jest sam wiersz paginy.

## Zysk każdej warstwy — mierzony osobno

| Warstwa | Aktów | Przyrost |
|---|---:|---:|
| pagina i nagłówek zgodne | 2 979 | — |
| pagina wymienia pozycję bez nagłówka | +1 408 | +47,3 % |
| warianty OCR znacznika `Poz.` (`Poi.`, `PO,z.`, `Póz.`) | +18 | **+0,41 %** |

**Warstwa wariantów OCR nie weszła.** Przyrost 0,41 % przy rozszerzeniu
wyrażenia o kształty, które łapią też słowa z treści, jest złą wymianą.

## Precyzja — na materiale, który zmiana rusza

Miarą niezależną od cięcia jest `akty.akt.tytul` — tytuł od wydawcy, nie z naszego
skanu. Akt jest policzony jako poprawny, gdy jego własny tytuł stoi w jego części
i nie stoi w żadnej innej. Pary aktów o tym samym brzmieniu tytułu
(`Postanowienie … w sprawie odwołania Ambasadora`) są z pomiaru wyłączone, bo
klucz ich nie rozróżnia.

| | Aktów |
|---|---:|
| poprawne | 2 111 |
| tytuł własny stoi też u sąsiada (cytat albo spis treści) | 10 |
| **precyzja ostrożna** | **0,9953** |
| przypadków, w których tytuł stoi **wyłącznie** u sąsiada | **0** |

Rozbicie na warstwy: warstwa podstawowa 1 516 poprawnych i 7 współwystąpień
(0,9954), warstwa dokładana 595 poprawnych i 3 współwystąpienia (0,9950).

Miara ostrożna liczy każde współwystąpienie tytułu jako błąd. Ani jeden akt nie
dostał cudzej treści zamiast własnej: wszystkie dziesięć przypadków ma własny
tytuł we własnej części.

**Międzywojenny Monitor Polski został wyłączony pomiarem.** Precyzja na nim
wynosi **0,9196** wobec 0,9954 na reszcie — pierwsza strona numeru niesie
winietę gazety i spis treści całego numeru, które wpadają do pozycji
otwierającej plik. Próg 1946 jest granicą zmierzoną, nie przyjętą z góry.

## Sprawdziany po biegu

Trzy, każdy na całości rozciętego materiału, nie na próbce:

| Sprawdzian | Wynik |
|---|---|
| suma długości części równa długości strony | 4 387 z 4 387 |
| część zaczyna się od znacznika własnej pozycji | 4 387 z 4 387, zero bez znacznika |
| akt rozcięty przestaje być bajtowo identyczny z sąsiadem z grupy | 4 387 z 4 387, zero pozostałych |
| tekst w `akty.akt_tekst` zgodny bajtowo z plikiem składu | 4 387 z 4 387, zero rozjazdów |

## Co zostaje i dlaczego

**21 499 aktów** zachowuje znacznik `tekst-strony-dziennika-nie-aktu`. Powód
zawężony, wykaz w `kontrola/sklad-strony-dziennika-pozostaje-20260917.tsv`:

| Powód | Aktów |
|---|---:|
| brak znacznika `Poz.` w tekście — granicy nie podaje wydawca | 9 585 |
| nagłówki numerów nie zgadzają się z wykazem z paginy | 6 983 |
| międzywojenny Monitor Polski — precyzja 0,9196 | 2 361 |
| strona bez paginy — nie wiadomo, które pozycje na niej stoją | 1 811 |
| pozycja urwana na krawędzi pliku (przeniesiona albo ostatnia) | 580 |
| żadna pozycja pliku nie ma dowiedzionego początku i końca | 168 |
| ten sam numer stoi w pliku dwa razy jako nagłówek | 11 |

Dwie pierwsze pozycje to trzy czwarte reszty i obie mówią to samo: **na tym
skanie granicy pozycji nie widać**. Nie ma jej po czym odczytać ani u wydawcy
(rejestr ELI nie ma dla tych aktów innej postaci — pomiar w
`SEGMENTACJA-AKTOW-CENTRALNYCH.md`), ani w samym tekście.

## Co zapisano, jak cofnąć

Bieg `rozciecie-stron-dziennika-2026-09-17`, skrypt
`baza/naprawy/32_rozciecie_stron_dziennika.py`, reguła cięcia w module
`baza/naprawy/rozbior_stron_dziennika.py`. Zapisy addytywne, partie po 250
w osobnych transakcjach, bieg wznawialny po rejestrze. Plik składu przepisywany
dopiero po domknięciu transakcji — przy wycofaniu partii skład zostaje nietknięty,
a nie wyprzedza bazy.

| Co | Ile |
|---|---:|
| plików składu przepisanych | 4 387 |
| wierszy `akty.akt_tekst` przepisanych z pliku | 4 387 |
| znaczników `tekst-strony-dziennika-nie-aktu` zdjętych | 4 387 |
| kopii poprzedniego brzmienia w `baza/robocze/rozciecie-stron-dziennika-2026-09-17` | 4 387 |

Rejestr cofnięcia: `naprawy.sklad_strony_przed_20260917` — dla każdego aktu
ścieżka pliku, ścieżka kopii, md5 i długość przed i po, warstwa.

Cofnięcie: przywrócić pliki z `kopia` na `plik` wedle rejestru, przepisać z nich
`akty.akt_tekst`, a znacznik wady dopisać z powrotem:

```sql
UPDATE akty.akt a SET wady = array_append(a.wady, 'tekst-strony-dziennika-nie-aktu')
  FROM naprawy.sklad_strony_przed_20260917 r
 WHERE r.akt_id = a.id AND r.bieg = 'rozciecie-stron-dziennika-2026-09-17';
```

W `zrodla/01-akty-prawne` nic nie skasowano i nic nie zmieniono — bieg rusza
wyłącznie skład kanoniczny w `zrodla/00-tekst-jednolity`.

## Co przekazać dalej

- **4 387 aktów wraca do wyszukiwania, wektorów i tezowania.** Pod nimi leży
  już ich własna treść. Pozostałe 21 499 nadal trzeba pomijać.
- Nazwy plików się nie zmieniły — oznaczenie publikacyjne wydawcy zostaje.
- Bieg nie wchodził w `akty.jednostka`. Akty rozcięte są teraz **nowym materiałem
  dla toru tekstowego segmentacji**: odrzut `pierwszy-znacznik-nie-jest-1` brał
  się właśnie z cudzego ogona na skanie, a te 4 387 aktów cudzego ogona już nie
  niosą.
