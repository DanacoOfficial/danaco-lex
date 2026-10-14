# Pokrycie makiety odniesienia przez warstwę komponentów

| | |
|---|---|
| **Dokument** | DL-PM-01 |
| **Status** | dowód zgodności; warunek bramki etapu 2 |
| **Wzorzec** | `danaco-lex/design/makieta-odniesienia.html` (katalog źródłowy, tylko do odczytu) |
| **Sprawdzane** | `komponenty/komponenty.css` |

Makieta odniesienia mówi wprost: „jeżeli wdrożony ekran wygląda inaczej niż tutaj,
to ekran jest do poprawy". Warstwa komponentów musi więc pokrywać **każdy** komponent
wzorca — inaczej różnica pojawi się dopiero na wdrożeniu.

## 1. Wynik

Wzorzec definiuje **65** klas i atrybutów. Warstwa komponentów ma **95** klas.
Każdy komponent wzorca ma odpowiednik; nadwyżka to komponenty dodane
(znak, zastrzeżenie, wskaźnik pokrycia w wariancie ostrzegawczym, żeton w trzech wielkościach).

## 2. Mapa odpowiedników — komponenty rodzinne

| Makieta odniesienia | Warstwa komponentów |
|---|---|
| `.btn` | `.lx-btn` |
| `.btn-primary` | `.lx-btn--glowny` |
| `.btn-secondary` | `.lx-btn--obrys` |
| `.btn-neutral` | `.lx-btn--zielony` |
| `.btn-ghost` | `.lx-btn--cichy` |
| `.karta`, `.stan-karta`, `.kol` | `.lx-karta` |
| `.eyebrow` | `.lx-etykieta` |
| `.podpis` | `.lx-dane` |
| `.szkielet` | `.lx-szkielet` |
| `.przewin` | warstwa arkusza widoku (pomocnicza, nie komponent) |

## 3. Mapa odpowiedników — komponenty własne Danaco LEX

| Makieta odniesienia | Warstwa komponentów |
|---|---|
| `.stan`, `.uchylony`, `.przyszly`, `.archiwalny`, `.data` | `.lx-stan`, `--uchylony`, `--przyszly`, `--archiwalny`, `__data` |
| `.app`, `.pasek`, `.znak`, `.pole`, `.zeton` | `.lx-powloka`, `.lx-pasek`, `.lx-pasek__znak`, `.lx-omniboks`, `.lx-zeton-daty` |
| `.trzy`, `.naw`, `.grupa`, `.biezaca`, `.glowna`, `.kontekst`, `.stopka` | `.lx-trzy`, `.lx-naw`, `.lx-naw__grupa`, `.lx-naw__pozycja--biezaca`, `.lx-glowna`, `.lx-kontekst`, `.lx-stopka-robocza` |
| `.odp-naglowek`, `.odp-tresc` | `.lx-naglowek--odpowiedz`, `.lx-tresc` |
| `.zrodla`, `.aktywna`, `.nr`, `.sygn`, `.frag` | `.lx-zrodla`, `__pozycja--aktywna`, `__numer`, `__sygnatura`, `__fragment` |
| `.pokrycie`, `.slupki`, `.on` | `.lx-pokrycie`, `__slupki`, `__slupek--pelny` |
| `.jedn`, `.ozn`, `.tresc`, `.wskazana`, `.uchylona` | `.lx-jednostka`, `__oznaczenie`, `__tresc`, `--wskazana`, `--uchylona` |
| `.os`, `.w`, `.belka`, `.teraz` | `.lx-os`, `__wiersz`, `__belka`, `__wiersz--biezaca` |
| `.porownanie` | `.lx-porownanie` |
| `.lista`, `.wiersz`, `.teza`, `.meta` | `.lx-lista`, `__wiersz`, `__teza`, `__meta` |
| `[data-gestosc]` | `[data-gestosc]` — bez zmian |
| `.akt-naglowek`, `.tyt`, `.sygn` | `.lx-akt-naglowek`, `__tytul`, `__sygnatura` |
| `.przelacznik` + `button` | `.lx-przelacznik`, `__opcja` |
| `.pytanie` | `.lx-pytanie` |
| `.dzialania` | `.lx-dzialania` |

## 4. Rozbieżność wykryta i usunięta

Pierwsze porównanie wykazało **odwrócone znaczenie odmian przycisku**: w warstwie
komponentów `--glowny` był zielony, a złoty nosił nazwę `--zloty`. We wzorcu
`btn-primary` jest **złoty**, a zielony to `btn-neutral`.

Nazwa `--zloty` była dodatkowo nazwą od wyglądu, czego zabrania standard DL-CSS-01,
punkt 3. Odmiany przemianowano tak, by odpowiadały wzorcowi jeden do jednego:
`--glowny` (złoty), `--zielony`, `--obrys`, `--cichy`.

## 5. Kontrola maszynowa

```bash
node narzedzia/kontrola-wzorca.js [ścieżka-do-makiety-odniesienia]
```

Skrypt otwiera wzorzec i makiety wdrożeniowe, odczytuje **wyliczone** właściwości
odpowiadających sobie komponentów (barwa, tło, krój, stopień, grubość, promień, wcięcia,
interlinia, wersaliki, światło) i zgłasza różnice. Porównuje 21 par.

Wynik na dzień 2026-09-03: **21 zgodnych, 0 różnic, 0 brakujących**.

Kontrola wykryła i pozwoliła usunąć różnice, których oko nie łapie: stopień żetonu stanu
(10,5 wobec 11 px), stopień przycisku (14 wobec 15 px), krycie tła jednostki wskazanej
(15 % wobec 5 %), wcięcia paska, kolumny kontekstu i karty źródła, oraz interlinię bazową
(1,62 wobec 1,6).

## 6. Usterka wykryta we wzorcu

Przyciski we wzorcu **nie noszą kroju marki**. Reguła `.btn` nie ustawia `font-family`,
więc element `<button>` dziedziczy domyślny krój przeglądarki — na stanowisku kontrolnym
Arial, na innym co innego.

Warstwa komponentów ustawia krój interfejsu wprost i normalizuje interlinię przycisku.
Jest to **poprawka wzorca**, nie odstępstwo od niego; oznaczona w kontroli wraz z uzasadnieniem.

## 7. Odstępstwa świadome

Poza poprawką z punktu 6 kontrola dopuszcza trzy odstępstwa:

| Element | Właściwość | Powód |
|---|---|---|
| Żeton uchylony i archiwalny | barwa treści | pogłębiona po pomiarze par złożonych (4,08 : 1 na kremie) |
| Oznaczenie jednostki, karta źródła, kotwica | stos krojów | wzorzec ma w arkuszu skrócony zapis; wartość wiążąca jest w źródle tokenów |
| Treść jednostki i wyróżnienie trafienia | barwa, stopień, interlinia | wzorzec dziedziczy je z arkusza wystawowego; komponent ustawia wprost wg DESIGN-VIEW rozdz. 9 |

## 8. Odstępstwo świadome: przełącznik

Wzorzec stylizuje opcje przełącznika selektorem typu (`.przelacznik button`).
Warstwa komponentów daje opcji klasę (`.lx-przelacznik__opcja`), bo standard DL-CSS-01
dopuszcza selektory typu wyłącznie z zamkniętego wykazu elementów semantycznych.
Wygląd i zachowanie są identyczne; różnica dotyczy wyłącznie sposobu adresowania.

**Wniosek dla utrzymania:** porównanie z makietą odniesienia wchodzi do bramki etapu 2.
Rozbieżność nazw znaczeniowych nie ujawnia się w żadnym teście wizualnym — ujawnia się
dopiero wtedy, gdy ktoś zbuduje ekran według wzorca, a dostanie inny przycisk.
