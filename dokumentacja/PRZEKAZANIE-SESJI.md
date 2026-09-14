---
name: PRZEKAZANIE-SESJI
description: Stan prac nad bazą Danaco LEX na koniec sesji z 14.09.2026 i co robić dalej
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: przekazanie
---

# Przekazanie — stan na 14.09.2026

## Co jest zrobione

**Materiał źródłowy: 447 581 plików, 51,4 GB** w `zrodla/`, w każdym katalogu `METRYKA.md`
liczona ze stanu dysku. Migawka bazy zastanej (106 GiB) odłożona do `stara-baza/`.

**Wykazy zbiorcze** w `zrodla/wyciag/`:

| Wykaz | Zawartość |
|---|---|
| `akty-wykaz.jsonl` | **155 039 aktów** po scaleniu 164 434 pozycji rejestru; **35 302 z tekstem bieżącym** |
| `orzeczenia-wykaz.jsonl` | 3 027 565 pozycji, **2 726 832 po odjęciu duplikatów** |
| `interpretacje-podatkowe-wykaz.jsonl` | 198 254 pozycje wydzielone — to nie są orzeczenia |

**Produkty pięciu gałęzi naprawczych** w `zrodla/wyciag/naprawa/`: wersje aktów
(222 774 w 155 039 łańcuchach), daty przepisów (155 344 zmiany dla 287 aktów),
treść aktów, orzecznictwo powszechne i wyższe, piśmiennictwo, tezy zebrane.

## Ustalenia, które zmieniają budowę

1. **Stara baza stała na tekście ogłoszonym, nie ujednoliconym.** HTML z ELI to brzmienie
   z dnia ogłoszenia. Kodeks cywilny figurował z tekstem z 1964 r. jako obowiązującym.
   Nowa baza stoi na `U` i `T`.
2. **Wada dat jest zlokalizowana w jednej partii.** `archiwum-danaco` — 800 237 pozycji,
   35,3 % dat sprzecznych z treścią. Cała reszta materiału: 4,23 %. Mechanizm: stary
   parser brał datę orzeczenia **cytowanego w sentencji**, nie własną.
3. **78 % „tez" bazy zastanej to fragmenty uzasadnienia** — 747 362 z 950 371. Rzeczywistych
   tez jest 203 007. To wyjaśnia, dlaczego publiczne kanały tłumaczą tylko ~45 tys.
4. **Bramka pokrycia cytatem sama wyprodukowała tę wadę** i została zdjęta (decyzja 27).
   Z 33 840 odrzuconych tez 33 354 były prawdziwymi tezami.
5. **Klasyfikacja jest rozwiązana.** Kod repertorium z sygnatury daje gałąź prawa dla
   98 % orzeczeń; przypisano 97 %. Baza zastana miała 34 %.
6. **Brzmień przepisów „na dzień" nie ma w żadnym źródle urzędowym.** Rozwiązaniem jest
   odtwarzanie przez nakładanie nowelizacji, sprawdzane trafieniem w kotwicę.
7. **Teksty ujednolicone nie niosą aparatu historycznego** — 69 % plików `U` nie ma żadnego
   odnośnika nowelizacyjnego. Moja hipoteza była błędna, pomiar ją obalił.

## Co pracuje w chwili przekazania

| Bieg | Stan | Dziennik |
|---|---|---|
| Uzasadnienia SA, SO, SR | ponad 207 tys., ~54 dok/s, wznawialny po miesiącu | `portal-tresc.log` |
| Kolejka tez do przeglądu | liczy 1,1 mln tez | `kolejka-tez.log` |
| Kontrole dwóch gałęzi | `akty-tresc`, `orz-wyzsze` | przepływ `wf_580704b7-4a0` |

Zatrzymane świadomie: SN (limiter `sn.pl` w trybie karnym po przekroczeniu progu),
TSUE (wyczerpane — 12 952 to wszystko, co po polsku istnieje), skany typu `O`
(decyzja Operatora).

## Co robić dalej

1. **Wznowić SN** — 27 miesięcy, ~44 tys. orzeczeń. Jeden proces, `SN_SZCZEGOLY=0`,
   odstęp między żądaniami zamiast wysokiej równoległości. Limiter kubełkowy znosi
   równe tempo, karze serie.
2. **Rozstrzygnąć słownik gałęzi prawa** — blokuje cztery etapy projektu architektury.
3. **Naprawić partię `archiwum-danaco`** — 800 tys. pozycji z datami z cudzego pisma.
4. **Zbudować parser nowelizacji** dla 1 793 aktów bez tekstu jednolitego mimo zmian.
5. **Uruchomić weryfikatora projektu architektury** — dokument gotowy, sprawdzenia brak.

## Dokumenty, od których zacząć

`DECYZJE-OPERATORA.md` — 27 rozstrzygnięć z uzasadnieniem i zastrzeżeniami.
`PROJEKT-ARCHITEKTURY-BAZY.md` — PostgreSQL 18, pięć schematów, pomiary na żywym silniku.
`STAN-ZEBRANEGO-MATERIALU.md`, `WYNIKI-SEGREGACJI.md` — co zebrano i co z tego powstało.
`ZRODLA-*.md` — cztery badania kanałów pozyskania.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
