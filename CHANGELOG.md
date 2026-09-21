# Dziennik zmian — Danaco LEX

Ślad zmian trzyma git i ten plik. Katalogu z rejestrami w projekcie nie ma
(decyzja Operatora z 21.09.2026).

## 21.09.2026 — biblioteka źródeł

**Katalog źródeł przemianowany na `zrodla_biblioteka/`** (`zrodla` zostaje jako dowiązanie
zgodności dla żywej usługi e-kancelarii, do zdjęcia po przepisaniu ścieżek w kodzie).
Opis zasad i układu: `zrodla_biblioteka/README.md`.

**Biblioteka ma siedem gałęzi i nic poza nimi**: `akty`, `orzeczenia`,
`interpretacje-podatkowe`, `komentarze`, `linie-orzecznicze`, `wzory-pism`,
`pismiennictwo`. Katalogi publikatorów noszą pełne nazwy (`dziennik-ustaw`,
`monitor-polski`, `dzienniki-urzedowe-wojewodztw`, `dziennik-urzedowy-unii-europejskiej`,
`dzienniki-urzedowe-ministrow`, `dzienniki-urzedowe-urzedow-centralnych`,
`samorzady-zawodowe`); skrót publikatora został w nazwie pliku, bo tam jest oznaczeniem
wydawcy. Przełożenie skrótu na katalog: `baza/nazwy_galezi.py`.

**Metryczka i wersjonowanie w plikach aktów** (naprawa 129): oznaczenie, ELI, tytuł,
nazwa potoczna, skrót, typ, `Status: obowiązujący|uchylony`, daty, liczba nowelizacji,
akty zmieniające, teksty jednolite, numer DanacoLex. Gdy baza statusu nie zna, wiersza
nie ma. Opatrzono 164 411 aktów centralnych, 1 722 370 miejscowych, 108 309 UE,
28 325 resortowych, 11 420 samorządowych.

**Gałęzie kanałowe orzecznictwa rozebrane** (naprawy 124–125): z 59 024 plików
50 843 było kopiami, 2 561 kartami metadanych bez treści, 1 396 plików biblioteki dostało
pełną treść w miejsce karty portalu, 3 456 treść z kanału dołożoną obok własnej,
607 orzeczeń weszło jako nowe pliki.

**Paczki starej bazy rozłożone na pliki** (naprawa 126): przejrzano 3,07 mln rekordów
(korpus, standardyprawa, Portal MS, SN — 30 GB). Dołożono 34 352 orzeczenia,
uzupełniono 3 817 plików o pełną treść; 2,75 mln rekordów biblioteka już miała,
17 297 dotyczy orzeczeń oznaczonych w bazie jako dublety. Odłożono 82 321 rekordów
(sygnatura znana pod inną datą przy innej treści) i 194 524 bez czytelnej sygnatury.
Metryka rekordu korpusu bywa rozjechana z treścią — sygnaturę czyta się z nagłówka
treści i z nazwy pliku źródłowego, nie z pola rekordu.

**Tezy i pisma urzędowe rozdzielone** (naprawa 127): 16 878 pism organów podatkowych
przeniesiono do `interpretacje-podatkowe/<rok>/`, 24 tezy dopisano do plików orzeczeń,
63 orzeczenia założono z tezą jako jedynym materiałem.

**Wyprowadzone z biblioteki** (naprawa 128): kwarantanna (367 754 pliki), półprodukty
i teksty ujednolicone (89 559), indeksy i wykazy Portalu (130), biuletyny SN i
piśmiennictwo otwarte przełożone w obrębie gałęzi `pismiennictwo`.

**Weryfikacja napraw z 16–19.09** (`kontrola/weryfikacja_napraw.py`): na próbie
10 479 par plik sprzed naprawy ↔ plik dzisiejszy — 1 679 lepszych, 3 538 pełniejszych,
1 121 zamierzonych wymian dokumentu, 1 534 bez zmiany, 1 335 krótszych celowo (pozycja
wycięta z pliku zbiorczego), 1 162 bez pary (orzeczenie stało się dubletem).
**Ani jednego przypadku zniszczenia tekstu.** 110 plików oznaczonych początkowo jako
gorsze okazało się skutkiem późniejszego cięcia albo niedoskonałości miernika
(słownikowość spada, gdy naprawa odsłoni nazwiska własne i wyrazy z dywizem).

**Skasowane** (decyzje Operatora z 21.09): `material-odniesienia` (148 983 pliki, 4,4 GB),
wykazy wydawców (`ewidencja/poza-baza`, 7,7 GB), kwarantanna (376 174 pliki, 14 GB),
katalog `ewidencja` w całości. Wszystko poszło do kosza serwera `/danaco/kosz`.
Spis braków biblioteki stoi na trwałe w `zrodla_biblioteka/README.md` — mazowieckiego
(88 269 pozycji) i interpretacji 2022–2025 (71 676) nie dociągamy, bo w godzinę tego
nie da się pobrać.

**Poprawione własne błędy**: jeden plik wszedł do biblioteki pod nazwą z sygnaturą ze
śmieciem (`I_Ns_388_13ć_apelację_…`), a orzeczenie już tam było z pełną treścią i tą
samą tezą — plik zdjęty. Kierunek powiązań w `akty.powiazanie_aktu` odczytany najpierw
odwrotnie, przez co wiersz „Zmieniany przez” był pusty — metryczki nałożone od nowa.

### 21.09.2026, wieczór — pełna weryfikacja projektu

**Zdjęte z projektu** (wszystko do kosza serwera, odwracalne): katalog z rejestrami
`ewidencja` (7,7 GB), kwarantanna (14 GB, 376 174 pliki) — po weryfikacji napraw,
`material-odniesienia` (4,4 GB), wykazy wydawców (7,7 GB), migawka bazy zastanej
z 15.09 (2,9 GB) i migawki Qdranta obejmujące dwie kolekcje z sześciu (1,2 GB),
indeks przejściowy `uslugi/indeksy/lex.sqlite` (3,8 GB), wykazy OCR (25 MB),
dzienniki obcej sesji, bufory `__pycache__`, `.ruff_cache`, `.pytest_cache`.

**Kod**: 138 wykonanych napraw 01–123 (zostają w historii gita), 15 opisów
zakończonych biegów i nieaktualnych planów, `kontrola/orzeczenia-po-normie`,
osiem jednorazowych sprawdzianów w kontroli, `uslugi/repozytorium` (stało na zdjętym
indeksie), `rrf.py` i `pomiar.py` po odrzuconym układzie trzech torów, próby wektorowe
v2 i rozczłonkowane, sześć zdezaktualizowanych ładowaczy, pięć skryptów czyszczenia.

**Przeniesione tam, gdzie należą**: bramka wejścia na produkcję do `produkcja/bramka/`
(wskaźnik trafień i zbiór 149 zapytań), przybory kodu z napraw do `baza/ladowanie/`
i `baza/segmentacja/`, kopie sprzed zmiany i wszystkie wykazy biegów poza projekt
(`baza/miejsca.py`).

**Biblioteka**: tezy zbioru rozłożone na pliki — 518 518 tez już stało w plikach
orzeczeń, 57 012 dopisano, 452 689 dotyczyło orzeczeń, których biblioteka nie ma
(powstały pliki z tezą i jawnym „Treści nie ma u źródła"). Źródła tezowe w JSONL
zdjęte po przepisaniu. Rekordy paczek starej bazy bez sygnatury rozdzielone: tezy
idą do `pismiennictwo/tezy-bez-orzeczenia/<rok>/`, orzeczenia do swoich instancji.

**Stan**: kod, opisy i warstwa produkcyjna to 4,9 MB w projekcie; biblioteka 160 GB,
4,88 mln plików `.txt`; baza i jej kopia 177 GB.

### Zdjęte wcześniej tego dnia

Zacommitowano zaległości z 18–19.09: zdjęcie toru pełnotekstowego z indeksów, usługi
i mostu; sprzątanie po domknięciu źródeł (463 pliki pobierania i 43 stare opisy);
naprawy składu i bazy 59–123 wraz z kontrolą zgodności składu z bazą; pomiar zamknięcia
źródeł.
