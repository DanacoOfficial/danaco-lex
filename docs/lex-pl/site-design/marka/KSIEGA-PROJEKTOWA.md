# Danaco — księga projektowa rodziny

| | |
|---|---|
| **Dokument** | DL-KP-01 |
| **Status** | wiążący dla obu produktów rodziny Danaco |
| **Wersja** | 1.0.0 · 2026-09-03 |
| **Docelowe położenie po scaleniu** | `danaco-lex/KSIEGA-PROJEKTOWA.md` (dokument rodzinny, nie produktowy) |
| **Powód powstania** | makieta odniesienia powołuje rozdz. 5 tego dokumentu; dokument nie istniał |
| **Dokumenty podrzędne** | `design/DESIGN-SYSTEM.md`, `design/DESIGN-VIEW.md`, `znak/KSIEGA-ZNAKU.md` |

Dokument obowiązuje **rodzinę**, nie pojedynczy produkt. Rozstrzyga to, co musi być takie
samo w e-kancelaria.app i w Danaco LEX, oraz to, czym wolno się im różnić.

## 1. Marka-dom

Danaco jest marką-domem. Produkty noszą nazwę własną, a adres jest samodzielny.
Zapis `Danaco LEX` — nazwa spółki krojem szeryfowym, nazwa produktu wersalikami —
jest jedyną dopuszczoną formą. Odrzucone: `DanacoLex`, `Danaco Lex`, `danaco lex`.

Drzewo przewiduje miejsce na kolejne produkty bez przebudowy systemu: każdy nowy węzeł
dziedziczy ramę, paletę i kroje, a różnicuje monogram i deskryptor.

## 2. Rozdział obietnic

| Wymiar | e-kancelaria.app | Danaco LEX |
|---|---|---|
| Obietnica | analiza sprawy, strategia, gotowe pismo | dostęp do tekstu prawa i odpowiedź złożona ze źródeł |
| Model | opłata jednorazowa | bezpłatnie, bez konta |
| Odbiorca | osoba w sprawie | osoba szukająca przepisu; odbiorca zawodowy |
| Miara sukcesu | wynik sprawy | trafienie we właściwą jednostkę redakcyjną |

**[NIENEGOCJOWALNE]** Bliźniaczość realizuje się jako **tożsama skóra przy rozłącznych
treściach**. Skopiowanie ekranu otwarcia marki siostrzanej byłoby złożeniem obietnicy,
której baza nie spełnia.

## 3. Konstrukcja znaku rodziny

Wspólne dla obu produktów i nienegocjowalne: pole 64 × 64, rama od (8, 8) do (56, 56)
o promieniu narożnika 3 i linii 2,2, monogram krojem Cormorant Garamond Bold w skali
0,028, złota pierwsza litera.

Różnicujące: litery monogramu (`ek` → `lex`), treść napisu, treść deskryptora,
próg wariantu uproszczonego.

Szczegóły wymiarowe: `znak/KSIEGA-ZNAKU.md`.

## 4. Współwystępowanie znaków

Trzy układy dopuszczone: w rzędzie z separatorem, w kolumnie z podpisem nadrzędnym,
w postaci belki przejścia między witrynami.

**[NIENEGOCJOWALNE]** Zawsze z polem ochronnym obu znaków i **wspólną osią optyczną** —
nie geometryczną. Znaki mają różną długość napisu; wyrównanie do środka pola daje wrażenie
przesunięcia. Wyrównuje się do środka masy sygnetów.

## 5. Komponenty rodzinne

Komponenty poniżej są **wspólne i bez zmian** wobec e-kancelaria.app. Zmiana któregokolwiek
wymaga zgody obu właścicieli produktów i wydania po obu stronach jednocześnie.

| Komponent | Odmiany | Uwaga |
|---|---|---|
| Przycisk | główny (złoty), zielony, obrys, cichy | odmiana główna jest złota — patrz uwaga niżej |
| Pole formularza | spoczynkowe, skupione, błędne, nieaktywne, tylko do odczytu, z podpowiedzią | etykieta zawsze widoczna |
| Karta | płaska, uniesiona, wskazana | |
| Etykieta działu | wersaliki 0,19 em | |
| Nagłówek i stopka serwisu | jeden układ | stopka niesie stałe zastrzeżenie |
| Szkielet ładowania | — | odwzorowuje układ treści docelowej |
| Pojemniki | 1400 / 1600 / 800 px | |
| Siatka | 12 kolumn, moduł 8 px | |

**[REGUŁA] Odmiana główna przycisku jest złota.** W rodzinie działanie główne oznacza
złoto, a zieleń obsługuje działania neutralne. Nazwa odmiany opisuje rolę, nie barwę —
`--glowny`, nie `--zloty`.

Pełny wykaz wartości: `design/tokeny.css`. Pełny inwentarz z warstwami własności:
`DESIGN-SYSTEM.md`, rozdz. 13.

## 6. Co wolno różnicować

| Element | Wspólne | Różnicujące |
|---|---|---|
| Paleta | tak | — |
| Kroje display i interfejsu | tak | — |
| Krój danych prawnych | — | tylko Danaco LEX |
| Siatka i pojemniki | tak | — |
| Znak | konstrukcja | litery, napis, deskryptor |
| Fotografia | krzywa tonalna i sposób wtopienia | motyw |
| Ton głosu | zasady ogólne | rejestr i słownik |
| Komponenty produktowe | — | stan prawny, kotwica, oś wersji, gęstość |

## 7. Tryb zmiany warstwy wspólnej

1. Zgłoszenie zmiany z uzasadnieniem i wskazaniem skutków po obu stronach.
2. Zgoda obu właścicieli produktów.
3. Zmiana w źródle tokenów, nie w wyjściach.
4. Ponowne wytworzenie wyjść i przebieg kontroli po obu stronach.
5. Wydanie równoczesne.

**[NIENEGOCJOWALNE]** Zmiana warstwy wspólnej wprowadzona po jednej stronie jest
rozjazdem rodziny, nawet jeśli wygląda poprawnie na tym jednym produkcie.

## 8. Lista kontrolna rodzinna

1. Nowy nośnik daje się umieścić w macierzy tożsamości bez dopisywania kolumny.
2. Znak w konfiguracji zgodnej z drzewem doboru księgi znaku.
3. Komponent rodzinny użyty bez modyfikacji lokalnej.
4. Zmiana warstwy wspólnej przeszła tryb z rozdz. 7.
5. Zestawienie znaków rodziny z polami ochronnymi i wspólną osią optyczną.
