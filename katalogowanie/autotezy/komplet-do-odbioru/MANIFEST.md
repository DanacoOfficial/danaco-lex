# Komplet autotez — do odbioru

Data złożenia: 2026-09-14 (sesja generująca).

## Plik
- `komplet-autotez.jsonl` — **46 967 unikalnych orzeczeń**, jedna teza na orzeczenie, format JSONL (UTF-8), ~105 MB.

## Co to jest
Zdeduplikowany komplet wszystkich autotez wygenerowanych w biegu (stary prompt + prompt v3 + bieg powtórek), z **poprawkami mechanicznymi naniesionymi w miejsce błędnych** (żadnej tezy nie odrzucono).

### Dedup — którą tezę wybrano na orzeczenie
Priorytet źródła: **v3 (paczki 5xxx) > powtórki (9xxx) > stary prompt (0xxx)**, następnie rekord ze statusem `gotowa` i niepustą tezą, dłuższą.

Wejście: 52 250 wierszy → 46 967 unikalnych orzeczeń (15,1 % z 310 485 w paczkach).

## Poprawki naniesione (w miejsce błędnych)
- **odcięcie skrótu aktu z `jednostka_redakcyjna`**: 16 847 rekordów (`art. 481 k.c.` → `art. 481`)
- **uzupełnienie `akt_prawny` ze skrótu**: 608 rekordów
- kanonizacja nazwy aktu + indeks górny (Unicode) + korekta aktu z sygnatury: łącznie **27 654** rekordów oznaczonych `poprawione-po-generacji`
- ślad każdej zmiany jest w polu `poprawki` rekordu (było → jest).

## Flagi jakości (do dalszej obróbki — NIE są odrzuceniem)
| Flaga | Rekordów |
|---|---:|
| cytat-8-wyrazow (przepisany fragment) | 29 927 |
| poza-limitem (długość <500 lub >1100) | 20 279 |
| do-przegladu-recznego | 21 042 |
| jednostka-niezakotwiczona (przepis nie pada w treści) | 10 109 |
| teza-szablonowa (identyczna treść ≥20×) | 7 705 |
| depersonalizacja:oznaczenie-strony | 7 879 |
| depersonalizacja:data | 1 947 |
| json-odzyskany | 1 478 |
| teza-ucieta | 714 |
| depersonalizacja:nazwa-sadu | 685 |
| skrot-aktu-w-jednostce (pozostałe po odcięciu) | 168 |
| brak-pola:jednostka_redakcyjna / akt_prawny / teza | 5 / 2 / 3 |

## Znane ograniczenia (patrz OCENA-PILOTAZU.md)
- **BRAK_PODSTAWY**: model praktycznie nie używał bramki (0 w starym, ~0,3 % w v3) — szablony przedsądowe i „swobodna ocena dowodów" trafiły do zbioru; wychwytywalne flagą `teza-szablonowa`.
- **Przepisywanie**: ~ znaczna część tez ma ciąg ≥8 wyrazów wspólny z orzeczeniem (flaga `cytat-8-wyrazow`).
- **Długość**: część tez poniżej 500 znaków / bez zdania o skutku (flaga `poza-limitem`).
- Materiał nadaje się do dalszej obróbki i przeglądu; nie jest gotowym produktem publikacyjnym bez filtra flag.

## Pola rekordu (najważniejsze)
`danaco_id, sygnatura, organ, data_wyroku, paczka (źródło), status, jednostka_redakcyjna, akt_prawny, teza, liczba_znakow_tezy, flagi, poprawki, model, parametry, wygenerowano`.
