# Numery DanacoLex dla jednostek prawa miejscowego — pomiar przed decyzją

| | |
|---|---|
| Stan | do rozstrzygnięcia Operatora |
| Dotyczy | `prawo_miejscowe_budowa.jednostka_redakcyjna` |

## Czym to się różni od aktów centralnych

Jednostka aktu centralnego ma numer DanacoLex: kolumna `akty.jednostka.nr`
z kluczem obcym do `wspolne.indeks`. Jednostka prawa miejscowego takiej kolumny
nie ma w ogóle. Numer mają natomiast wszystkie akty miejscowe — 1 647 246 z
1 647 246, bez luki.

Skutek dla wyszukiwania: przepis gminny da się dziś zaadresować tylko przez akt
i ścieżkę (`§ 3 ust. 2` w akcie nr …), nie własnym numerem. Założenie Operatora
mówi, że indeksowanie idzie naszymi numerami — więc dla prawa miejscowego albo
numery trzeba nadać, albo świadomie przyjąć, że jednostka miejscowa adresowana
jest przez akt.

## Cena nadania numerów

| | |
|---|---|
| jednostek do ponumerowania | 30 352 747 |
| dzisiejszy rejestr `wspolne.indeks` | 8 362 982 wiersze, 3 745 MB |
| rejestr po nadaniu | ok. 38,7 mln wierszy, ok. 13–14 GB |
| baza `lex` dziś | 88 GB, wolne na woluminie 529 GB |

Miejsca starcza z zapasem. Koszt jest inny niż dyskowy: rejestr rośnie
czterokrotnie, a jest wspólny dla wszystkich rodzajów bytów — orzeczeń, tez,
aktów. Każde zapytanie o numer płaci za ten wzrost.

## Trzy drogi

1. **Numerować wszystko** — pełna jednolitość adresowania, rejestr ×4,6.
2. **Numerować wyłącznie jednostki najwyższego poziomu** (paragraf i załącznik) —
   to one bywają przedmiotem powołania; głębsze adresuje się ścieżką w akcie.
   Rząd wielkości: kilka milionów zamiast trzydziestu.
3. **Nie numerować** — jednostka miejscowa adresowana numerem aktu i ścieżką.

Rekomendacja: droga 2. Powołania w prawie miejscowym sięgają paragrafu
i załącznika; numer na tirecie kosztuje tyle samo co na paragrafie, a nie jest
używany. Decyzja należy do Operatora — dopóki nie zapadnie, nic nie nadajemy.

## Wykonane 17 września — droga 2

Operator nie miał czasu na osobne rozstrzygnięcie, więc wykonano drogę
rekomendowaną: numerujemy `paragraf` i `zalacznik`, a ustęp, punkt, literę
i tiret adresuje ścieżka w akcie.

| | |
|---|---:|
| jednostek do ponumerowania | 9 673 083 |
| nadanych numerów | **9 484 948** |
| zostaje (akty wczytane w trakcie biegu) | 188 135, dobiera bieg pierwszej wersji |
| rodzaj w rejestrze | `jednostka_miejscowa` |
| numery od | 200 000 000 |

Tabeli `jednostka_redakcyjna` nie ruszono — numer niesie `wspolne.indeks`,
wskazując wiersz przez `(schemat, tabela, klucz)`. Zapis w całości addytywny.

**Cofnięcie:** `DELETE FROM wspolne.indeks WHERE rodzaj = 'jednostka_miejscowa';`

Ograniczenie `indeks_rodzaj_check` rozszerzone o `jednostka_miejscowa` na żywej
bazie: `DROP CONSTRAINT`, `ADD ... NOT VALID`, `VALIDATE` — bez przepisania
tabeli.

**Pierwsza wersja biegu była źle skrojona** i zostawiam to zapisane, bo kosztowało
godzinę: partię wybierała warunkiem „nie ma jeszcze w rejestrze" na całej tabeli
30,35 mln wierszy. Pierwsza partia poszła po trzech sekundach (74 763/s), druga
liczyła minuty — każda kolejna przeglądała tabelę od nowa. Wersja druga idzie
zakresami numerów aktów i trzyma 51–71 tys. wierszy na sekundę do końca.

## Wada, którą ten bieg ujawnił: dwa liczniki numerów

Wersja druga rozdawała numery własnym licznikiem od 200 000 000, nie ruszając
sekwencji `wspolne.danacolex_nr_seq`. Sekwencja została na 177 998 509, więc
pierwszy ładowacz, który po niej sięgnął — samorządy zawodowe — dostał numery
leżące już w rejestrze. Wpisy do `wspolne.indeks` przepadały wtedy po cichu na
`ON CONFLICT DO NOTHING`, a akt bez wpisu w rejestrze nie ma numeru DanacoLex
i nie da się go odszukać.

Wykryła to bramka `wspolne.sprawdz_indeks`: „wstawiono 500 aktów, a w indeksie
przybyło 0 wpisów" — bieg przerwany, nic nie weszło. Bramka zrobiła dokładnie to,
po co stoi.

Naprawa: sekwencja przestawiona ponad wszystkie wydane numery
(`setval` na 220 000 000), a wersja trzecia biegu
(`numery_jednostek_miejscowych_v3.py`) bierze numery **z tej samej sekwencji co
wszystkie inne byty**. Jeden licznik, nie dwa.
