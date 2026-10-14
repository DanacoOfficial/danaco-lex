---
name: ADRES-POZYCJI-PRZED-1950
description: Dlaczego adres (rok, pozycja) nie identyfikuje aktu w rocznikach sprzed 1950 i co z tego wynika
product: Danaco LEX
version: 1.0.0
date: 16.09.2026
mark: obowiązujący
---

# Adres pozycji w rocznikach sprzed 1950

## Ustalenie

**Para (rok, pozycja) nie identyfikuje aktu w starych rocznikach Monitora Polskiego.**
Do roku 1950 pozycję numerowano **w obrębie numeru dziennika**, nie w obrębie rocznika.
M.P. z 1946 r. ma więc poz. 90 w numerze 47 i osobną poz. 90 w numerze 51 — dwa różne
akty pod tym samym adresem rocznikowym.

Zmierzone w bazie: **10 adresów (rok, pozycja) wskazuje więcej niż jeden akt**,
najliczniejszy — M.P. 1946 poz. 90 — wskazuje trzy.

## Skąd to wiadomo

Rejestr ELI rozwiązuje ten problem identyfikatorem siedmiocyfrowym, w którym numer
dziennika i pozycja są sklejone: `MP/1946/0470090` to numer 47, pozycja 90.
Skład nazywa pliki tym właśnie identyfikatorem (`MP_1946_0470090.txt`), bo
**nazwa pliku ma być oznaczeniem publikacyjnym wydawcy**.

Baza natomiast trzyma `rok` i `pozycja` jako osobne liczby i zapisuje tam 1946 i 90 —
czyli gubi numer dziennika, który jest częścią adresu.

## Skutek praktyczny

Każde zestawienie składu z bazą po parze (rok, pozycja) **daje fałszywy obraz**:
dwanaście plików wygląda na pozbawione wiersza w bazie, a trzynaście wierszy bazy
na pozbawione pliku, choć materiał jest po obu stronach. Zestawienie po pełnym
identyfikatorze ELI pokazuje stan prawdziwy.

Pomiar po ELI na 16.09.2026, godz. 22:45:

| | |
|---|---:|
| akty w bazie | 164 434 |
| pliki w składzie | 164 308 |
| w bazie bez pliku | 138 |
| plik bez wiersza w bazie | 12 |

Z tych 138: **130 to akty, których wydawca nie ma w postaci tekstowej**
(`brak-w-eli`), 14 to skany czekające na OCR, 4 niewczytane, 1 ma samo brzmienie
ogłaszane.

Z tych 12: dwa to akty ogłoszone 16.09.2026 (Dz.U. 2026 poz. 1206 i 1208), które
dopiero czekają na wczytanie; dziesięć to właśnie stare pozycje M.P.

## Reguła

**Identyfikatorem aktu centralnego jest ELI wydawcy, nie para (rok, pozycja).**
Każde narzędzie zestawiające skład z bazą ma porównywać ELI. Zestawienie po
(rok, pozycja) wolno stosować wyłącznie dla roczników od 1950 w górę i trzeba to
wtedy powiedzieć wprost.

Rozważenia wymaga, czy `akty.akt` nie powinno trzymać numeru dziennika osobnym
polem — dziś ta część adresu istnieje wyłącznie w polu `eli` i w nazwie pliku.

## Powiązane

- `dokumentacja/REPOZYTORIUM-PRAWA.md` — zasady nazewnictwa w składzie
- rozjazd składu z bazą dla aktów centralnych — zmierzony i naprawiony 16.09.2026;
  opisy skasowano 18.09 jako tematy zamknięte, rejestr cofnięcia został w schemacie `naprawy`
