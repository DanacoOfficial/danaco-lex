# Domknięcie źródeł — 18.09.2026

## Pobierania

Zatrzymane wszędzie: lokalnie i na trzech VPS-ach (`danaco-data`, `danaco-web`,
`danaco-system`). Skasowane **wszystkie** skrypty pobierające:

- lokalnie: całe `pozyskiwanie/**` (99 `.py`, 32 `.sh`, 7 `.js`, pliki `pid`),
  `baza/robocze/petla*.sh`, `petle-domkniecie.sh`, oraz cztery dociągacze
  z `baza/ladowanie`/`baza/naprawy`, które chodziły po wydawcach;
- na VPS-ach: `pobierz*.py`, `bieg.sh`, `petla*.sh`, `kp_pobierz.py` — po kasacji
  `find` nie zwraca ani jednego pliku na żadnej z trzech maszyn.

W `pozyskiwaniu` zostały wyłącznie dane: wykazy, metryki i dzienniki biegów.
Cron pusty, żaden timer systemd nie dotyczy pobierania.

## Co przywieziono z VPS-ów

343 099 plików (14 GB). Po porównaniu z drzewem kanonicznym:

| Materiał | Nowe | Zastane |
|---|---:|---:|
| Interpretacje Eureka | **32 648** | 40 479 |
| Nadzór (kujawsko-pomorskie) | **729** | 1 146 |
| Skład prawa miejscowego | 0 | 156 559 |
| Wyniki OCR | 0 | 830 |
| Wykazy wojewódzkie | 3 | 170 |

Nowe wczytane: interpretacji **+18 653** (razem 59 073), nadzór bez przyrostu
(pliki pokrywały się z wczytanymi). Katalog przejęcia zlikwidowany.

## Śmieci, których nie było widać

**Osłona Cloudflare zamiast orzeczenia.** Bieg po ETPCz (HUDOC) zapisywał stronę
wyzwania Cloudflare tak samo jak dokument. Znalezione i usunięte:

- w źródłach **6 877 plików** (6 144 w `etpcz-hudoc/tekst`, 727 w `dociag-bez-tresci`,
  6 skorup HTML);
- w bazie **9 261 orzeczeń** — treść zdjęta, `wady` dostały `tresc-oslona-wydawcy`,
  rejestr cofnięcia `naprawy.smieci_cloudflare_20260918`
  (`baza/naprawy/60_smieci_cloudflare.py`).

To była najgroźniejsza pozycja: orzeczenie wyglądało na kompletne i wchodziło do
wyników, a prawnik dostawał kod JavaScriptu.

**Puste bufory SAOS** — 2 253 pliki `{}` po nieudanych pobraniach, skasowane.

## Dublety

`wspolne.indeks`: 0 dubli numeru, 0 dubli adresu — rejestr czysty.

`orzecznictwo.orzeczenie`: ten sam wyrok wchodził dwiema drogami — `wyciag-starej-bazy`
i `portal-ms-indeks`. **238 980 grup, 246 907 wierszy nadmiarowych.** Oznaczone
`duplikat_do` (wiodący = dłuższa treść, przy remisie niższy numer DanacoLex);
nic nie skasowano, rejestr `naprawy.dublery_orzeczen_20260918`
(`baza/naprawy/59_dublery_orzeczen.py`).

## Format źródeł

Dokumenty **wyłącznie `.txt`**. Zero: html, xhtml, xml, gz, doc, docx, rtf.
Przerobione tym biegiem: 144 860 html, 26 180 xhtml, 18 653 gz, 2 137 xml,
2 018 rtf, 588 docx, 363 doc, 566 pdf.

Zostaje 28 plików PDF — skany bez warstwy tekstowej (11 artykułów DOAJ, 10 skanów
dzienników wojewódzkich, 7 innych). Wyciągnięcie tekstu wymaga OCR, którego na tym
serwerze nie ma.

## Stan bazy po biegu

| Zbiór | Liczba |
|---|---:|
| Orzeczenia | 2 870 812 (w tym 350 690 oznaczonych jako dublet) |
| Orzeczenia bez treści | 10 704 |
| Akty (Dz.U. + M.P.) | 164 434, bez tekstu **11** |
| Akty nadzoru | 57 880 |
| Interpretacje | 59 073 |
| `wspolne.indeks` | 19 731 337 |

## Struktura źródeł

Dziesięć katalogów kanonicznych, bez wariantów numerowanych i bez katalogu
przejęcia — opis i liczby w `zrodla/DRZEWO.md` (odtwarzalne z dysku przez
`baza/robocze/spis_zrodel.py`).

## Kontrola końcowa: czy w tekstach nie siedzą inne strony blokad

Przeszukanie wszystkich 2,7 mln plików `.txt` pod kątem typowych odpowiedzi
odmownych wydawcy:

| Wzorzec | Plików |
|---|---:|
| `429 Too Many Requests` | 0 |
| `403 Forbidden` | 3 |
| `Access Denied` | 2 |
| `Service Unavailable` | 0 |
| `Just a moment` (Cloudflare) | 0 |

Pięć trafień leży poza korpusem aktów i orzeczeń (artykuły otwarte), więc to
zwykłe wystąpienia w tekście, nie zapisane strony błędu. Po usunięciu osłon
HUDOC w źródłach nie ma już ani jednego dokumentu, który byłby odpowiedzią
serwera zamiast treści prawnej.

## Ostatni żywy bieg — synchronizacja SN-P2

Po całym sprzątaniu katalog `zrodla/orzeczenia/` odtwarzał się dwa razy. Przyczyna:
`pozyskiwanie/sn-p2/synchronizuj.sh` (PID 234741), bieg z **równoległej sesji**
uruchomiony 14.09, co dwie minuty ściągał wyniki SN-P2 z trzech VPS-ów. Skrypt
skasowałem razem z resztą pozyskiwania, ale powłoka trzymała go w pamięci i biegła
dalej. Zatrzymany. Materiał scalony do `orzecznictwo/sn-p2-uzupelnienia/`
(0 plików niescalonych), katalog usunięty.

Po tym: `pgrep` nie zwraca **żadnego** procesu pobierającego ani synchronizującego.

## Czternaście PDF-ów bez możliwej do odzyskania treści (usunięte 18.09.2026)

Każdy sprawdzony osobno: liczba stron, warstwa tekstowa, obrazy osadzone i
biel wyrenderowanej strony. Wynik: jedenaście to puste podkładki (strona
czysto biała, zero obrazów, zero tekstu), jeden ma uszkodzone obrazy JPEG 2000
(`Malformed JP2 file format` — poppler nie odczyta), dwa zawierają wyłącznie
grafikę bez tekstu (wizerunek medalu, godło). Pliki usunięto; **treści w nich
nie było**, więc nic nie przepadło, ale pozycje wydawcy zostają odnotowane:

- `akty-prawne/eli-O-skany/DU/1932/DU_1932_38.pdf`
- `akty-prawne/eli-brakujace-wydania-20260916/DU/1932/38.pdf`
- `akty-prawne/eli-dociag-20260917/DU_1932_38.pdf`
- `komentarze/otwarte/pdf/oai-ul/oai_dspace.uni.lodz.pl_11089_5010.pdf`
- `orzecznictwo/kio-uzp/2021/KIO_1000_21__id11469.pdf`
- `poza-baza/prawo-miejscowe-skany/lubuskie/2010/DzUrzWoj-lubuskie_2010_27-00426.pdf`
- `poza-baza/prawo-miejscowe-skany/lubuskie/2010/DzUrzWoj-lubuskie_2010_41-00595.pdf`
- `poza-baza/prawo-miejscowe-skany/podkarpackie/2009/DzUrzWoj-podkarpackie_2009_25-00694.pdf`
- `poza-baza/prawo-miejscowe-skany/swietokrzyskie/2009/DzUrzWoj-swietokrzyskie_2009_180-01552.pdf`
- `poza-baza/prawo-miejscowe-skany/warminsko-mazurskie/2011/DzUrzWoj-warminsko-mazurskie_2011_166-02524.pdf`
- `poza-baza/prawo-miejscowe-skany/warminsko-mazurskie/2011/DzUrzWoj-warminsko-mazurskie_2011_200-02920.pdf`
- `poza-baza/prawo-miejscowe-skany/zachodniopomorskie/2009/DzUrzWoj-zachodniopomorskie_2009_5-00176.pdf`
- `poza-baza/samorzady/nil/nrl/zalacznik-medal.pdf`
- `poza-baza/samorzady/nil/prezydium-nrl/pu001-13-VI.pdf`

## Drugi przebieg: archiwa i formaty binarne (18.09.2026, wieczór)

Pierwsze sito szukało po rozszerzeniach dokumentów i **nie zajrzało do archiwów**.
Pod `.tgz` leżało 801 406 orzeczeń i aktów w RTF — 2,9 GB treści, której nigdy
nie przerobiono.

### Czytnik RTF zamiast pakietu biurowego

801 tys. plików przez LibreOffice albo Tikę to tygodnie — każdy plik to osobny
proces. RTF jest formatem tekstowym, więc `baza/czyszczenie/rtf_na_txt.py` czyta
go wprost: pomija grupy służbowe (tablice krojów, kolorów, stylów, obrazki, kody
pól), rozwija `\'hh` wedle strony kodowej dokumentu i `\uN` wedle Unicode.

**Dwie pułapki, obie złapane na próbce przed przerobieniem czegokolwiek:**

1. Pierwsza wersja gubiła literę po każdym polskim znaku (`postępowaniu` →
   `postęowaniu`), bo nie czytała deklaracji `\ucN` — ile znaków zastępczych
   idzie po `\uN`. Przy `\uc0` zjadała prawdziwą literę.
2. Do treści wchodził kod pola hiperłącza (`*HYPERLINK "https://…"`). Dołożone
   pomijanie `fldinst`.

### Weryfikacja przed usunięciem oryginałów

| Sprawdzian | Wynik |
|---|---|
| Porównanie z LibreOffice, 312 orzeczeń | **100 % zgodności co do znaku** |
| Każdy RTF ma swój `.txt` | 801 406 z 801 406, **0 bez odpowiednika** |
| Losowe porównanie treści po przerobieniu, 224 pliki | **0 różnic** |
| Pliki krótsze niż 200 znaków | **0** |

Dopiero po tym 28 archiwów poszło do kosza.

### Pozostałe formaty

| Format | Ile | Wynik |
|---|---:|---|
| ZIP | 10 | 60 759 plików `.txt`; komentarz „Ustawa o rachunkowości" rozłożony na 88 artykułów |
| EPUB | 22 | tekst przez pandoc |
| PNG | 16 | OCR polski (tesseract) |
| PDF | 28 | 14 odzyskanych: najpierw warstwa tekstowa, OCR dopiero gdy jej brak |
| XLS | 2 | arkusze NIL przez Tikę |

**Poprawka w narzędziu:** pierwsza wersja szła na PDF-y od razu OCR-em. Komentarze
wydawnictw mają tekst zapisany wprost w pliku — `pdftotext` czyta go w ułamku
sekundy, a OCR na stustronicowym dokumencie nie mieścił się w limicie czasu
i wracał pusty. Teraz OCR jest dopiero drugim podejściem.

### Stan końcowy źródeł

| Format | Plików |
|---|---:|
| **`.txt`** | **3 567 968** |
| wykazy (`json`, `md`, `jsonl`, `csv`, `zst`, `tsv`) | 283 tys. |
| dokumenty w innych formatach | **0** |

Zero: `pdf`, `rtf`, `doc`, `docx`, `epub`, `zip`, `tgz`, `gz`, `html`, `xml`,
`png`, `xls`, `parquet`, `db`, skryptów i plików `pid`.

## Kody pól Worda w treści (18.09.2026, domknięcie)

Ostatnia kontrola treści wykazała w części orzeczeń dosłowny napis
`HYPERLINK "http://..."` wklejony w środek zdania. Nie jest to pozostałość po
konwersji — napis siedzi w oryginalnym RTF jako tekst dokumentu (artefakt Worda),
LibreOffice oddaje go identycznie. Usunięty osobnym przebiegiem
(`baza/czyszczenie/artefakty_w_tresci.py`) razem z `[pic]`, `PAGEREF`,
`INCLUDEPICTURE` i `TOC`.

Pierwszy przebieg: przejrzane 3 567 968 plików, z artefaktami 1 411,
**poprawione tylko 1 410 — i ta rozbieżność była sygnałem usterki, patrz niżej.**

**Poprawka do powyższego:** pierwsza wersja wzorca obejmowała tylko cudzysłowy
proste (`"`). Word wstawia w wielu dokumentach drukarskie (`„ ”`), więc te
wystąpienia były wykrywane, ale nie usuwane — stąd rozbieżność „znalezione 1 411,
poprawione 1 410". Wzorce rozszerzone o cudzysłowy drukarskie i ostrokątne,
przebieg powtórzony na całości.

**Wynik po poprawce: przejrzane 3 567 968, ze znacznikiem 8.** Siedem oczyszczone,
ósmy celowo nietknięty — to angielskie `HYPERLINKS TO SUCH WORKS` w tytule
artykułu o hiperłączach, czyli prawidłowa treść. Pole hiperłącza okazało się
zapisywane na pięć sposobów (ze spacją i bez, z cudzysłowem i bez, z przecinkiem),
dlatego wzorzec wymaga po słowie **schematu adresu** (`http://`, `mailto:`),
a nie cudzysłowu — inaczej zjadałby prawidłowe słowa.
