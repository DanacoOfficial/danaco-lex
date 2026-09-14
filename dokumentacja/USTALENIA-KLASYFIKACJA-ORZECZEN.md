---
name: USTALENIA-KLASYFIKACJA-ORZECZEN
description: Pomiar możliwości przypisania gałęzi prawa orzeczeniom z kodu repertorium w sygnaturze
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: ustalenia z pomiaru
---

# Przypisanie gałęzi prawa orzeczeniom — pomiar

Pomiar na **wszystkich 3 181 383 orzeczeniach** migawki bazy zastanej, odczyt przez
indeks sygnatur, bez wczytywania treści.

## Wynik rozstrzygający

**Kod repertorium udaje się odczytać z sygnatury dla 98 % orzeczeń.**

| | Orzeczeń | Udział |
|---|---:|---:|
| kod repertorium rozpoznany | 3 113 117 | **98 %** |
| brak rozpoznanego kodu | 68 266 | 2 % |
| różnych kodów | 603 | |

To zmienia obraz całkowicie. Baza zastana ma gałąź prawa przy **34 %** orzeczeń, a
sygnatura — nadawana przez sąd, nie przez nas — niesie ją przy **98 %**. Pusta kolumna
`dziedzina` nie była brakiem danych, tylko brakiem ich odczytania.

## Co niesie kod

Kod repertorium rozstrzyga jednocześnie trzy rzeczy: rodzaj sprawy, szczebel organu
i — dla sądów administracyjnych — miasto siedziby.

| Kod | Orzeczeń | Organ (udział) | Co znaczy |
|---|---:|---|---|
| `SA/Wa` | 449 274 | WSA 99 % | sądowoadministracyjny, Warszawa |
| `SA/Gl` | 147 191 | WSA 99 % | sądowoadministracyjny, Gliwice |
| `SA/Kr` | 127 488 | WSA 99 % | sądowoadministracyjny, Kraków |
| `SA/Wr` | 126 968 | WSA 98 % | sądowoadministracyjny, Wrocław |
| `SA/Po` | 121 694 | WSA 99 % | sądowoadministracyjny, Poznań |
| `OSK` | 111 904 | NSA 99 % | skarga kasacyjna, ogólnoadministracyjna |
| `FSK` | 110 603 | NSA 99 % | skarga kasacyjna, finansowa |
| `C` | 103 345 | powszechny 47 % | cywilny, pierwsza instancja |
| `GSK` | 84 342 | NSA 99 % | skarga kasacyjna, gospodarcza |
| `Ca` | 58 590 | SO 87 % | cywilny odwoławczy |
| `U` | 54 585 | powszechny 61 % | ubezpieczeń społecznych |
| `OZ` | 54 021 | NSA 99 % | zażalenie ogólnoadministracyjne |
| `CSK` | 53 199 | SN 99 % | kasacja cywilna |
| `K` | 41 618 | powszechny 47 % | karny |
| `SAB/Wa` | 41 308 | WSA 99 % | bezczynność organu, Warszawa |
| `ACa` | 40 617 | SA 90 % | cywilny apelacyjny |
| `KK` | 33 394 | SN 99 % | kasacja karna |
| `Ka` | 32 735 | SO 90 % | karny odwoławczy |
| `FZ` | 31 547 | NSA 98 % | zażalenie finansowe |
| `AUa` | 23 141 | SA 88 % | ubezpieczeń apelacyjny |
| `KIO` | 18 297 | KIO 99 % | zamówienia publiczne |

## Ustalenie uboczne — 105 tysięcy pozycji to nie orzeczenia

Kody `IPPB`, `IBPP`, `ILPB`, `IPPP`, `ILPP` mają organ `interpretacja` w **100 %**
przypadków. To **interpretacje podatkowe Dyrektora Krajowej Informacji Skarbowej**, nie
orzeczenia sądowe. W bazie zastanej leżą w jednej tabeli z wyrokami.

Same te pięć kodów daje **92 898 pozycji**, a cały zbiór interpretacji liczy 198 254.
W nowej bazie to musi być **osobny zbiór** — interpretacja nie jest orzeczeniem i nie
powinna wychodzić w wynikach obok wyroku sądu.

## Droga przypisania dla orzeczeń

1. **Kod repertorium z sygnatury** — pokrycie 98 %, pewność wysoka, koszt zerowy.
2. **Wydział sądu i jego właściwość rzeczowa** — dla orzeczeń sądów powszechnych,
   gdzie kod bywa wieloznaczny (`C` to zarówno sąd rejonowy, jak i okręgowy);
   rozstrzyga wydział z bazy instytucji, gdzie jest 2 191 wydziałów ze słownikiem
   26 właściwości rzeczowych.
3. **Powołane przepisy** — 17,4 mln powiązań orzeczenie–przepis; gałąź powołanego
   kodeksu wskazuje gałąź sprawy. Droga kontrolna, nie podstawowa.
4. Pozostałe 2 % — kolejka ręczna z zapisanym powodem.

## Czego pomiar nie rozstrzyga

Kod mówi, **jakiego rodzaju jest sprawa**, nie **czego dotyczy merytorycznie**. `II Ca`
to sprawa cywilna odwoławcza — ale czy o zachowek, czy o eksmisję, tego sygnatura nie
powie. Podział drugiego poziomu, na dziedziny wewnątrz gałęzi, wymaga treści i to jest
zadanie dla warstwy etykiet tematycznych, nie dla reguł.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
