# Katalog plików warstwy `katalogowanie/`

Opis każdego pliku kodu i dokumentacji w `/danaco/projekty/danaco-lex/katalogowanie`
(131 plików z rozszerzeniami .py, .sh, .sql, .md; katalogi `__pycache__` pominięte).
Pliki danych opisane zbiorczo w rozdziale „Dane" na końcu.

Stan sprawdzeń wykonanych na potrzeby tego opisu: kolekcje w Qdrancie to `lex_akty`,
`lex_przepisy`, `lex_przepisy_rozczl`, `lex_przepisy_trzy`, `lex_przepisy_v2`,
`lex_tezy_v1`, `lex_tezy_v3`. W bazie `lex` stoją wypełnione schematy `akty`,
`orzecznictwo`, `orzecznictwo_budowa`, `pismiennictwo`, `wspolne` oraz `naprawy`
(m.in. `pismiennictwo.autoteza` 67 532 wiersze, `pismiennictwo.teza` 918 622,
`orzecznictwo.orzeczenie` 2 875 140). Powiązania każdego pliku z żywym wynikiem
odnotowane są w jego akapicie.

Uwaga ogólna do werdyktów: znaczna część tego katalogu to kod jednorazowych biegów,
których wynik albo stoi w bazie i w Qdrancie, albo bieg został przerwany i nie jest
domknięty. Takie pliki nie są „do usunięcia" — są jedyną dokumentacją tego, jak
powstały dane produkcyjne, i jedyną drogą do wznowienia biegu.

## Autotezy — warstwa nadrzędna

**`autotezy/PROPOZYCJA-PROMPT-v2.md` (32 linie).** Przeczytany w całości. Jest to notatka
decyzyjna dla Operatora z propozycjami zmian promptu systemowego do generowania autotez.
Wylicza wady pilotażu (szablon art. 233 § 1 k.p.c. w 26,9 % tez, martwa bramka
`BRAK_PODSTAWY`, 52,9 % tez z ośmiowyrazowym cytatem z orzeczenia) i proponuje sześć
konkretnych zmian promptu: zamkniętą listę wyzwalaczy odmowy, krok kontrolny zakotwiczenia
jednostki redakcyjnej w treści, regułę doboru gałęzi po sygnaturze, próg cytatu obniżony
z ośmiu do sześciu wyrazów, dodatkowe pole JSON `skutek_prawny` oraz jednostkę redakcyjną
bez skrótu aktu. Mechanizm jest czysto redakcyjny: dokument nie zmienia `prompt_systemowy.txt`,
bo Operator podał go dosłownie, i wyraźnie odnotowuje, co już wdrożono bez zmiany promptu
(flagi `teza-szablonowa` i `skrot-aktu-w-jednostce` w `popraw_tezy.py`). Autor:
DanacoGroup, 2026-09-15, w ramach rewizji „Domknięcie luk źródeł"; przeniesiony tu rewizją
porządkującą katalog. Potrzebny jako zapis nierozstrzygniętej decyzji — rekomendacja
powtórzenia pilotażu na jednej paczce z promptem v2 nie została wykonana. Nie do usunięcia:
to otwarty wniosek do Operatora, a opisane w nim flagi stoją w działającym kodzie.
