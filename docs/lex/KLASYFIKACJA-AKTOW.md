# Klasyfikacja aktów prawnych — zasada obowiązująca

| | |
|---|---|
| Stan | obowiązuje od 16 września 2026 r. |
| Podstawa | rozstrzygnięcie Operatora z 16 września 2026 r. |
| Zastępuje | własny podział na gałęzie i dziedziny prawa jako podstawę klasyfikacji aktów |

## Zasada

**Klasyfikacja aktu prawnego pochodzi wyłącznie od wydawcy.** Wydawcą jest Kancelaria
Sejmu, która prowadzi urzędowy słownik haseł przedmiotowych i nadaje hasła każdemu
aktowi ogłoszonemu w Dzienniku Ustaw i Monitorze Polskim.

Z tej zasady wynikają trzy zakazy:

1. **Nie wolno zakładać własnych dziedzin prawa ani własnych kodów klasyfikacyjnych.**
   Jeżeli zasób wygląda na źle pokryty, to jest ustalenie o zasobie wydawcy, a nie
   powód do dopisania kategorii.
2. **Nie wolno klasyfikować aktu regułami dopasowanymi do jego tytułu.** Tytuł bywa
   wielotematyczny, niesie nazwę organu i datę, a reguła po nim zawsze jest naszą
   interpretacją, nie ustaleniem wydawcy.
3. **Nie wolno zgadywać klasyfikacji aktu, któremu wydawca jej nie nadał.** Taki akt
   zostaje bez hasła i trafia do `wspolne.kolejka_dziedzin` z powodem
   `brak-hasla-u-wydawcy`.

## Gdzie to leży

| Byt | Miejsce |
|---|---|
| Słownik haseł wydawcy | `wspolne.haslo_przedmiotowe` |
| Przypisanie hasła do aktu (wiele-do-wielu) | `akty.akt_haslo` |
| Ładowarka | dawna `hasla_wydawcy.py` (zdjęta 21.09.2026 razem z warstwą ładowania) |
| Źródło słownika | `https://api.sejm.gov.pl/eli/keywords` |
| Źródło haseł aktu | pole `keywords` metryki `https://api.sejm.gov.pl/eli/acts/<publikator>/<rok>/<pozycja>`, hurtem z `zrodla_biblioteka/akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json` |
| Akty bez klasyfikacji wydawcy | `wspolne.kolejka_dziedzin` |

Nazwa hasła zapisywana jest **dokładnie tak, jak podaje wydawca** — bez poprawiania
pisowni, bez normalizacji, bez skracania i bez scalania haseł podobnych.

Akt ma zwykle kilka haseł, dlatego powiązanie jest relacją wiele-do-wielu, a nie
kolumną. Rozwiązuje to problem aktów wielotematycznych: ustawa zmieniająca naraz
ustawę o VAT i ustawę o akcyzie dostaje oba hasła, a nie jedno „wiodące".

## Co zostało wycofane

| Byt | Stan |
|---|---|
| `wspolne.dziedzina` (73 wpisy) | wycofana jako podstawa podziału aktów; tabela zostaje, bo odwołują się do niej byty orzecznictwa |
| `wspolne.galaz` (10 wpisów) | wycofana jako podstawa podziału **aktów**; nadal obowiązuje dla orzecznictwa (`orzecznictwo.orzeczenie.galaz`, `wspolne.wlasciwosc_rzeczowa`) |
| `akty.akt.drzewo_dziedzina_kod` | wyzerowana, nie wypełniać |
| `klasyfikacja_dziedzin.py` | porzucony 16.09.2026, zdjęty 21.09.2026 — klasyfikacja idzie wyłącznie od wydawcy |
| krok dziedziczenia dziedziny w dawnym `drzewo_aktow.py` | wyłączony, plik zdjęty 21.09.2026 |

Rejestry cofnięcia, pozwalające odwrócić każdą z tych operacji:
`naprawy.przypiecie_dziedzina_20260916`, `naprawy.przypiecie_dziedzina_v2_20260916`,
`naprawy.wycofanie_dziedzina_20260916`, `naprawy.wycofanie_podzialu_wlasnego_20260916`.

## Dlaczego

Bieg 64 przypisał 18 604 akty regułami po tytule i miał na próbce 320 aktów 80 %
trafności. Przebudowa reguł podniosła trafność do zera błędów na próbie 400 aktów,
ale kosztem pokrycia: 40 999 aktów na 164 434, czyli jedna czwarta zasobu. Hasła
wydawcy pokrywają 136 561 aktów, czyli 83 %, są urzędowe i nie wymagają obrony.
Własna reguła, choćby bezbłędna, pozostaje naszym wymysłem — hasło wydawcy nie.

## Wyższe piętra drzewa

Operator oczekuje drzewa `gałąź prawa → dziedzina → rodzaj aktu → akt → jednostka`.
Słownik wydawcy jest **płaski**: `/eli/keywords` zwraca listę 2476 nazw bez grup i bez
nadrzędności, a `/eli/types`, `/eli/statuses` i `/eli/institutions` są tak samo płaskie.
Trzydzieści haseł ma postać nazwy gałęzi (`karne prawo`, `cywilne prawo`, `celne prawo`),
ale niosą je tylko 13 918 akty — 10 % zasobu. **Wyższych pięter drzewa nie da się
wyprowadzić z haseł wydawcy bez naszej interpretacji**, a ta jest zakazana. Poziom
`rodzaj aktu` jest dostępny wprost: `akty.akt.typ` odpowiada słownikowi `/eli/types`.
Decyzja o dwóch najwyższych piętrach należy do Operatora i wymaga wskazania źródła
zewnętrznego — ten dokument jej nie rozstrzyga.

## Stan prawny aktu miejscowego — słownik obowiązujący

Ustalone 16.09.2026 (biegi `stan-miejscowy-20260916`, `-v2-`, `-v3-`; skrypty
`baza/naprawy/37` … `41`). Przeniesione tu 18.09 z `PRAWO-MIEJSCOWE.md`, gdy ten
dokument został zastąpiony przez `ZRODLA-KANALY.md`.

| Wartość `akt_miejscowy.stan_prawny` | Znaczenie | `stan_pewnosc` |
|---|---|---|
| `uchylony` | akt utracił moc | `fakt` albo `wnioskowanie` |
| `zmieniony` | stwierdzono nieważność albo uchylono **część** aktu | `fakt` |
| `nie-podlega` | akt z natury jednorazowy — wykonuje się i wygasa, nikt go nie uchyla (budżet, absolutorium, nadanie nazwy, rozstrzygnięcie nadzoru, wyrok, sprawozdanie) | `natura-aktu` |
| `wchloniety` | akt zmieniający — po wejściu w życie nie ma bytu samodzielnego, jego treść żyje w akcie macierzystym | `natura-aktu` |
| `nieustalony` | nie wiemy — i to jest uczciwa odpowiedź, nie luka do zasypania domysłem | `null` |

`nieustalony` nie może znaczyć naraz „obowiązuje", „wygasł", „nie podlega" i „nie wiemy".
Kolumny `stan_zrodlo` i `stan_pewnosc` mówią, skąd wartość pochodzi; `stan_data` — od kiedy.
