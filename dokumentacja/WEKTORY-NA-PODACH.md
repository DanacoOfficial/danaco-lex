---
name: WEKTORY-NA-PODACH
description: Wektory lex_przepisy_v2 policzone na dziesięciu podach RunPod — droga, pomiar zgodności, koszt
product: Danaco LEX
version: 1.0.0
date: 17.09.2026
mark: bieg wykonany
---

# Wektory przepisów policzone na kartach, nie na procesorze

## Dlaczego

Bieg na procesorze szedł **3,3 tys. punktów na godzinę** przy maszynie zajętej
pobieraniem mazowieckiego i budową indeksów. Brakowało 40 861 punktów — doba
z okładem. Karta robi to w kilkanaście sekund na część.

## Co pojechało w świat, a co zostało

Na poda idzie **sama etykieta** i numer DanacoLex:
`art. 40 · ustawa o kosztach sądowych w sprawach cywilnych · Opłata od wniosku…`
— to, co i tak stoi w wyniku wyszukiwania. Ładunek punktu (adres, ELI, skrót,
oznaczenie) i treść przepisu **zostają na serwerze**; wektor łączy się z ładunkiem
po numerze dopiero przy wczytaniu. Pod nie dostaje dostępu do bazy ani do składu.

## Droga

| krok | program |
|---|---|
| eksport etykiet i ładunków, podział na 10 części | `baza/wektory/runpod/eksport_etykiet_v2.py` |
| liczenie na karcie (uruchamiane na podzie) | `baza/wektory/runpod/pod_licz_wektory.py` |
| sterowanie podami: założenie, bieg, odbiór, usunięcie | `baza/wektory/runpod/orkestracja_wektorow.py` |
| złożenie wektora z ładunkiem i zapis do Qdranta | `baza/wektory/runpod/wczytaj_wektory.py` |

Wzorzec sterowania wzięty z biegu tez (`katalogowanie/autotezy/bieg-qwen35`),
który tę drogę już przeszedł — ten sam klucz API, ten sam klucz SSH, to samo
usuwanie poda dopiero po odebraniu wyniku.

## Dwie pułapki obrazu RunPoda

1. **`pip` odmawia** — obraz ma środowisko „externally managed"; bez
   `--break-system-packages` instalacja `transformers` kończy się błędem, a bieg
   wywraca się na `ModuleNotFoundError`.
2. **Dwa interpretery** — `python3` z powłoki logowania to nie ten sam Python,
   w którym siedzi torch. Polecenie startu ustala interpreter raz
   (`P=$(command -v python || command -v python3)`) i używa go do instalacji i do biegu.

## Zgodność wektorów — sprawdzona, nie założona

Pod liczy BGE-M3 w fp16 na karcie, serwer — ONNX na procesorze. Żeby wektory
leżały w jednej przestrzeni, pod ma **to samo okno 128 znaczników, to samo
pobranie stanu CLS i tę samą normalizację L2**. Sprawdzian: pięć etykiet z części
`00` policzonych obiema drogami i porównanych iloczynem skalarnym:

| iloczyn skalarny | etykieta |
|---:|---|
| 1,0003 | `§ 3 · nadania osobowości prawnej instytucji Kościoła Katolickiego…` |
| 1,0001 | `§ 2 · postanowienie o nadaniu odznaczeń…` |
| 0,9999 | `art. 1 · zmiany Regulaminu Sejmu…` |
| 0,9999 | `§ 1 · ustalenia wzoru, próby, masy i wielkości emisji monety…` |
| 1,0001 | `§ 3 · uczczenia 60 rocznicy powstania Batalionów Chłopskich…` |

Odchylenie rzędu 1e-4 to fp16 na karcie. **Ta sama przestrzeń.**

## Wynik

| | |
|---|---:|
| podów | 10 (L40S, A100 80 GB, RTX 4090) |
| czas całości — od założenia do usunięcia ostatniego | **13,9 min** |
| tempo liczenia na karcie | ok. 181 etykiet/s na pod |
| punktów dołożonych | **40 861** |
| punktów w kolekcji | 179 712 → **220 573** |
| koszt | **1,62 USD** (saldo 44,71 → 43,09) |
| podów po biegu | **0** — każdy usunięty po odebraniu wyniku |

Dla porównania: ta sama praca na procesorze tej maszyny to ok. 12 godzin.
