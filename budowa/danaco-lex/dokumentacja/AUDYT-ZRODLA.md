# Danaco LEX — audyt podstawy

| | |
|---|---|
| **Dokument** | DL-AU-01 |
| **Status** | ustalenia; podstawa decyzji w częściach B–F |
| **Wersja** | 1.0.0 · 2026-09-03 |
| **Przedmiot** | design view witryny e-kancelaria.app oraz warstwa zastana w `danaco-lex/` |
| **Tryb** | wyłącznie odczyt; żaden plik źródłowy nie został zmieniony |

## 1. Co zastano w katalogu źródłowym

| Plik | Zawartość | Wykorzystanie |
|---|---|---|
| `znak/KSIEGA-ZNAKU.md` | Księga znaku: konstrukcja sygnetu na siatce 64, rama, metryki układów, pole ochronne, tabela wielkości, 12 naruszeń | Dokument nadrzędny; wszystkie wymiary i barwy przeniesione bez zmian |
| `znak/PORTFOLIO.md` | Wykaz plików znaku | Podstawa drzewa doboru konfiguracji |
| `znak/svg/`, `png/`, `pdf/`, `ico/` | Komplet plików znaku w wariantach barwnych i rozmiarowych | Źródło dla nośników; nic nie było przerysowywane |
| `znak/konstrukcja/rys-01 … rys-05` | Rysunki konstrukcyjne | Wzorzec dla rysunków w księdze marki |
| `design/tokeny.css`, `tokeny.json` | Warstwa wspólna z e-kancelaria.app + warstwa własna LEX | Źródło pakietu tokenów; rozszerzone o warstwę trybu ciemnego |
| `design/makieta-odniesienia.html` | Komplet komponentów w skórze rodzinnej | Wzorzec zgodności dla makiet wdrożeniowych |

**Ustalenie.** Warstwa zastana jest spójna i kompletna na poziomie znaku i tokenów.
Braki dotyczą warstw, których księga znaku z założenia nie obejmuje: materiału druku,
okazu kroju, motywu graficznego, ikonografii, kierunku obrazu, tonu głosu oraz
całej warstwy nośników i dokumentacji stylu.

## 2. Rozbiór design view marki siostrzanej

Ekran otwarcia e-kancelaria.app zbudowany jest z pięciu warstw:

1. podstawa `#0C1F14`;
2. fotografia w niskim kluczu, wtopiona, o niskim kryciu;
3. rozświetlenie promieniste w prawym górnym rogu w barwie `#4FA87D`;
4. nagłówek szeryfowy dwutonowy — pierwsza linia krem, druga złoto;
5. zdanie wprowadzające krojem interfejsu i para przycisków: zielony pełny + złoty obrys.

Pod fałdą: pasek dowodów (cztery pozycje), siatka kroków z numerami porządkowymi,
siatka rodzajów spraw (12 kafli), cennik z porównaniem, sekcja bezpieczeństwa, FAQ,
stopka z linkowaniem lokalnym.

**Ustalenie.** Konstrukcja ekranu otwarcia jest przenośna na Danaco LEX bez zmian.
Zmienia się wyłącznie treść fotografii (rozdz. 10 księgi marki) i treść nagłówka.

## 3. Rozdział obietnic

| Wymiar | e-kancelaria.app | Danaco LEX |
|---|---|---|
| Obietnica | analiza sprawy, strategia, gotowe pismo | dostęp do tekstu prawa i odpowiedź złożona ze źródeł |
| Model | opłata jednorazowa | bezpłatnie, bez konta |
| Odbiorca | osoba w sprawie | osoba szukająca przepisu; odbiorca zawodowy |
| Miara sukcesu | wynik sprawy | trafienie w właściwą jednostkę redakcyjną |

**Ustalenie.** Bliźniaczość realizuje się jako tożsama skóra przy rozłącznych treściach.
Skopiowanie ekranu otwarcia byłoby złożeniem obietnicy, której baza nie spełnia.

## 4. Trzy warstwy własności decyzji

| Warstwa | Zakres | Tryb zmiany |
|---|---|---|
| Wspólna | paleta, kroje, promienie, cienie, ruch, siatka, przyciski, pola, nagłówek, stopka | zmiana wymaga zgody obu właścicieli produktów i wydania po obu stronach |
| Rodzinna | znak, deskryptor, nagłówki działów, fotografia, ton głosu, układ ekranu otwarcia | zmiana po stronie produktu, przy zachowaniu konstrukcji |
| Własna LEX | stan prawny, kotwica źródła, wyróżnienie trafienia, oś wersji, gęstość widoku, krój danych | zmiana wyłącznie po stronie Danaco LEX |

**Ustalenie.** Podział jest warunkiem utrzymania bliźniaczości w czasie. Bez niego
rozjazd następuje w ciągu kilku wydań — nie z powodu decyzji projektowych, tylko
z powodu drobnych poprawek wprowadzanych po jednej stronie.

## 5. Luka rynkowa

Osie: dostępność (płatne ↔ bezpłatne) i sposób obsługi zapytania (indeks słów kluczowych
↔ odpowiedź w języku naturalnym z przypisami). Zajęte są trzy pola: publiczne repozytoria
aktów (bezpłatne, indeks), komercyjne systemy abonamentowe (płatne, indeks), asystenci
prawni w abonamencie (płatne, język naturalny).

**Ustalenie.** Pole „bezpłatne + odpowiedź w języku naturalnym z odsyłaczami do jednostek
redakcyjnych” jest nieobsadzone. Wynika z tego wymóg projektowy: skoro produkt jest bezpłatny,
interfejs nie może wyglądać na demonstrację. Stąd krój danych prawnych, gęstość widoku
i mierzony wskaźnik pokrycia źródłami — trzy elementy, które w warstwie wizualnej odróżniają
narzędzie zawodowe od pokazu możliwości.

## 6. Wnioski dla części B–F

1. Znak i tokeny przenosi się bez zmian; rozbudowie podlegają wyłącznie warstwy nieobjęte księgą znaku.
2. Układ ekranu otwarcia jest wspólny; różnicuje treść, nie konstrukcja.
3. Warstwa własna produktu musi być wyodrębniona w tokenach, żeby zmiana marki nie zmieniała
   barwy stanu prawnego „przy okazji”.
4. Fotografia zmienia motyw z alegorii na materię dokumentu.
5. Wszystkie nośniki dziedziczą hierarchię: najpierw zdanie, potem znak, na końcu adres —
   bo komunikat ogłasza dostępność, a nie sprzedaje usługę.
