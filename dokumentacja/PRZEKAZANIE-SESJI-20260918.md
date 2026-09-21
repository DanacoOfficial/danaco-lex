# Przekazanie sesji — Danaco LEX, stan na 18.09.2026

**Czytasz to, bo przejmujesz przebudowę bazy Danaco LEX po sesji, której skończył
się limit.** Ten plik jest jedynym źródłem prawdy o tym, co zrobiono, czego robić
nie wolno i co jest dalej do zrobienia. Przeczytaj w całości, zanim tkniesz
cokolwiek — połowa opisanych tu rzeczy to błędy, które już popełniono i cofnięto.

---

## 1. Kim jest Operator i jak z nim pracować

- **Mówi zwykłymi zdaniami, nie kodami kroków.** Plany przedstawiaj prostym
  językiem, decyzje stawiaj jako „tak/nie". Tabel z oznaczeniami etapów nie czyta.
- **Chce krótko i w punktach.** Przy prośbie o diagnozę: najpierw co się stało,
  potem co z tym zrobić. Bez esejów.
- **Nie znosi pozorowanej pracy.** Jeżeli coś mieli w tle i nic z tego nie wynika,
  powie o tym wprost. Nie zostawiaj bezczynnych procesów.
- **Pyta o rzeczy, które sam widzi** (liczba procesów, katalogi, czasy). Odpowiadaj
  faktami z maszyny, nie z pamięci.

---

## 2. Architektura wyszukiwania — to jest reguła Operatora, nie propozycja

To najważniejsza część tego dokumentu. Poprzednia sesja złamała każdy z tych
punktów i musiała się cofać.

### Jak ma działać wyszukiwanie

1. **Wektory krótkie, nie z pełnych treści.** Dla przepisu trzy osobne wektory:
   **numer artykułu**, **nazwa aktu**, **tytuł znaczeniowy**. Około czterech słów
   na wektor, nie czternastu.
2. **Mało wektorów, nie dużo.** Błąd starej bazy na VPS-ie polegał na tym, że
   wektory liczono z pełnych treści — było ich ogromnie dużo i wyszukiwanie
   zwalniało.
3. **Numer DanacoLex jest drugą drogą wejścia.** Prawnik cytuje w piśmie
   procesowym „DanacoLex 922791", wkleja ten numer w wyszukiwarkę i ma dostać
   dokładnie ten dokument.
4. **Czas odpowiedzi w milisekundach.** Górna granica to 2 sekundy; 7,5 s to
   „kompletna dyskwalifikacja". Punkt odniesienia ze starej bazy: trafność 0,97
   przy próbce 2000 zapytań, odpowiedź w milisekundach.
5. **Prawnik ma dostać 10 pozycji, nie ćwierć miliona.**

### Czego robić NIE WOLNO

| Zakaz | Dlaczego |
|---|---|
| **Wyszukiwanie pełnotekstowe jako pierwszy tor** | Zwraca setki tysięcy trafień. Operator odrzucił to wprost. |
| **Indeksy GIN / `to_tsvector`** | Obsługują wyłącznie tor pełnotekstowy. Skasowano 8 indeksów (1,6 GB) 18.09. Rejestr cofnięcia: `naprawy.indeksy_gin_20260918`. **Nie odtwarzać.** |
| **Numery DanacoLex z zerami wiodącymi** | „indeksacja nie może być z tymi zerami na początku nie może być i tyle". |
| **Wektory liczone z pełnej treści dokumentu** | To był fundamentalny błąd starej bazy. |
| **Pobieranie czegokolwiek z sieci** | Wszystkie pobierania wstrzymane 18.09, skrypty skasowane lokalnie i na trzech VPS-ach. Źródła są **domknięte**. |
| **Brać z LEX (sip.lex.pl) tezy, komentarze i linie orzecznicze** | Wolno wyłącznie akty, punktowo. Komentarze są kupione i wystarczają. |
| **Trzymać cokolwiek poza `zrodla/`** | Źródła giną, gdy leżą w katalogach roboczych i ktoś sprząta. |
| **Dzielić robotę na dziesiątki podagentów** | Operator: „agenci przeginają, dzielą robotę na nieekonomiczne kawałki". |
| **Robić migawkę bazy przed zmianą** | Operator odmówił. Zamiast tego: **zapisy wyłącznie addytywne z rejestrem cofnięcia** w schemacie `naprawy`. |

### Czego NIE POWTARZAĆ — błędy już popełnione

- **Trzy tory (dosłowny, pełnotekstowy, wektorowy) z RRF.** Poprzednia sesja
  zbudowała je 15.09 z podręcznika RAG. Operator odrzucił tor pełnotekstowy.
  Dołożone później tory prawa miejscowego, gałęzi i nadzoru — skasowane na
  polecenie.
- **`ALTER TABLE ... GENERATED` i inne przepisania tabel na żywej bazie** —
  zamykają tabelę na kilkadziesiąt minut.
- **`CREATE INDEX` bez `CONCURRENTLY`**, oraz `CONCURRENTLY` wewnątrz `psql -c`
  z wieloma poleceniami (błąd „cannot run inside a transaction block").
- **Pętle czekające przez `pgrep -f "nazwa.py"` — najczęstsza pułapka na tym
  serwerze.** Wzorzec dopasowuje **własną linię poleceń pętli**, bo zawiera ona
  ten sam napis. Pętla czeka więc sama na siebie i nie skończy się nigdy.
  Skala: dwie pętle indeksujące wisiały tak **przez dobę**; sesja pisząca ten
  dokument popełniła ten sam błąd godzinę po jego opisaniu; w chwili przekazania
  dwie **inne** sesje wiszą na tym od półtora dnia (`pytest kod`,
  `numery_jednostek_ue.py`).
  **Jak robić dobrze:** czekaj na konkretny PID (`while kill -0 $PID 2>/dev/null`),
  albo na plik-znacznik, który proces tworzy na koniec, albo puść pracę w tle
  narzędziem sesji i odbierz powiadomienie. Jeżeli musisz użyć `pgrep`, wyłącz
  własny proces ze wzorca (`pgrep -f "[a]rtefakty"`).

- **Pętle czekające na wpis w logu albo na zniknięcie procesu — ta sama rodzina
  błędu.** Poprzednia sesja zostawiła cztery takie, podrzucone przez podagentów:
  dwie czekały na koniec biegu, który zakończył się dobę wcześniej, dwie na wpis
  w logu skasowanym przy sprzątaniu. Wisiały **dobę**, aż Operator je zauważył.
  Warunek, na który czekasz, musi być czymś, co **na pewno nastąpi**; jeżeli
  kasujesz logi albo katalogi, najpierw sprawdź, czy ktoś na nie nie czeka.
  Po każdym większym bloku pracy przejrzyj własne procesy
  (`ps -eo pid,args | grep <znacznik-sesji>`) i posprzątaj.
- **Tika/LibreOffice na setki tysięcy plików.** Każdy plik to osobna maszyna
  wirtualna Javy. 800 tys. plików = tygodnie. Do RTF jest własny czytnik (niżej).
- **OCR na PDF-ach, które mają warstwę tekstową.** Najpierw `pdftotext`, OCR
  dopiero gdy tekstu nie ma.

---

## 3. Co zrobiono do 18.09.2026

### Źródła — domknięte

**Uwaga na czytanie tej tabeli:** akty prawne leżą w **sześciu osobnych tabelach**,
bo pochodzą z różnych publikatorów. `akty.akt` to **wyłącznie** Dz.U. i M.P.
(164 434) — nie cały zbiór aktów. Całość to 2 092 668. Podając liczby Operatorowi,
mów albo o konkretnym publikatorze, albo o sumie; sama liczba z `akty.akt`
wygląda jak utrata dwóch milionów aktów.

| Zbiór | Stan |
|---|---|
| Dziennik Ustaw i Monitor Polski | 164 434 akty, **bez tekstu: 11** |
| Prawo miejscowe | 1 722 212 |
| Prawo Unii Europejskiej | 108 309, wszystkie z treścią |
| Dzienniki resortowe | 28 413, wszystkie z treścią |
| Akty samorządów zawodowych | 11 420 |
| Akty nadzoru (rozstrzygnięcia nadzorcze, uchwały RIO) | 57 880 |
| **Akty prawne razem** | **2 092 668** |
| Interpretacje podatkowe | 59 073 |
| Orzeczenia | 2 870 812, w tym **350 690 oznaczonych jako dublet** |
| `wspolne.indeks` (numery DanacoLex) | 19 731 337 |

### Format źródeł — wyłącznie `.txt`

**3 567 968 plików `.txt`.** Zero `pdf`, `rtf`, `doc`, `docx`, `epub`, `zip`,
`tgz`, `gz`, `html`, `xhtml`, `xml`, `png`, `xls`, `parquet`, `db`.

Poza dokumentami zostają **wykazy i ewidencje** (`json`, `jsonl`, `csv`, `tsv`,
`md`, `zst`) — po nich liczy się luki i wznawia biegi. **Nie kasować ich**:
bez nich nie da się sprawdzić, czego brakuje.

### Co wyczyszczono

- **801 406 orzeczeń i aktów z archiwów RTF** — rozpakowane i przerobione.
  Wierność sprawdzona porównaniem z LibreOffice na 312 plikach: **100 % zgodności
  co do znaku**. Po przerobieniu: każdy plik ma swój `.txt`, 224 losowe
  porównania bez różnic, zero plików krótszych niż 200 znaków.
- **6 877 plików ze stroną blokady Cloudflare** zamiast treści (bieg po ETPCz
  trafiał na osłonę i zapisywał ją jako dokument) — usunięte. W bazie **9 261
  orzeczeń** z taką „treścią" wyczyszczono; rejestr cofnięcia
  `naprawy.smieci_cloudflare_20260918`.
- **246 907 zdublowanych orzeczeń** oznaczonych `duplikat_do` (ten sam wyrok
  wchodził z `wyciag-starej-bazy` i z `portal-ms-indeks`). Nic nie skasowano;
  rejestr `naprawy.dublery_orzeczen_20260918`.
- **2 253 puste bufory SAOS** (`{}`), 14 pustych PDF-ów, ponad 10 GB katalogów
  roboczych, dzienników i pomiarów.

Pełny opis: `dokumentacja/DOMKNIECIE-ZRODEL-20260918.md`.

---

## 4. Stan katalogu projektu

```
/danaco/projekty/danaco-lex/
├── zrodla/          155 G  ŹRÓDŁA — tylko tutaj i nigdzie indziej
├── bazy-danych/     117 G  klaster PostgreSQL 18 + skład Qdranta (NIE RUSZAĆ)
├── uslugi/          3,8 G  silnik wyszukiwania — DO PRZEBUDOWY, patrz niżej
├── baza/             28 M  ładowarki, schematy, naprawy, konwertery
├── dokumentacja/           opisy, plany, ten plik
├── produkcja/              silniki produkcyjne (m.in. przycinanie WAL)
├── kontrola/       644 K  pomiar jakości wyszukiwania — NIE KASOWAĆ, patrz niżej
└── most/                   API dla e-kancelarii — DO PRZEBUDOWY
```

**Zasada: w katalogu projektu nie ma dzienników, logów, katalogów roboczych ani
plików pomocniczych.** Robocze rzeczy trzymaj poza projektem (`/tmp` albo katalog
podręczny sesji). Jeżeli `dzienniki/` się pojawi — sprawdź, czy nie pisze do niego
**równoległa sesja**, zanim skasujesz.

### `kontrola/` — bramka wejścia na produkcję

Katalog `kontrola/` został 18.09 omyłkowo skasowany przy sprzątaniu projektu
i **odzyskany z kosza tego samego dnia**. Wróciło 27 narzędzi pomiarowych
(`.py`/`.sh`), zbiór zapytań `kontrola/wskaznik/zapytania-D.jsonl` (149 zapytań
z rozstrzygniętym wzorcem odpowiedzi) oraz 18 pomiarów, na których stoją decyzje
architektoniczne — m.in. `TRZY-WEKTORY-20260915.json`, `ROZCZLONKOWANIE-20260915.json`
i `ABLACJA-TOROW-20260915.json`. Zrzuty pomiarowe (55 MB surowych wyników) zostały
w koszu świadomie — to dane, nie narzędzia. Dociągnięto też narzędzia pomiarowe
podkatalogu `orzeczenia-po-normie/` (architektura wyszukiwania orzeczeń po normie
tezy i po samej sygnaturze) oraz dwa pomiary wektorowe — razem 68 plików, 644 KB.
**Świadomie nie odzyskano** `dociag-20260917/` (skrypty pobierające — pobierania są
wstrzymane) ani `wyciag-pdf/` i `tekst-z-pdf/` (konwersja źródeł domknięta).

**Dlaczego to musi zostać:** rozdział 10 planu z 15.09 stawia warunek wejścia na
produkcję — „wskaźnik trafień nowej kolekcji ≥ starej", mierzony przez
`kontrola/wskaznik_trafien.py` na tym właśnie zbiorze zapytań. Bez tych plików
nowej kolekcji nie da się wpuścić na produkcję zgodnie z ustaleniem Operatora.
To jedyny katalog poza `zrodla/`, `baza/` i `produkcja/`, który ma prawo tu stać.

### Kasowanie

`/danaco/programy/bin/rm` przenosi do kosza `/danaco/kosz`, nie usuwa trwale.
Dzięki temu 28 archiwów RTF dało się odzyskać po fakcie. **Używaj tego, nie `rm`.**
Uwaga: kosz odmawia przyjęcia plików o bardzo długich nazwach — wtedy przemianuj
przed usunięciem.

---

## 4a. Tor pełnotekstowy zdjęty — 18.09.2026

Decyzja Operatora, wykonana tego samego dnia: **wszystko, co należało do toru
pełnotekstowego, zostało usunięte** — indeksy GIN, dziewięć plików w `baza/indeksy/`,
sześć kroków w `buduj_indeksy.py`, klasa `TorPelnotekstowy` w usłudze, kolumna
`akty.brzmienie.tsv` i wyzwalacz `brzmienie_tsv_odswiez`. Usługa zapytań została
**przepięta na tor wektorowy i dosłowny** i działa — sprawdzone zapytaniem po
restarcie (art. 117 k.c. na pierwszej pozycji).

**Nie przywracaj tego, choćby ktoś zgłosił, że „usługa zwraca mniej".** Powodem
przywrócenia może być wyłącznie nowy pomiar na `kontrola/wskaznik/zapytania-D.jsonl`.
Liczby: `dokumentacja/WYSZUKIWANIE-ZALOZENIA-OPERATORA.md`, rozdział „Tor
pełnotekstowy zdjęty". Technika dokładania ciężkiej kolumny do żywej tabeli bez
blokady ocalała jako wzorzec: `baza/naprawy/61_ciezka_kolumna_bez_blokady.py`.

---

## 5. Usługi produkcyjne — pracują na niepełnej bazie

`uslugi/` (port 8713) i `most/api_lex_v2.py` **obsługują żywą e-kancelarię**
(DNS przełączony). Każde wyszukiwanie w API idzie przez usługę na 8713; bez niej
API zwraca błąd, bez żadnego toru zapasowego.

**Dlatego ich nie skasowano**, mimo że stoją na materiale sprzed domknięcia
źródeł. Są oznaczone w czterech miejscach: `uslugi/UWAGA-NIEPELNA-BAZA.md`,
`most/UWAGA-NIEPELNA-BAZA.md`, nagłówki obu plików wejściowych oraz `CLAUDE.md`.

Pokrycie wektorami: **5 % przepisów (90 043 z 1 966 570), 0 % orzecznictwa.**
Każdy pomiar trafności na tym materiale mówi tylko o tym, czy pytanie trafiło
w te 5 %. **Nie testować sposobów wyszukiwania przed zbudowaniem wektorów.**

Po zbudowaniu nowej warstwy: podmienić, a stare skasować.

---

## 6. Qdrant — co tam stoi

| Kolekcja | Punktów | Uwaga |
|---|---:|---|
| `lex_przepisy` | 90 043 | **na produkcji**; jedna sklejona etykieta, średnio 142 znaki |
| `lex_przepisy_v2` | 220 573 | to samo + numer DanacoLex w opisie; nieużywana |
| `lex_przepisy_trzy` | 90 043 | **trzy nazwane wektory na punkt: `numer`, `akt`, `tytul`** |
| `lex_przepisy_rozczl` | 90 043 | etykieta przycięta do 150 i 110 znaków |
| `lex_akty` | 155 039 | całe akty |
| `lex_tezy_v3` | 147 003 | tezy |

Model: **BGE-M3, 1024 wymiary, na procesorze** (karty graficznej nie ma).

**`lex_przepisy_trzy` jest zbudowana dokładnie wedle reguły Operatora** — numer,
akt i tytuł jako osobne wektory. Na produkcji stoi jednak wariant ze sklejoną
etykietą. To jest gotowy dowód, że układ Operatora działa technicznie.

### Rzecz krytyczna dla szybkości

Wektory korpusu liczy się raz. Ale **wektor wpisanej frazy trzeba policzyć na
żywo przy każdym zapytaniu** — i to jest jedyny kosztowny krok. Pomiar: Qdrant
odpowiada w 6–10 ms, a zanurzenie frazy na procesorze brało 112 ms przy czterech
wątkach i **1218–1451 ms przy dwunastu**. Krótkie zdanie rozbite na wiele wątków
traci więcej na uzgadnianie niż zyskuje na liczeniu. Ustawienie: **4 wątki**
plus bufor na powtórzenia. Nie „zwiększać wydajności" przez dodanie wątków.

---

## 7. Co jest dalej do zrobienia — w tej kolejności

### Krok 1. Przenumerowanie DanacoLex bez zer wiodących

Zakres numerów: od 100 001 do 222 331 456, 17 rodzajów bytów, 19 731 337 wpisów.
Żaden numer nie ma dziś 10 cyfr. Warunek Operatora: **bez zer wiodących**.
Rejestr `wspolne.indeks` trzyma `nr` + `adres_trwaly` (np. `/akty/DU/2017/657/art-54`).
Zapis addytywny z rejestrem cofnięcia w `naprawy`.

### Krok 2. Indeksacja na domkniętym korpusie

Od nowa, na całości. Nie łatać starej — Operator zdecydował: warstwy pochodne
(jednostki, wektory, rejestr, powiązania, adresy) budujemy raz, na kompletnym
materiale.

### Krok 3. Wektory krótkie na całym korpusie

Wedle `lex_przepisy_trzy`: `numer`, `akt`, `tytul` jako osobne wektory. Rozciągnąć
z 5 % na całość: 1,97 mln jednostek, 2,87 mln orzeczeń (bez dubletów: 2,52 mln),
1,72 mln aktów prawa miejscowego.

Orzeczenia kluczować **po normie tezy i samej sygnaturze bez nazwy sądu**.

Uwaga wydajnościowa: BGE-M3 w wersji ONNX jest **2,6× szybszy od PyTorcha**;
okno 128 tokenów; licz tylko różnicę etykiet, nie całość od nowa.

### Krok 4. Dopiero teraz silnik wyszukiwania

Tor dosłowny (numer DanacoLex, sygnatura, adres) + tor wektorowy. **Bez toru
pełnotekstowego.** Podmienić usługę na 8713 i `most/api_lex_v2.py`, stare skasować.

---

## 8. Czego jeszcze brakuje w materiale

| Pozycja | Liczba | Czy da się uzupełnić |
|---|---:|---|
| Orzeczenia bez treści | 10 704 | część tak, ale **pobierania są wstrzymane** |
| Orzeczenia bez wskazania sądu | 176 044 | z metryki Portalu; bez pobierania |
| Orzeczenia bez daty | 2 141 | z nagłówka treści |
| Akty centralne bez tekstu | 11 | skany bez warstwy tekstowej |
| PDF-y nie do odzyskania | 14 | puste podkładki i uszkodzone JPEG 2000 — **usunięte**, lista w `DOMKNIECIE-ZRODEL-20260918.md` |


**Drobiazg do odrobienia:** jedna pozycja RIO — **2009/648, kujawsko-pomorskie** —
czeka na rozcięcie z księgi zbiorczej (dziennik publikuje kilka uchwał w jednym
pliku; rozcina je `baza/ladowanie/nadzor_wczytaj.py`). Jedna pozycja na 57 880
aktów nadzoru, ale nieodrobiona.

**Sprawdzone i zamknięte:** wczytanie luk dzienników resortowych, które padło
15.09 na niedostępnej bazie, zostało później odrobione — wszystkie pięć
publikatorów ma akty (mkidn 2 129, mkis 913, msit 620, ndap 233, mkdnis 105).
**Nie wznawiaj pobierania bez wyraźnego polecenia Operatora.**

**Gdyby Operator kiedyś je wznowił**, całe rozpoznanie źródeł stoi w dwóch
dokumentach — `ZRODLA-KANALY.md` (skąd wolno brać, skąd się nie da i dlaczego,
na jakiej licencji) i `ZRODLA-POBIERANIE-PRAKTYKA.md` (tempo, równoległość,
pułapki, nazewnictwo). Zastąpiły osiem osobnych opisów skasowanych 18.09.
Nie badaj tych dróg od nowa — są tam pomiary, nie domysły.

---

## 9. Narzędzia i pułapki środowiska

- Interpretery: `/danaco/programy/srodowiska/lex/bin/python` (psycopg 3, baza),
  `/danaco/programy/srodowiska/wiedza/bin/python` (BGE-M3, reranker),
  `/danaco/programy/srodowiska/dane/bin/python` (pyarrow).
- Baza: `source /danaco/programy/postgresql-18/srodowisko.sh`, potem
  `psql -U lex_budowa -d lex`. Qdrant: `http://127.0.0.1:6333`.
- **`rg` w powłoce Claude Code bywa funkcją powłoki** — w skryptach wywołuj
  `/danaco/programy/narzedzia/rg`.
- OCR: `tesseract` (polski), `pdftoppm` do rasteryzacji, `pdfimages` do
  sprawdzenia, czy PDF ma w ogóle treść. Dopisane do `/context/rejestr/uzupelnienia.yaml`
  18.09. Przy 300 dpi wielostronicowe PDF-y nie mieszczą się w limicie czasu —
  **200 dpi wystarcza** na polskie znaki diakrytyczne.
- Własne konwertery w `baza/czyszczenie/`: `rtf_na_txt.py` (czytnik RTF bez
  pakietu biurowego), `archiwa_rtf_na_txt.py` (strumieniowo z `.tgz`),
  `reszta_na_txt.py` (epub, zip, pdf, png), `artefakty_w_tresci.py` (kody pól
  Worda wklejone w treść).
- **Pułapka RTF:** deklaracja `\ucN` mówi, ile znaków zastępczych idzie po `\uN`.
  Przy `\uc0` pominięcie jednego znaku zjada prawdziwą literę
  (`postępowaniu` → `postęowaniu`). Sprawdzaj konwerter na próbce **przed**
  przerobieniem całości.
- **Katalog z 800 tys. plików dławi system plików.** Nowe biegi pisz do
  podkatalogów, nie do jednego worka.

---

## 10. Kody pól Worda wklejone w treść — sprawdź, czy przebieg dobiegł końca

Część dokumentów ma w źródle dosłowny napis `HYPERLINK "http://..."` wstawiony
w środek zdania: `art. 11 ustHYPERLINK "http://isap..."` zamiast `art. 11 ust`.
**To nie jest błąd konwersji** — napis siedzi w oryginalnym RTF jako zwykły tekst
dokumentu (artefakt Worda), więc żaden czytnik go nie zdejmie; LibreOffice oddaje
go tak samo. Zdjęcie wymaga osobnego przebiegu po treści:
`baza/czyszczenie/artefakty_w_tresci.py`.

### Pułapka, na której poprzednia sesja się potknęła

Pierwsza wersja wzorca obejmowała **tylko cudzysłowy proste** (`"`), a Word
w wielu dokumentach wstawia drukarskie (`„ ”`). Przebieg zgłosił wtedy
„znalezione 1 411, poprawione 1 410" i wyglądał na zamknięty — a rozbieżność
między „znalezione" a „poprawione" była właśnie sygnałem, że część wystąpień
jest wykrywana, ale nie usuwana. Wzorce obejmują teraz cudzysłowy proste,
drukarskie i ostrokątne.

### Wynik: domknięte

Po rozszerzeniu wzorców o cudzysłowy drukarskie w całym korpusie zostało osiem
plików ze znacznikiem. Obejrzane po kolei — i okazało się, że pole hiperłącza
bywa zapisane na **pięć różnych sposobów**:

| Zapis | Przykład |
|---|---|
| ze spacją i cudzysłowem | `HYPERLINK "http://isap..."` |
| bez spacji | `sygn.aktHYPERLINK"http://lex.online..."` |
| bez cudzysłowu otwierającego | `HYPERLINKmailto:michalow@op.pl"` |
| bez cudzysłowów w ogóle | `HYPERLINK http://www.` |
| z przecinkiem i cudzysłowem drukarskim | `HYPERLINK, „https://www.ancient.eu/..."` |

Dlatego wzorzec wymaga po słowie **schematu adresu** (`http://`, `https://`,
`mailto:`), a nie cudzysłowu. To istotne: jeden z ośmiu plików miał w tytule
angielskie słowo **`HYPERLINKS TO SUCH WORKS`** — artykuł o hiperłączach.
Wzorzec oparty na cudzysłowie albo na samym słowie zjadłby prawidłową treść.

**Stan końcowy: siedem plików oczyszczonych, ósmy celowo nietknięty, bo to
poprawny tekst.** W całym korpusie 3 567 968 plików nie ma już ani jednego
kodu pola Worda wklejonego w zdanie.

### Uwaga o równoległej sesji

Na serwerze pracuje **inna sesja** nad prawem miejscowym
(`dzienniki/petla-ciecie.log`, `petla-ladowanie.log`). To ona odtwarza katalog
`dzienniki/` i mocno obciąża dysk — stąd przebiegi po źródłach trwają godzinami.
Nie ruszaj jej biegów i nie kasuj tych logów w trakcie.

## 11. Trzy decyzje czekające na Operatora

1. **`orzeczenie_sygnatura_trgm`** (182 MB) i `sad_nazwa_trgm_idx` (328 kB) —
   jedyne pozostałe indeksy GIN. Nie obsługują pełnotekstu, tylko szukanie po
   sygnaturze i nazwie sądu, czyli tor dosłowny. Zostawione do decyzji.
2. **Sześć kolekcji w Qdrancie** — które zostawić przy budowie nowych wektorów.
3. **Kiedy wyłączyć starą usługę wyszukiwania** — wiąże się z przerwą
   w wyszukiwaniu dla e-kancelarii.
