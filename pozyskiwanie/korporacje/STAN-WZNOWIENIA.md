# OCR samorządów zawodowych — stan wznowienia

Wstrzymane 2026-09-16 15:25 na polecenie Operatora. Pierwszeństwo ma
pobranie prawa miejscowego (ok. 560 tys. aktów z serwerów wojewódzkich): tamtego
materiału nie da się odzyskać w dowolnej chwili, a skany leżą na naszym dysku
i poczekają. **Nic nie skasowano — skany i dorobek zostają.**

## Ile zrobione

| | |
|---|---|
| NIA — skany pobrane | 177 |
| NIA — teksty w składzie | 109 |
| NIA — zostaje do OCR | 68 |
| NIL — pozycji w wykazie wydawcy | 8301 |
| NIL — plików pobranych | 2740 |
| NIL — aktów po nazwaniu (do OCR) | 8221 |
| NIL — teksty w składzie | 0 |

Pobieranie NIL szło dalej po zatrzymaniu OCR — samo pobieranie jest w priorytecie.

## Czym wrócić

    cd /danaco/projekty/danaco-lex
    OMP_THREAD_LIMIT=1 python3 pozyskiwanie/korporacje/ocr_skanow.py --samorzad nia --rownolegle 16
    OMP_THREAD_LIMIT=1 python3 pozyskiwanie/korporacje/ocr_skanow.py --samorzad nil --rownolegle 16

Bieg jest wznawialny: pomija akty, których tekst już leży w składzie. Można go
przerwać w dowolnej chwili.

## Czego nie powtarzać — dwa błędy tego biegu

1. **Tesseract domyślnie rozkłada jedną stronę na wszystkie rdzenie.** Pula
   20 procesów zajęła więc znacznie więcej niż 20 rdzeni: load średni 103 przy
   24 rdzeniach. Ustaw `OMP_THREAD_LIMIT=1`, a wtedy liczba procesów odpowiada
   wprost liczbie zajętych rdzeni. Bez tego bieg zadławi serwer.
2. **`--psm 1` skleja szpalty** przy układzie dwuszpaltowym. Sprawdzony wariant
   to `pdftoppm -r 300 -gray` plus `tesseract -l pol --psm 3`. Skrypt trzeba
   poprawić przed wznowieniem — dziś stoi w nim `--psm 1`.

## Gdzie co leży

* skany i wykazy wydawcy — `zrodla/90-poza-baza/samorzady/{nia,nil}/`
  (PDF-y zostają na stałe: to jedyny egzemplarz obrazu, lepszy model OCR da
  kiedyś lepszy wynik tylko wtedy, gdy obraz przetrwa)
* teksty, które przeszły bramkę jakości — `zrodla/00-tekst-jednolity/SamorzadZaw/`
* odrzuty bramki i kolizje nazw — `zrodla/90-poza-baza/samorzady/<samorzad>/do-przegladu.tsv`

## Skany nowych samorządów (16.09.2026)

Bieg `samorzady_pobierz.py` odkłada PDF bez warstwy tekstowej do
`zrodla/90-poza-baza/samorzady/<samorzad>/skany/` i zapisuje powód w
`do-przegladu.tsv`. Skany zostają na dysku na stałe — to jedyny egzemplarz
obrazu.

**Czym je rozpoznać.** `ocr_skanow.py` pracuje na parze `wykaz.jsonl` wydawcy
plus reguła nazw z tablicy `NAZWY`, a nowi wydawcy wykazu nie mają. Dlatego stoi
obok osobny bieg — `ocr_nowych_samorzadow.py` — który oznaczenie aktu czyta
z **rozpoznanego tekstu**, tą samą funkcją i tą samą bramką jakości, których
używa `samorzady_pobierz.py`:

    OMP_THREAD_LIMIT=1 python3 pozyskiwanie/korporacje/ocr_nowych_samorzadow.py \
        --samorzad kilw --rownolegle 6

Bieg jest wznawialny: skan odnotowany w `skany/_ocr-zrobione.tsv` jest pomijany
razem z powodem, dla którego nie wszedł do składu.

Najwięcej skanów mają architekci (IARP, 866) i lekarze weterynarii (KILW, 362);
u KILW warstwy tekstowej nie ma praktycznie wcale i cały zbiór powstał z OCR.
