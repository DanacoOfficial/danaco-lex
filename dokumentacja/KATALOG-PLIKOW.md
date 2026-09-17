# Katalog plików projektu danaco-lex

Stan: 16.09.2026. Każdy plik przeczytany w całości albo w części wskazanej przy pozycji.
Werdykt „do usunięcia" wydawany wyłącznie po sprawdzeniu grepem, że nic pliku nie woła,
i po ustaleniu, że bieg za nim stojący jest dokończony.

Zakres objęty: `katalogowanie/` (131 plików kodu, komplet) i `weryfikacja/` (55 z 71).
Pozostaje: reszta `weryfikacja/`, `kontrola/`, `baza/`, `uslugi/`, `most/`, `produkcja/`,
`pozyskiwanie/`, `dokumentacja/`.

---

## Do usunięcia — pewne

`katalogowanie/kontrola_v4.py` — siedemnaście linii kontroli jednego pliku wykazu v4.
Bieg wykonany, zero odwołań, a to samo liczy `weryfikacja/etap6_metryka_zbiorcza.py`.

`katalogowanie/kio_pelny_zakres_nadzorca.out` — plik pusty, zero bajtów.

`katalogowanie/dedup-WSA-NSA/kod/etap7_metryka.py` — ma wkompilowaną ścieżkę do katalogu
tymczasowego cudzej sesji (`scratchpad/…/9d66e8af…`), którego nie ma. Metryka, którą składał,
leży gotowa w `wynik/METRYKA-duplikaty-WSA-NSA.json`. Skrypt jest nieuruchamialny.

`katalogowanie/autotezy/bieg-qwen35/robocze-*.log` — 44 pliki po kilkadziesiąt bajtów do
kilku kB, ślady ręcznego dłubania przy podach. Same wyniki i sumy kontrolne zostają.

## Do usunięcia — warunkowo, decyzja Operatora

`katalogowanie/buduj_etykiety_tez.py` — wersja pierwsza etykiet tez, zastąpiona przez
`baza/wektory/buduj_etykiety_tez_v3.py`. ALE kolekcja `lex_tezy_v1` nadal stoi w Qdrancie,
a ten plik jest jedynym, który ją odtwarza. Do usunięcia tylko razem z kolekcją.

`katalogowanie/drzewo_dopelnij.py` — jednorazowe przestawienie katalogów źródeł wg decyzji 36,
wykonane 15.09. Zero odwołań. Zostawić, jeśli ma zostać zapis, co przestawiało katalogi.

`katalogowanie/segreguj_akty.py`, `katalogowanie/segreguj_pismiennictwo.py` — wytwarzają
przekroje katalogowe w `zrodla/90-poza-baza/`. Rolę przejęły tabele w PostgreSQL i drzewo
aktów. Zero odwołań w kodzie. Szkoda pomiaru linii bez powiązanych orzeczeń, ale ten da się
policzyć zapytaniem.

`katalogowanie/zapytaj.py` — rozdzielacz torów wyszukiwania. Rolę przejęła usługa
`uslugi/zapytania/` na porcie 8713. Zostawić jako narzędzie wiersza poleceń, obok `szukaj.py`.

`katalogowanie/autotezy/pipeline-pod/` — poprzednia wersja potoku, zastąpiona przez
`bieg-qwen35/orkestracja.py`. Wyjątek: `odzyskaj_z_transkryptu.py` wyciąga tezy z transkryptu,
gdy zapis do pliku zawiódł, i nie ma odpowiednika w nowym potoku.

---

## Zostaje — z uzasadnieniem

### Warstwa, bez której baza się nie odtworzy

`katalogowanie/wyciag_z_bazy.py` (167 linii) — rozebrał bazę zastaną na pliki. Jedyne miejsce,
gdzie zapisano, co i jak wyjęto z `lex.db` i czego świadomie nie przeniesiono (warstwa pochodna:
fragmenty, wektory, indeksy, dziennik napraw — odtwarzalna).

`katalogowanie/eli_o_tekst_2010_2026.py` (97) — wyprodukował `eli-O-tekst`. Dokumentuje wybór
trybu `pdftotext -raw`, podjęty po pomiarze: siedem przestawień numeracji artykułów przy składzie
dwułamowym wobec dwudziestu trzech w trybie domyślnym. Kopie bajtowe podpina twardym dowiązaniem.

`katalogowanie/lancuchy_wersji.py` (110) — skleja pozycje, które są tym samym aktem w różnych
brzmieniach. Baza zastana trzymała tekst jednolity, brzmienie pierwotne i reprezentanta jako trzy
osobne akty. Jedyne miejsce, gdzie zapisano regułę sklejania.

`katalogowanie/taksonomia_sadow.py` (122) — drzewo sądownictwa z bazy instytucji: 3 293 jednostki,
2 191 wydziałów, 10 074 obszary właściwości. Zasilił tabele `wspolne.sad`, `wspolne.wydzial`,
`wspolne.wlasciwosc_miejscowa`. Bez tego nie ma nawigacji „Sąd Okręgowy w Białymstoku".

`katalogowanie/indeks_sadow.py` (86) — przypina orzeczenia do konkretnego sądu, nie do rodzaju
organu. Czytają go `baza/ladowanie/orzeczenia_wykaz.py` i `orzeczenia_wspolne.py`.

`katalogowanie/mapa_id_danaco_z_korpusu.py` (45) — mapa stare `id` → `danaco_id` liczona
z surowego korpusu (409 plików, 8,5 GB), bo wykazy v3 i v4 starego identyfikatora nie niosą.
To jest wersja, która działa; `mapa_id_danaco.py` opiera się na wykazie, który tych danych nie ma.

`katalogowanie/ladowanie/wspolne.py` (387) — żywy ładowacz schematu `wspolne`. Niesie flagę
`GALEZIE_ZATWIERDZONE` i zapis decyzji 46: zatwierdzony jest słownik gałęzi v3 (pokrycie luki
84,13 %, zero kolizji, trafność 0,99998 na próbie wyłączonej z nauki), a z taksonomii v2 bierze
się wyłącznie nazwy dziesięciu gałęzi — v2 kontroli nie przeszła. Flaga zdejmuje warunek
publikacji C6 z walidatora budowy. UWAGA: plik stoi w `katalogowanie/ladowanie/`, a reszta
ładowaczy w `baza/ladowanie/` — sierota po starym układzie.

### Wiedza ręczna, nieodtwarzalna z kodu

`katalogowanie/inwentarz_komentarzy.py` (113) — lista trzydziestu ośmiu wzorców mówiąca,
którego aktu dotyczy każdy zakupiony komentarz i czy to pełna księga, czy urywek z LEX-a.
Stąd wiadomo, że `kodeks-cywilny-komentarz.epub` to Balwicka-Szczyrba i Sylwestrzak, wyd. 2,
WKP 2024, stan 1.07.2024, a `kierunki` z Legalisa to linie orzecznicze, nie komentarze.

`katalogowanie/metryki_katalogow.py` (117) — słownik dziesięciu opisów katalogów źródeł.
Stąd wiadomo, że `autotezy-gpu` to surowiec, bo kontrola z 06.09.2026 wykazała halucynacje.
Liczby liczy ze stanu dysku, nie przepisuje.

`katalogowanie/ocr-akty/ZASADY.md` — zlecenie OCR dla dziesięciu agentów. Lista 2 245
obowiązujących aktów Dz.U. sprzed 2002 r. bez żadnego tekstu. Narzuca: sprawdź warstwę tekstową
przed OCR-em, mierz udział słownika polszczyzny, zapisz powód dla każdego pliku, nigdy cichej
pustki.

### Bieg deduplikacji WSA/NSA — zamknięty, udokumentowany

`katalogowanie/dedup-WSA-NSA/` — 15 plików kodu, komplet dzienników `-przed` i `-po`,
`wynik/METRYKA-duplikaty-WSA-NSA.json` i `bilans-przed-po.json`.

Wynik: usuniętych 472 718 rekordów (WSA 334 367, NSA 138 351). Precyzja runda 1: 307 par,
4 błędne, 0,987. Po zaostrzeniu runda 2: 303 pary, 0 błędnych, 1,000. Próby kontrolne w drugą
stronę: 160 par „ta sama sygnatura, nie duplikat" — 160 różnych dokumentów; 100 par „ta sama
treść, różna sygnatura" — 100 różnych dokumentów.

Wzorzec postępowania: zmierz precyzję na próbie → znajdź błędy → zaostrz regułę → zmierz ponownie
→ dopiero wtedy kasuj, do kosza, z mapą powrotu. `etap5_przepisanie.py` uzasadnia ostrożność
jednym zdaniem: orzeczeń NSA i WSA nie da się pobrać ponownie.

### Tezowanie — praca w toku, nie odpad

`katalogowanie/autotezy/bieg-qwen35/` — bieg na podach RunPod. Pliki stanu mają znacznik
15.09 godz. 23:07–23:09, czyli bieg trwał, gdy katalog trafił do kosza. Proces orkiestracji
padł wtedy na `FileNotFoundError` przy zapisie `stan-bieg2.json`. Wyniki ocalały: 555 plików
w `wyniki/`, 48 plików sum kontrolnych, `PROBKA-DO-OCENY-PRAWNIKA.md` (103 kB). Podów na
RunPodzie zero, saldo nietknięte — orkiestracja stawia pody bez woluminu.

`katalogowanie/autotezy/PROPOZYCJA-PROMPT-v2.md` — ocena pilotażu liczbami: tez dobrych 1 %,
do poprawy 66 %, złych 33 %. Szablon art. 233 § 1 k.p.c. dał 7 383 tezy (26,9 % biegu), z czego
7 367 identycznych. Model ani razu nie zwrócił `BRAK_PODSTAWY` — bramka promptu była martwa.

`katalogowanie/autotezy/reczne/` — droga ratunkowa dla tez, których model nie umie napisać.

---

## weryfikacja/ — to nie są jednorazowe biegi

Przy sprzątaniu 15.09 uznałem ten katalog za „jednorazowe biegi kontrolne" i wyniosłem w całości.
To była błędna ocena. To są **rozstrzygnięcia sporów o dane, z zapisaną metodą**, i to one
uzasadniają liczby, na których stoi dzisiejsza baza.

`wspolne.py` (297) — wspólne reguły odczytu orzeczeń dla całego projektu. Importują go
`dedup-WSA-NSA` i `korekty-dat-proweniencja`. Niesie ostrzeżenie powtórzone w czterech
niezależnych plikach: czytać bajty i dzielić po `b"\n"`, nigdy przez `splitlines()`, bo ono łamie
także na U+0085 i U+2028, które występują w treści orzeczeń i rozrywają wiersz JSON w połowie.

`etap4_analiza_dat.py` (119) — rozstrzyga zarzut „data_wyroku błędna w 66,6 % próby". Rozbija
wynik po polu `zrodlo`, bo jeśli zarzut jest prawdziwy, to dla jednej partii wsadowej. Liczy
osobno: ile dat da się sprawdzić treścią (reszta to brak dowodu, nie błąd), ile metryka podaje
zgodnie z treścią, ile wbrew dwóm niezależnym odczytom (dowód błędu, nie poszlaka).

`kolejka_tez_do_przegladu.py` (126) — zasada wypisana wielkimi literami: BRAMKA NIE ODRZUCA.
Z ceną: poprzednia bramka odrzucała na sztywno i wyrzuciła 33 354 prawdziwe tezy, a przepuściła
wycięte fragmenty uzasadnienia.

`tezy_podzial_probka.py` (197) — sprawdza, czy tamta heurystyka trafia, **w obie strony**.
Próba warstwowa 300 pozycji, po 150 z każdej strony podziału.

`tezy_odrzuty_oznaczenie.py` (61) — bramka wymaga pięciu wspólnych rdzeni ośmioliterowych.
Teza krótka tylu wyrazów nie ma, więc odrzucenie nie mówi nic o jej prawdziwości. Mediana tezy
odrzuconej 163 znaki wobec 373 znaków przyjętej. Wniosek: to wada miary, nie wynik pomiaru.
Ten plik doprowadził do zdjęcia bramki decyzją Operatora 14.09.

`tezy_zebranie.py` (368) — cztery źródła tez o różnej wiarygodności. Mieszanie bez oznaczenia
pochodzenia zrównałoby tezę sądu z halucynacją. Próg bramki 0,22 przejęty z kontroli 06.09.2026,
żeby liczby były porównywalne (2 734 z 2 995).

`powszechne/04-naprawa-v1.py` (354) — dopasowanie warstwą 5 i 6 po rdzeniu sygnatury do pozycji
o innej sygnaturze zostaje odpięte, bo rekord dziedziczył z cudzej sprawy datę, sąd, wydział i tezę.

`n15_organy_resztki.py` (181) — wojewódzkie sądy administracyjne zaczęły orzekać 1 stycznia 2004 r.,
więc orzeczenie z datą wcześniejszą nie może być orzeczeniem WSA, choćby metryka tak mówiła.
1 078 rekordów ma w metryce sygnaturę kasacyjną NSA, a w nagłówku treści wojewódzką — metryka
niesie numer sprawy odwoławczej, nie tego orzeczenia.

`n15_utf16_detektor.py` (96) — treść w UTF-16, której detektor mojibake nie widzi, bo nie daje
znaków podwójnego przekodowania, tylko NUL co drugą pozycję. Przechodziła jako poprawna albo
kadłubek. Odzysk uznany dopiero, gdy wynik niesie co najmniej dwa znaki języka prawniczego —
inaczej byłby zgadywaniem.

`akty-tresc/01b-konwersja-ole.py` (122) — w `eli-T` część pozycji ma rozszerzenie `.pdf`,
a w środku dokument Worda w formacie OLE (`D0 CF 11 E0`). `pdftotext` odrzuca je z kodem 1
i bez tej konwersji treść przepadłaby jako „ekstrakcja nieudana".

`akty-tresc/03-akty-tresc.py` (620) — rozstrzyga, **który z kilku plików tego samego aktu
jest najlepszym tekstem**. Sześćset linii na pytanie, którego autor nie uznał za rozstrzygalne
na oko.

`akty/przypisy_ujednoliconych.py` (358) — odnośnik „w brzmieniu ustalonym przez…" to jedyne
miejsce w całym materiale, gdzie data zmiany stoi przy konkretnej jednostce redakcyjnej.
Kotwiczenie wymaga, by cyfrę poprzedzał znak niebędący spacją ani cyfrą — inaczej łapie
numerację wyliczeń i końcówki publikatorów.

`etap3_czesc_wspolna_tsue.py` (141) — rozbiór numeru CELEX: sektor, rok wpływu, deskryptor
(C Trybunał Sprawiedliwości, T Sąd, F dawny Sąd do spraw Służby Publicznej; J wyrok, O
postanowienie, C opinia rzecznika, P stanowisko, V opinia Trybunału). Tej wiedzy nie ma
nigdzie indziej w projekcie.

`n15_skan_resztek.py` (107) — trójdzielny podział formatów sygnatury sądownictwa
administracyjnego. Kod „ośrodek" do 2003 r. nadawały ośrodki zamiejscowe NSA, od 2004 —
wojewódzkie sądy administracyjne, więc sam kod nie przesądza, przesądza rok.

`orz_wyzsze_scal_poprawki.py` (156) — protokół odbioru ośmiu paczek korekt. Kolejność
nakładania nie jest alfabetyczna: W2 idzie po W4, bo rekord 2528748 z 1996 r. to NSA,
a sama reguła W4 dałaby WSA.

Pozostałe pliki `weryfikacja/` opisane w toku katalogowania; wszystkie z werdyktem
„nie do usunięcia".

---

## Usterki do naprawienia — wspólne dla kilkunastu plików

**Ścieżki sprzed uporządkowania.** Kilkanaście plików wskazuje `zrodla/01-akty-prawne/`
i `zrodla/orzeczenia/`, gdy katalogi stoją dziś w `zrodla/01-akty-prawne/`
i `zrodla/03-orzecznictwo/`. Dotyczy m.in. `eli_o_tekst_2010_2026.py`, `kio_scal_wykazy.py`,
`kio_uzupelnij_luki.py`, `scal_komentarze_zakup.py`, `ocr-akty/*/ocr.py`.

**Odwołania do `katalogowanie/` dla plików przeniesionych do `baza/`.**
`manifest_komp6_zakup.py` woła `katalogowanie/buduj_baze.py` (stoi w `baza/wektory/`),
`komentarze_zakup_potok.sh` woła `katalogowanie/segmentuj_komentarze.py` (stoi
w `baza/segmentacja/`).

**Import z katalogów tymczasowych nieistniejących sesji.** Trzy pliki wkładają na ścieżkę
`scratchpad/…/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/`: `dedup-WSA-NSA/kod/etap7_metryka.py`,
`korekty-dat-proweniencja/daty-inne/regula_daty_inne.py`, `weryfikacja/graf_v3_*.py`.
Przy `regula_daty_inne.py` naprawa to jeden wiersz — import ma iść z `daty-agent`, który
leży obok.

**Słownik polszczyzny do kontroli jakości OCR** leży w katalogu tymczasowym sesji
`00639d1a-…`, którego nie ma. Dotyczy wszystkich dziesięciu agentów `ocr-akty`.

**`przypisz_galezie_orzeczen.py`** czyta `stara-baza/baza-lex-migawka-20260914/lex.db`,
a katalogu `stara-baza` w projekcie nie ma.

---

## Stan po sprzątaniu z 15.09.2026

Sprzątanie wyniosło `katalogowanie/`, `weryfikacja/`, `kontrola/`, `bazy/`, `.narzedzia/`
i zawartość `dzienniki/` do `/danaco/kosz/danaco-lex-sprzatanie-20260915`. Wszystko zostało
przywrócone 16.09. Kosz jest pusty.

Skutki, które zostały:

- **576 aktów eli-O bez źródła.** PDF-y skasowane po sprawdzeniu, czy obok leży plik `.txt`,
  bez sprawdzenia, czy ten plik ma treść. Były to skany bez warstwy tekstowej. Lista:
  `zrodla/01-akty-prawne/eli-O-BEZ-TEKSTU.tsv`. Odzyskiwalne wyłącznie z API ELI Sejmu.
- **Bieg autotez Qwen3.5 przerwany** — opis wyżej.
- **Wyciąg tekstu prawa miejscowego przerwany** na 22 540 ze 154 792. Skrypt wznawialny,
  żaden PDF nieskasowany.
