# Postęp sesji (tryb ciągły) — 14.09.2026 wieczór

Notatka robocza dla raportu końcowego. Wszystkie pliki korekt są OBOK wykazów, nie nadpisują ich.

## Artefakty wytworzone

| Produkt | Ścieżka | Liczby |
|---|---|---|
| Audyt źródeł v1.2 | `dokumentacja/STAN-POSIADANIA-I-LUKI-ZRODEL.md` | pełny audyt aktów i orzeczeń |
| Korekty treści Portalu | `zrodla/wyciag/naprawa/korekty-portal-tresc.jsonl` | 44 319 z treścią, 117 bez |
| **Wykaz v3 (Portal zastosowany)** | `zrodla/03-orzecznictwo/korpus-wykaz-v3.jsonl` | 2 554 847 rekordów, 0 „niepobrana”; **UWAGA: rozjazd `wc -l` vs parser — do sanity-checku przed uznaniem za kanoniczny** |
| Korekty tekstu aktów O | `zrodla/wyciag/naprawa/korekty-akty-O-tekst.jsonl` | 13 946 aktów; 12 055 bieżący, 1 891 nowelizowane, 150 słaby, 702 skan |
| KIO wykaz scalony (przebudowa) | `zrodla/orzeczenia/kio-uzp/wykaz-scalony.jsonl` | 25 618 unikalnych |
| Duplikaty pozostałe — raport | `zrodla/wyciag/naprawa/METRYKA-duplikaty-pozostale.json` | 86 076: 19 664 pewne, 66 412 do sprawdzenia |
| Duplikaty — kandydaci usunięcia | `zrodla/wyciag/naprawa/duplikaty-pozostale-kandydaci-usuniecia.jsonl` | 19 664 (identyczna treść) |
| Akty sprzed 2002 do OCR | `zrodla/wyciag/naprawa/akty-przed2002-do-ocr.jsonl` | 2 245 (2 213 żywe, 32 wygasłe; 0 w przepisane) |
| Pilotaż autotez — ocena | `katalogowanie/autotezy/PILOTAZ-OCENA.md` | 30 000 tez; 67 % w limicie, 53 % cytat, 26 % niezakotwiczona (zawyżone) |

## W toku

- Pod RunPod (203.57.40.185:10160): generacja autotez, paczki 0003–0010 (`biegi2.sh`, log `paczka-0003.log`).
- Wyniki autotez 0001–0002 (2 000 tez) + wcześniejsze 0023–0113/9001–9003 ściągnięte do `katalogowanie/autotezy/wyniki/`.

## Nie zastosowane (korekty gotowe, wczytanie zostaje)
- korekty-akty-O-tekst → akty-wykaz (13 946)
- korekty-portal-tresc → wykaz (wersja v3 zrobiona, do weryfikacji)
- duplikaty-pozostałe usunięcie (po sprawdzeniu treścią 66 412)

## Zablokowane / wymaga decyzji lub vGPU
- WSA/NSA od 2021 (CBOSA — wniosek do NSA), TK 2016–2021 (serwer IPO padł), OCR skanów, przebudowa przepisów, parser nowelizacji, słownik gałęzi.
