# Danaco LEX — identyfikacja, system projektowy i design view

| | |
|---|---|
| **Produkt** | Danaco LEX — bezpłatna baza polskiego prawa z wyszukiwarką typu RAG |
| **Relacja** | witryna bliźniacza obok `e-kancelaria.app`, tożsame rozwiązania wizualne |
| **Zakres** | księga marki, system projektowy z generatorem tokenów, design view, wzorce produktowe, materiały reklamowe i identyfikacyjne, dokumentacja odbiorowa |
| **Wersja** | 1.1.0 · 2026-09-03 |
| **Kontrola** | `sh narzedzia/bramka.sh` — 18 etapów, kod 0 |

## Układ katalogu

Struktura trzyma konwencję zastaną w tym katalogu: nazwy folderów i plików małymi
literami z myślnikiem, dokumenty normatywne WIELKIMI LITERAMI, pliki wytwarzane
maszynowo w podkatalogu `wyjscie/` obok generatora.

```
danaco-lex/
├── znak/            konstrukcja i pliki produkcyjne znaku  (zastane + ikony)
├── marka/           księga marki, ton głosu, brief zdjęciowy
├── design/          tokeny, komponenty, dokumenty systemu, makiety
├── materialy/       generatory i pliki produkcyjne nośników
├── dokumentacja/    audyty, dziennik decyzji, protokół odbioru
└── narzedzia/       bramka kontrolna i kontrole składowe
```

| Katalog | Zawartość | Stan |
|---|---|---|
| `znak/` | **zastane**: `KSIEGA-ZNAKU.md`, `PORTFOLIO.md`, `svg/`, `png/`, `pdf/`, `ico/`, `konstrukcja/` — 127 plików bez zmian | nietknięte |
| `znak/ikony/` | zestaw 49 znaków interfejsu: `svg/`, `sprite.svg`, `WYKAZ.md`, `WYKAZ.json`, `arkusz.html`, generator | nowe |
| `marka/` | księga marki DL-KM-01 (12 rozdziałów), `KSIEGA-PROJEKTOWA.md` (dokument rodzinny), `TON-GLOSU.md` z katalogiem 40 komunikatów, `BRIEF-ZDJECIOWY.md` | nowe |
| `design/` | **zastane**: `makieta-odniesienia.html`, `tokeny.css`, `tokeny.json`. **Nowe**: `DESIGN-SYSTEM.md`, `DESIGN-VIEW.md`, `STANDARD-CSS.md`, `POKRYCIE-MAKIETY.md`, `WZORCE-PRODUKTOWE.md`, `system/`, `makiety/` | uzupełnione |
| `design/system/` | źródło tokenów (151 pozycji), generator sześciu wyjść, warstwa komponentów, kontrola rozjazdu | nowe |
| `design/makiety/` | trzynaście ekranów złożonych wyłącznie z klas warstwy komponentów, w tym D-12 z powłoką osadzoną w trzech szerokościach | nowe |
| `materialy/` | 17 formatów nośników × 3 wyjścia, seria 30 postów × 2 formaty, sygnał wideo z klatkami kluczowymi, `SPECYFIKACJA.md` | nowe |
| `dokumentacja/` | `karta-kierunkowa.html`, audyt źródła, audyt dostępności, braki w źródle, dziennik decyzji (32 pozycje), kontrola źródeł, protokół odbioru, wpływ na portfolio znaku | nowe |
| `narzedzia/` | bramka, 16 kontroli składowych oraz narzędzia wytwórcze: zdjęcie kafla ze znaku, przerysowanie pochodnych znaku i opakowania dokumentów | nowe |

## Bramka kontrolna

```bash
npm install axe-core playwright-core --no-save
python3 materialy/narzedzia/pobierz-kroje.py     # jednorazowo
sh narzedzia/bramka.sh          # źródło = ten katalog (domyślnie)
```

Dziesięć etapów; kod `0` tylko wtedy, gdy przechodzą wszystkie:

| Etap | Co sprawdza |
|---|---|
| 1 | wytworzenie sześciu wyjść z jednego źródła tokenów + pomiar kontrastu |
| 2 | rozjazd wyjść wobec źródła, literały barwy, standard `DL-CSS-01` |
| 3 | każde odwołanie `var(--x)` ma deklarację |
| 4 | przełomy układu: literały w CSS zgodne z tokenami, preset i dokumenty komplet; **zmierzona** miara wiersza z zapasem przy każdym przełomie |
| 5 | każdy odsyłacz trafia w istniejący rozdział |
| 6 | zgodność z makietą odniesienia — 21 par komponentów |
| 7 | znak: trzy warianty sygnetu odtwarzają wzorzec, oś układu pionowego na osi sygnetu (regres zatrzymuje bramkę) |
| 8 | pochodne: każdy PNG odtwarza swój plik SVG, każdy PDF nośnika ma wymiar strony zgodny ze swoim SVG |
| 9 | spady: wymiar pliku = netto + 2 × spad z wykazu formatów |
| 10 | pola bezpieczne: treść nośnika nie wchodzi w pole spadu ani w strefę martwą |
| 11 | kolizje: żadne dwie grupy treści nośnika na siebie nie nachodzą |
| 12 | odtwarzalność: dwa przebiegi generatorów, 191 plików bajt po bajcie |
| 13 | jedno źródło ikon — żaden dokument nie rysuje ikony poza zestawem |
| 14 | liczby deklarowane w dokumentach zgadzają się ze zbiorem |
| 15 | sformułowania zabronione i katalog komunikatów |
| 16 | barwa dla druku: wzorce Pantone, brak receptur procesowych, zgodność księgi ze specyfikacją |
| 17 | opakowania dokumentów zgodne ze swoimi fragmentami |
| 18 | dostępność WCAG 2.1 AA — kod 1 na naruszenie poza baseline |

Pełny przebieg trwa kilka minut: etap 12 uruchamia generatory dwukrotnie i przelicza
komplet nośników, z billboardem 6000 × 3000 włącznie.

Po scaleniu ze zbiorem zastanym źródłem plików wzorcowych jest **ten sam katalog**,
więc bramka i kontrole składowe nie wymagają żadnego argumentu. Ścieżkę podaje się
tylko wtedy, gdy pakiet leży osobno od zbioru zastanego.


### Kontrole składowe

```bash
python3 design/system/narzedzia/generuj.py          # wyjścia tokenów
python3 design/system/narzedzia/kontrola.py         # rozjazd i standard CSS
python3 narzedzia/kontrola-tokenow-w-uzyciu.py      # odwołania var(--x)
python3 narzedzia/kontrola-przelomow.py             # przełomy układu
node    narzedzia/kontrola-miary.js                 # miara wiersza wobec przełomów
python3 narzedzia/kontrola-odsylaczy.py             # odsyłacze do rozdziałów
node    narzedzia/kontrola-wzorca.js                # zgodność z odniesieniem
python3 narzedzia/kontrola-znaku.py                 # znak wobec plików wzorcowych
python3 narzedzia/kontrola-odtwarzalnosci.py        # powtarzalność bajt po bajcie
python3 narzedzia/kontrola-portfolio.py             # PNG wobec SVG + wymiary stron PDF
python3 narzedzia/kontrola-spadow.py                # spady wobec wykazu formatów
python3 narzedzia/kontrola-pol.py                   # pola bezpieczne nośników
python3 narzedzia/kontrola-kolizji.py               # nachodzenie treści
python3 narzedzia/kontrola-liczb.py                 # liczby w prozie wobec zbioru
python3 narzedzia/kontrola-ikon.py                  # jedno źródło ikon
python3 narzedzia/kontrola-jezyka.py                # język komunikatów
node    narzedzia/audyt-dostepnosci.js              # WCAG 2.1 AA
```

## Hierarchia dokumentów

1. `znak/KSIEGA-ZNAKU.md` — dokument nadrzędny; rozstrzyga w sprawach wymiarów,
   barw i metryk znaku.
2. `marka/` — rozstrzyga w sprawach, których dokument nadrzędny nie obejmuje.
3. `design/` — rozstrzyga w sprawach wartości używanych w kodzie.
4. Pozostałe katalogi stosują się do trzech powyższych i nie wprowadzają własnych wartości.

## Co zostało dopisane do zastanego zbioru

Przegląd wykazał sieć powołań prowadzących do dokumentów, których w katalogu nie było:
`makieta-odniesienia.html` odsyła do `DESIGN-VIEW.md` w pięciu miejscach po numerze
rozdziału, `KSIEGA-ZNAKU.md` wskazuje `DESIGN-SYSTEM.md` jako dokument nadrzędny,
a podpis sekcji „Komponenty rodzinne" powołuje `KSIEGA-PROJEKTOWA.md`. Trzy dokumenty
zostały napisane z numeracją wymuszoną przez te odsyłacze. Rozbiór w
`dokumentacja/BRAKI-W-ZRODLE.md`.

## Zastane pliki

Do 3 września żaden ze **130 plików zastanych** nie był zmieniany ani nadpisywany:
pakiet dopisywał wyłącznie nowe gałęzie obok. Ten stan pozostaje w mocy dla wszystkiego
poza znakiem — `design/tokeny.css`, `design/tokeny.json`, warstwa mono znaku, rysunki
konstrukcyjne, ikony PWA/iOS, favicon — te pliki są **nietknięte**. Warstwa tokenów
pakietu leży obok, w `design/system/zrodlo/`, i zastaną warstwę rozszerza, a nie
zastępuje — rozjazd między nimi pilnuje etap 2 bramki.

**Wyjątek — na wyraźne polecenie zleceniodawcy (3 września):** zmienione zostały pliki
znaku objęte dwiema decyzjami — zdjęciem kafla (11 plików SVG barwnych + ich pochodne)
i korektą osi układu pionowego (6 plików SVG + pochodne). To jedyne pliki zastane, które
pakiet zmienił, i tylko dlatego, że zleceniodawca tego zażądał; rozpisuje je
`dokumentacja/WPLYW-NA-PORTFOLIO.md`. Każdy przerysowany PNG odtwarza swój SVG co do
bajtu, wymiary stron PDF bez zmian.

Dowód nienaruszalności pozostałych plików w `dokumentacja/KONTROLA-ZRODEL.md`: czasy
modyfikacji plików nietkniętych mieszczą się w przedziale sprzed rozpoczęcia pracy,
a pliki dopisane i przerysowane mają czasy z chwili zapisu. Dziesięć plików dopisanych
pobrano z katalogu z powrotem i porównano sumami SHA-256 — dziesięć z dziesięciu
identycznych; pięć plików znaku po zmianie również pobrano i potwierdzono ich zgodność
z wersjami wzorcowymi.

Decyzja o zdjęciu kafla została **wykonana** (zleceniodawca, 3 września):
`dokumentacja/WPLYW-NA-PORTFOLIO.md` (wersja 2.0.0) rozpisuje ją plik po pliku.
Wersja bez kafla jest podstawowa (`sygnet.svg`), wersja z kaflem zachowana jako
`sygnet-kafel.svg` dla sześciu nośników, które pola przezroczystego nie przyjmują
(PWA, iOS, awatary, favicon). Rama na jasnym tle w złocie ciemnym `#8C6F2D`
(kontrast 4,20 : 1). Przy okazji poprawiono oś układu pionowego (napis i deskryptor
na osi sygnetu). Przerysowano komplet pochodnych; każdy PNG odtwarza swój SVG co do bajtu.
