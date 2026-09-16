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
