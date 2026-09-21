---
name: PLAN-PRAC-15-09
opis: Ustalenia architektoniczne z Operatorem 15.09.2026, przejrzane i zaktualizowane 18.09.2026
data: 2026-09-15
zaktualizowany: 2026-09-18
stan: rozdziały 1-3 i 9-10 obowiązują; 4-5 i 13 opisują stan sprzed domknięcia źródeł
---

# Plan prac Danaco LEX — ustalenia 15.09.2026

> **Przegląd z 18.09.2026.** Źródła zostały domknięte (opis:
> `DOMKNIECIE-ZRODEL-20260918.md`), więc część opisów stanu w tym dokumencie
> przestała być prawdziwa. Ustalenia **architektoniczne** stoją bez zmian — i to
> one są tu najcenniejsze. Każdy rozdział ma niżej znacznik aktualności.
> Kolejność dalszych prac: `PRZEKAZANIE-SESJI-20260918.md`.
>
> | Rozdział | Stan na 18.09 |
> |---|---|
> | 1. Postać wektora | **obowiązuje** (jedna poprawka: kolekcja) |
> | 2. Drzewo aktów | **obowiązuje**, 87 330 powiązań w bazie |
> | 3. Słownik aliasów | **gotowe**, 522 warianty |
> | 4. Treść orzeczeń | **nieaktualne** — treść wczytana |
> | 5. Dociąganie orzeczeń | **bezprzedmiotowe** — pobierania wstrzymane |
> | 6-8. Tezy, wektory, karty | **otwarte, bez zmian** |
> | 9. Reguły jakości | **obowiązuje — czytać zawsze** |
> | 10. Wejście na produkcję | **obowiązuje** |
> | 11-12. Podjednostki, naprawy | **otwarte, bez zmian** |
> | 13. Infrastruktura | **wykonane**, jedna poprawka |

Dokument trwały na wypadek utraty sesji.

## 1. Postać wektora przepisu (ROZSTRZYGNIĘTE — OBOWIĄZUJE)

> **Poprawka 18.09:** wektory nazwane ma kolekcja **`lex_przepisy_trzy`**
> (`['akt','numer','tytul']`), a nie `lex_przepisy_v2`. Sprawdzone wprost
> w Qdrancie: `lex_przepisy` (produkcyjna) i `lex_przepisy_v2` mają po jednym
> wektorze bezimiennym. Dowód pomiarowy dla tej postaci:
> `kontrola/wskaznik/TRZY-WEKTORY-20260915.json`.

Kolekcja `lex_przepisy_v2`, klucz punktu = `jednostka.nr` (numer DanacoLex, ten sam co w
`norma_tezy` i `lex_tezy_v1`). **Named vectors — trzy wektory na JEDNYM punkcie**, nie trzy
osobne punkty (to była przyczyna obawy Operatora o śmietnik; jeden punkt z ważoną
kombinacją nie robi śmietnika, trzy osobne punkty robią).

Reguła postaci (wg treści przepisu):
- **Proceduralny** (wchodzi w życie / traci moc / „w ustawie z dnia … wprowadza się zmiany" /
  przepis przejściowy / vacatio legis) → **ZERO wektorów**. W bazie zostaje, osiągalny przez
  repozytorium i drzewo aktów, nie przez wektory.
- **Merytoryczny Z nagłówkiem artykułu** (`jednostka.tytul` niepusty, ~46 tys.) → **3 wektory**:
  `numer` (art. 415), `akt` (nazwa aktu), `tytul` (nagłówek artykułu).
- **Merytoryczny BEZ nagłówka** (~155 tys., większość — polski ustawodawca nie nadaje
  nagłówków artykułom) → **2 wektory**: `numer` + `akt`. NIE generować sztucznego trzeciego,
  NIE urywać treści.

Uwaga terminologiczna: **tytuł aktu** (dokumentu) ma każdy akt → wektor `akt`. **Nagłówek
artykułu** (śródtytuł jednostki, np. `[Odpowiedzialność za szkodę]`) ma ~18% → wektor `tytul`.
Nawiasy `[…]` w LEX/Legalis to dodatek wydawcy, nie tekst urzędowy — u nas (ELI) ich nie ma.

Wektor `akt`: na teraz pełna nazwa aktu; Operator rozważa frazę po „w sprawie/o" — etykiety
zapisują surowe pola do przeliczenia bez ponownego odczytu bazy. **Limit 110 znaków** dotyczył
nagłówka artykułu, nie nazwy aktu — w nowej postaci go nie ma.

Ranking/łączenie: ważona kombinacja (nie OR/max — to robi śmietnik). Regułę łączenia
sprawdzić w `uslugi/zapytania/tory.py` przed liczeniem masowym.

## 2. Drzewo aktów prawnych (OBOWIĄZUJE — 87 330 powiązań w bazie) (SPEC — dokumentacja/DRZEWO-AKTOW-PRAWNYCH.md)

`dziedzina prawa → ustawa macierzysta → satelity (nowelizacje, rozporządzenia, obwieszczenia)`.
Satelita wisi pod ustawą, której dotyczy — nie w śmietniku. W wyszukiwarce „Prawo przewozowe"
→ pozycja 1 ustawa, pozycje 6-7 jej nowelizacje/rozporządzenia.

Odnośnik jest w treści satelity (regularny): „W ustawie z dnia D … (Dz. U. Nr N, poz. P)…" /
„Na podstawie art. X ustawy …". Adres Dz.U. → ELI `DU/ROK/POZ`. Nowa tabela
`akty.powiazanie_aktu` (satelita, macierzysty, rola, pewność). 60 dziedzin już jest,
6067 ustaw macierzystych, ~28 tys. satelitów do przypięcia. Rozwiązuje naraz: śmietnik
wektorowy, dokumenty bez tytułu, repozytorium, ranking.

## 3. Słownik aliasów skrótów (GOTOWE — 522 warianty, potwierdzone 18.09)

`wspolne.alias_skrotu` — 522 warianty dla 201 aktów (kodeksy, „Prawo…", ważne ustawy).
KC = k.c. = k. c. = kc = kodeks cywilny = kodeksu cywilnego → jeden akt_id. To **słownik przy
rozbiorze zapytania**, nie wektor (model nie wie, że KC=kodeks cywilny). Wpięcie do
`uslugi/zapytania/skroty.py` opisane, do wdrożenia przez przedsionek.

## 4. Treść orzeczeń (NIEAKTUALNE — wczytane)

> **Stan na 18.09:** treść ma **2 860 108 orzeczeń**, bez treści zostało
> **10 704**. Zdanie niżej („kolumna `tresc` była pusta we wszystkich 2,87 mln")
> opisuje stan z 15.09 i już nie obowiązuje. Z tych 10 704 część to orzeczenia,
> którym 18.09 zdjęto treść, bo zamiast wyroku miały stronę blokady Cloudflare
> (rejestr: `naprawy.smieci_cloudflare_20260918`).

### Opis pierwotny (15.09)

Wczytanie z korpusu `zrodla/orzecznictwo/korpus` (8,5 GB, pokrycie 94,9%) narzędziem
`orzeczenia_wykaz.py --tryb wstaw --tylko-tresc`. Kolumna `tresc` była pusta we wszystkich
2,87 mln — wykaz ładowano z `--bez-tresci`. To zaległość wczytania, nie brak materiału.

## 5. Dociąganie orzeczeń (BEZPRZEDMIOTOWE — pobierania wstrzymane 18.09)

> **Nie wznawiać bez wyraźnego polecenia Operatora.** 18.09 wstrzymano wszystkie
> pobierania i skasowano skrypty pobierające — lokalnie i na trzech VPS-ach.
> Cel „3,2 mln" jest nieaktualny. Wiedza niżej (blokada CBOSA w `robots.txt`,
> wyczerpanie Portalu MS) zostaje wartościowa, gdyby Operator wrócił do tematu.

### Opis pierwotny (15.09)

Cel 3,2 mln. Jedyna duża luka: **CBOSA WSA+NSA 2021-2026 ≈ 543 tys.** z pełną treścią (baza
urywa się na 2020). Sądy powszechne (SN/SA/SO/SR) wyczerpane — Portal MS to sufit, nowych ~208.
**Przeszkoda: `orzeczenia.nsa.gov.pl/robots.txt` zakazuje trasy /cbo/search.** Potrzebny legalny
kanał: wniosek do NSA / ustawa o ponownym wykorzystywaniu ISP / oficjalny eksport. Nie obchodzić
robots. Pozostałe źródła (KIO starsze, TSUE, TK, ETPCz) razem ~15-25 tys.

## 6. Tezy dla orzeczeń (paczki GOTOWE, generowanie czeka)

908 tys. tez na 2,87 mln orzeczeń; 2,03 mln bez tezy. Generowanie na podach po wczytaniu
treści. Paczki: 1000 × 100 orzeczeń, **miks 4 szczebli** (rejonowy/okręgowy/apelacyjny/najwyższy)
w każdej paczce i w każdej połowie po 50 (pod oddaje po 50). Wykaz w `zrodla/wyciag/tezy-paczki/`.
„Najwyższy" = SN+NSA (do potwierdzenia, czy sam SN).

## 7. Wektory tez i orzeczeń

`lex_tezy_v1` (klucz=nr tezy) — 894 268 etykiet gotowych, liczenie na CPU ~11h albo karty.
Wektory orzeczeń — DOPIERO po wczytaniu treści (bez treści to tor sygnaturowy, nie wektorowy).

## 8. Karty RunPod (czeka na zgodę na wydatek)

Klucz w `bazy-danych/sekrety/produkcja/DANACO_RUNPOD_API_KEY` (rotowany, stary ujawniony w czacie).
6× L40S, 3126 wektorów/s → cała robota ~30 min zamiast ~27h CPU. Poza serwer idą etykiety
(jawne teksty prawa). **Jedno ujście do Qdranta po naszej stronie** (Qdrant tylko na 127.0.0.1;
pody odsyłają pliki przez SSH). Bez zgody na wydatek+wysyłkę — liczymy na CPU.

## 9. Reguły jakości (OBOWIĄZUJE — czytać zawsze)

> **Potwierdzone własnym błędem 18.09.** Reguła „poprawka, po której miara NIE
> drgnęła, jest podejrzana" zadziałała co do joty: czyszczenie treści zgłosiło
> „znalezione 1 411, poprawione 1 410" i zostało ogłoszone jako zamknięte.
> Ta jedna sztuka różnicy była sygnałem, że wzorzec obejmuje tylko cudzysłowy
> proste, a Word wstawia drukarskie. Właściwy wynik: osiem plików, siedem
> oczyszczonych, ósmy celowo nietknięty (prawidłowy tekst angielski).

Dziś 10+ „luk" okazało się wadami POMIARU, nie danych. Reguły:
- Miara stanu nie może stać na adnotacji opisującej decyzję (nazwa powodu odrzutu, `najlepszy_tekst`,
  `brak-w-eli` — to notatki o decyzji, nie stan). Pytać bazę o byt, sprawdzać próbką.
- Bramka porównuje KIERUNEK, nie odległość: spadek = czerwony, wzrost = informacja (nie odrzucać
  tygodni z dużym napływem materiału).
- Poprawka, po której miara NIE drgnęła, jest podejrzana (poprawiono nie to, albo miara zła).
- Liczba bez rozkładu po typie bytu nie wystarcza do decyzji o zakresie (odróżnia pracę od pozoru).
- Każda bramka ma zestaw kontrolny o znanym wyniku; 100% na kontrolnym przy wzroście = żółty,
  decyzja człowieka. Adnotacja ma nosić datę i bieg powstania.
- Liczba policzona dwa razy niezależnie, zanim oprze się na niej decyzja.

## 10. Wejście na produkcję (model Vercela)

Robocze → przedsionek → produkcja. Wejście = **przestawienie wskaźnika, nie przepisanie danych**:
alias Qdranta (jednym żądaniem), przemianowanie schematów PG w jednej transakcji. Poprzednie
pokolenie zostaje jako droga odwrotu (cofnięcie w sekundy, nie odtwarzanie z migawki).
Silnik synchronizacji `produkcja/silniki/synchronizacja.py`: advisory-lock, migawka jako twarda
bramka, retencja 1 pokolenie, odmowa gdy usługa czyta kolekcję po nazwie a nie przez alias.
**Warunek przed swapem: wskaźnik trafień nowej kolekcji ≥ starej** (`kontrola/wskaznik_trafien.py`,
zbiór zapytań `kontrola/wskaznik/zapytania-D.jsonl`, 149 zapytań z rozstrzygniętym wzorcem).

> **Uwaga 18.09:** katalog `kontrola/` został omyłkowo skasowany przy sprzątaniu
> projektu i **odzyskany z kosza tego samego dnia** — wróciły narzędzia (27 plików),
> zbiór zapytań i 18 pomiarów decyzyjnych. Zrzuty pomiarowe (55 MB) zostały w koszu
> świadomie. Bez `wskaznik_trafien.py` nie da się spełnić warunku wejścia na
> produkcję, więc **tego katalogu nie kasować**. Usługa dziś czyta `lex_przepisy` po nazwie — przełączyć na alias `przepisy`
PRZED swapem (osobno, dziś bez skutku bo alias=ta sama kolekcja).

## 11. Podjednostki ust/pkt/lit (W TOKU)

Wyodrębnienie z cięcia brzmień art/par po znacznikach (§, „N)", „a)"). 193 tys. w mocy.
Decyzja Operatora: NIE scalać N6, ciąć z brzmień. Do wyszukiwania — nowy poziom adresowania,
potwierdzenie Operatora czy wchodzą do wektorów.

## 12. Naprawy danych (W TOKU)

- MacCE: teksty zdekodowane źle (MacCE jako Latin-1), naprawa `mac_latin2`→UTF-8 z kopią cofnięcia.
- Typ aktu: `typ='Rozporządzenie'` a treść „USTAWA" — poprawka typu, wpływa na cięcie i drzewo.
- Orzeczenia TK w `akty.akt` (1865) — wada modelu, przenieść do orzecznictwa (osobne zadanie).

## 13. Infrastruktura (ZROBIONE 15.09 — jedna poprawka 18.09)

- Wszystkie dane danaco-lex pod `/danaco/projekty/danaco-lex/bazy-danych/` (PG, Qdrant, sekrety,
  WAL, migawki). Kontekst serwera w `~/.claude/kontekst`, CLAUDE.md serwera w `~/.claude/`.
- Kopia+migawka sprawdzona odtworzeniem (`bazy-danych/lex-migawka`).
- Przycinanie WAL: dziś działa jako skrypt `produkcja/silniki/przycinaj_wal.sh`
  (stan sprawdzony 18.09), nie jako jednostka systemd.
- BRAK kopii poza serwerem — jedyna kopia na tym samym dysku co baza.
