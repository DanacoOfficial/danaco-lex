# Zasada źródeł

Obowiązuje od 2026-09-16. Dotyczy całego projektu danaco-lex i każdego, kto w nim pracuje —
człowieka i agenta.

## Reguła

1. **Materiał źródłowy prawa mieszka wyłącznie w `zrodla/`.** Treść aktu, orzeczenia, tezy,
   komentarza, interpretacji — bez względu na format (PDF, HTML, RTF, DOC, TXT, XML, JSON,
   JSONL, parquet, archiwum) — ma jedno miejsce: właściwy katalog pod `zrodla/`
   (`01-akty-prawne`, `02-przepisy`, `03-orzecznictwo`, `04-tezy`, `05-linie-orzecznicze`,
   `06-komentarze`, `90-poza-baza`; teksty jednolite aktów: `00-tekst-jednolity`).

2. **Katalog roboczy nigdy nie jest miejscem przechowania.** `katalogowanie/`, `weryfikacja/`,
   `kontrola/`, `baza/dane-posrednie/`, `dzienniki/`, katalog podręczny agenta — służą do
   przetworzenia pliku, nie do jego trzymania. Plik źródłowy, który tam wpadł, przenosi się do
   `zrodla/` **od razu po pobraniu**, a nie „przy okazji sprzątania". Jeżeli proces potrzebuje go
   w miejscu, w którym leżał — po przeniesieniu zostawia się tam dowiązanie.

3. **Przed usunięciem jakiegokolwiek katalogu obowiązkowo puszcza się strażnika.**

       python3 kontrola/straznik_zrodel.py <katalog do usunięcia>

   Kod wyjścia 0 — wolno kasować. Kod wyjścia 1 — w katalogu jest materiał źródłowy; najpierw
   przenieś go do `zrodla/`, dopiero potem kasuj. Bez tego sprawdzenia nie kasuje się nic.

4. **Wytwór roboczy wolno skasować, źródła nigdy.** Wytwór to dziennik biegu, raport, metryka,
   plik postępu, TSV z wynikami kontroli, kod, wyciąg z bazy — wszystko, co da się odtworzyć
   z bazy albo ze źródeł. Źródło to treść pochodząca z zewnątrz, której nikt nam drugi raz nie da
   za darmo. Gdy nie umiesz rozstrzygnąć — **nie kasuj**, wpisz na listę do decyzji Operatora.

## Dlaczego

Pliki nie były na bieżąco przenoszone do katalogu źródeł. Materiał źródłowy zostawał
w katalogach roboczych i w wynikach pracy agentów. Potem ktoś kasował „katalog roboczy, który
wygląda na śmieci" — i razem z nim znikał jedyny egzemplarz źródła. Baza była z tego powodu
budowana wielokrotnie i za każdym razem zostawało z niej mniej.

Dowód, że mechanizm działał do ostatniej chwili: w składzie tekstów jednolitych leży 10 812
plików tekstowych Dziennika Urzędowego Województwa Zachodniopomorskiego, a odpowiadających im
PDF-ów nie ma nigdzie na dysku — ani w `zrodla/01-akty-prawne/lokalne/zachodniopomorskie`
(są tam wyłącznie wykazy JSON), ani w koszu. Źródło przepadło, został wytwór. Odtworzenie
wymaga ponownego pobrania z `e-dziennik.szczecin.uw.gov.pl`.

## Wpięcie w bieg kontrolny

Strażnik kończy się kodem różnym od zera, gdy cokolwiek znajdzie, więc nadaje się do bramki:

    python3 kontrola/straznik_zrodel.py          # katalogi robocze projektu
    python3 kontrola/straznik_zrodel.py --tsv    # pełny wykaz do dalszej obróbki

Pliki, dla których ten sam akt leży już w `zrodla/`, strażnik pomija — zgłasza tylko to,
czego w źródłach nie ma.

## Ślad odzyskiwania

Każde przeniesienie materiału źródłowego do `zrodla/` odnotowuje się w pliku
`zrodla/ODZYSK-<data>.tsv`: skąd, dokąd, rozmiar, suma SHA-256, sposób (przeniesienie,
dowiązanie, kopia), powód.
