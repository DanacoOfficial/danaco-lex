# Zbiór odniesienia: 210 zapytań o znanej odpowiedzi

Operator postawił warunek: zanim ruszy wektorowanie, ma stać zbiór zapytań, na
których widać, czy wyszukiwanie trafia. Zbiór leży w
`kontrola/zapytania-odniesienia.tsv`, buduje go `kontrola/zapytania_odniesienia.py`.

## Co zawiera

210 zapytań z piętnastu aktów, po 14 z każdego, w jedenastu działach prawa:
karne 42, cywilne 28, podatkowe 28, po 14 — administracyjne, budowlane, drogowe,
handlowe, ochrona zabytków, pracy, środowiskowe, wykroczenia.

Kolumny: dział prawa, treść zapytania, numer DanacoLex jednostki (odpowiedź),
numer DanacoLex aktu, oznaczenie przepisu, tytuł aktu, ELI.

## Jak się nim mierzy

Dwie miary, obie na numerach DanacoLex, nie na tekście:

1. **Trafienie** — czy oczekiwana jednostka jest w pierwszej dziesiątce wyników.
2. **Czystość kaskady** — ile wyników pochodzi spoza działu prawa zapytania.
   To jest miara wprost z warunku Operatora: pytanie z prawa karnego nie ma prawa
   zwrócić przepisu cywilnego.

Pomiar wykonuje się dwa razy: na wyszukiwaniu bez wektorów i po wektorowaniu.
Bez pierwszego pomiaru drugi nic nie znaczy.

## Czego ten zbiór nie mierzy

- **Zapytanie jest fragmentem przepisu**, nie pytaniem laika. Dopasowanie
  dosłowne wypada tu lepiej, niż wypadnie w rzeczywistym ruchu. Zbiór mierzy więc
  dolną granicę trudności — nie górną.
- **Dział prawa pochodzi z aktu, nie z bazy.** Kolumna `akty.akt.drzewo_dziedzina_kod`
  jest pusta dla wszystkich 164 434 aktów centralnych, a `wspolne.dziedzina_akt_sygnal`
  ma 92 wiersze. Filtr „rodzaj aktu → dział prawa" nie ma dziś na czym stanąć
  poza kodeksami. To pozycja otwarta, nie wada zbioru.
- Akty miejscowe, samorządowe, resortowe i unijne nie są tu reprezentowane —
  zbiór dotyczy prawa powszechnego krajowego.
