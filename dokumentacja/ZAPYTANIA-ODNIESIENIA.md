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
- **Dział prawa w tym zbiorze pochodzi z aktu, nie z bazy.** Własnego podziału na
  dziedziny zakładać nie wolno (`dokumentacja/KLASYFIKACJA-AKTOW.md`): kolumna
  `akty.akt.drzewo_dziedzina_kod` jest pusta celowo — 40 999 przypisań regułami po
  tytule wycofano 16 września. Klasyfikacja aktu pochodzi wyłącznie z haseł
  przedmiotowych wydawcy (`akty.akt_haslo`, 362 516 przypisań do 136 561 aktów,
  czyli 83,0 % zbioru centralnego). Etykieta działu użyta w tym zbiorze służy
  wyłącznie do mierzenia kaskady i nie jest klasyfikacją aktu.
- Akty miejscowe, samorządowe, resortowe i unijne nie są tu reprezentowane —
  zbiór dotyczy prawa powszechnego krajowego.

## Pomiar pierwszy — stan przed wektorowaniem produkcyjnym

Wykonany `kontrola/pomiar_odniesienia.py` na usłudze zapytań (:8713, tor
pełnotekstowy + wektorowy, złożenie wyłączone), wynik w
`kontrola/pomiar-odniesienia.json`:

| miara | wartość |
|---|---|
| trafienie@10 | 0,919 (193 z 210) |
| średnie miejsce trafienia | 1,32 |
| udział wyników z obcego działu prawa | 0,1121 |

Wedle działów: budowlane, handlowe i podatkowe 1,00; karne 0,952; pracy
i wykroczenia 0,929; cywilne 0,893; administracyjne i drogowe 0,857; ochrona
zabytków i środowiskowe 0,786.

Dwa wnioski:

1. **Trafienie jest wysokie, bo zapytanie jest dosłownym fragmentem przepisu.**
   Ta liczba to punkt odniesienia dla kolejnego pomiaru, nie ocena wyszukiwania.
2. **Co dziewiąty wynik pochodzi z innego działu prawa.** To jest dokładnie ta
   wada, którą kaskada filtrów ma zamknąć — i dziś nie ma czym, bo przypisania
   aktów do działów w bazie nie ma. Pomiar daje jej wartość wyjściową: 11,21 %.

## Czy hasła wydawcy udźwigną filtr działu prawa

Pomiar `kontrola/kaskada_po_haslach.py`, wynik w `kontrola/kaskada-po-haslach.json`.
Warunek badany: wynik przechodzi filtr, gdy dzieli z aktem pytania choć jedno
urzędowe hasło przedmiotowe.

| | |
|---|---|
| zapytań bez haseł u wydawcy | 0 z 210 |
| wyników z obcego działu | 224, odciętych 102 (45,5 %) |
| wyników ze swojego działu | 1 683, odciętych 641 (38,1 %) |
| **odpowiedzi prawidłowych odciętych** | **0** |

Trzy wnioski:

1. **Filtr niczego nie psuje.** Żadna z 210 prawidłowych odpowiedzi nie wypadła —
   przepis zawsze dzieli hasło z własnym aktem.
2. **Filtr jest za słaby jako jedyne sito.** Odcina niecałą połowę wyników obcych;
   reszta przechodzi, bo hasła wydawcy bywają szerokie („dokumenty", „opłaty")
   i łączą akty z odległych działów.
3. **I jest za ostry jako sito całościowe.** Odcina 38 % wyników z własnego działu —
   pokrewny przepis z innej ustawy tego samego działu często nie ma wspólnego hasła.

Wniosek dla kaskady: wspólne hasło nadaje się na **premię w porządkowaniu wyników**,
nie na twarde odcięcie. Twarde odcięcie działem prawa wymagałoby klasyfikacji,
której wydawca nie prowadzi, a której sami zakładać nie wolno.
