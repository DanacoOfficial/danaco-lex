# Graf zmian w prawie miejscowym — która uchwała zmienia którą

| | |
|---|---|
| Stan | zbudowany 17 września 2026 r. |
| Tabela | `prawo_miejscowe_budowa.powiazanie_aktu` |
| Bieg | `zmiany-prawo-miejscowe-20260917` |
| Narzędzie | `baza/segmentacja/lokalne_zmiany_powiazania.py` |

## Po co

Prawo centralne ma oś czasu: jednostka wie, od kiedy do kiedy brzmiała tak,
a nie inaczej, i który akt ją zmienił (2 265 658 brzmień). Prawo miejscowe nie
miało jej wcale — uchwała zmieniająca leżała obok zmienianej jako osobny akt
i nic ich nie łączyło. Tabela powiązań stała pusta, choć **131 531 aktów**
mówi w przedmiocie, że coś zmienia.

## Skąd wskazanie celu

Z treści aktu, nie z przedmiotu. Przedmiot niesie numer i datę zmienianej
uchwały tylko w 9 574 przypadkach; zdanie wprowadzające w treści — „W uchwale
Nr XLVI/296/2022 Rady Gminy Rogowo z dnia 28 grudnia 2022 r. wprowadza się
następujące zmiany" — w znacznie większej części.

## Wynik

| | |
|---|---:|
| aktów zmieniających przejrzanych | 82 354 |
| **powiązań w bazie** | **78 656** |
| bez wskazania celu w treści | 26 851 |
| cel wskazany, ale nie ma go w bazie | 18 941 |
| więcej niż jeden kandydat (odrzucone) | 3 449 |
| akt wskazuje sam siebie (odrzucone) | 724 |

## Dwa sita, które zdjęły 4 210 powiązań

Po biegu sprawdziłem grafu dwoma pytaniami, na które odpowiedź musi być zerowa:

1. **Czy cel jest starszy od zmiany?** 38 powiązań wskazywało uchwałę podjętą
   *później* niż akt, który ją rzekomo zmienia — to niemożliwe.
2. **Czy organ wykonawczy zmienia uchwałę rady?** Burmistrz, wójt, prezydent
   i zarząd nie zmieniają uchwał rady — ich zarządzenia tylko je wykonują
   i powołują w podstawie prawnej. Wzorzec brał to powołanie za cel zmiany.

Oba przypadki zdjęte, razem 4 210 wierszy, do rejestru
`naprawy.powiazania_zdjete_20260917` z powodem. Cofnięcie to wstawienie ich
z powrotem z tego rejestru.

Różnice w nazwie organu wynikające z odmiany („Rady Miasta Wisła" wobec „Rady
Miasta Wisły") zostawiam — to ten sam organ, a nie cudza uchwała.

## Czego ten graf jeszcze nie daje

Powiązanie mówi **że** uchwała A zmienia uchwałę B. Nie mówi jeszcze, **jak** —
do osi czasu na poziomie jednostki redakcyjnej potrzeba wyciągnięcia z treści
poleceń nowelizacyjnych („§ 3 otrzymuje brzmienie", „skreśla się ust. 2")
i nałożenia ich na tekst zmieniany. To następny krok, nie ten.

## Pierwszy pożytek z grafu: stan prawny 22 639 aktów

Akt, który ma nad sobą uchwałę zmieniającą, **jest zmieniony** — to wynika
z samego istnienia powiązania, nie z domysłu. Przepisanie stanu prawnego tam,
gdzie stał „nieustalony", a graf mówi „zmieniony":

| stan prawny | przed | po |
|---|---:|---:|
| nieustalony | 715 395 | **692 756** |
| zmieniony | 10 536 | **33 175** |
| nie-podlega | 516 504 | 516 504 |
| uchylony | 252 442 | 252 442 |
| wchłonięty | 165 589 | 165 589 |

Ruszone wyłącznie akty o stanie `nieustalony`: `uchylony` i `wchłonięty` mówią
więcej niż `zmieniony`, więc ich nie nadpisujemy. Rejestr cofnięcia:
`naprawy.stan_prawny_przed_20260917` ze stanem sprzed zapisu dla każdego aktu.

## Druga rola grafu: uchylenie

Ten sam wzorzec wskazania celu obsługuje uchwały uchylające — uchwała
uchylająca powołuje uchylaną tak samo, jak zmieniająca powołuje zmienianą.
Bieg `uchylenia-prawo-miejscowe-20260917` (`--rola uchyla`):

| | |
|---|---:|
| aktów uchylających przejrzanych | 12 835 |
| **powiązań `uchyla`** | **3 791** |
| bez wskazania celu w treści | 7 914 |
| cel poza bazą | 2 103 |
| więcej niż jeden kandydat (odrzucone) | 208 |

Sprawdzone ręcznie na losowej parze: uchwała Nr XI/65/2020 Rady Gminy Rychliki
z 26 listopada 2020 r. (poz. 4798) niesie w tytule „oraz uchylenia Uchwały
Nr X/55/2020 Rady Gminy Rychliki z dnia 30 października 2020 roku", a wskazany
cel to poz. 4424 — właśnie uchwała Nr X/55/2020 z 30 października 2020 r.
tej samej rady, o tym samym przedmiocie. Powiązanie prawidłowe.

Stan prawny celów: **810 aktów** z `nieustalony`/`zmieniony` na `uchylony`.
Rejestr cofnięcia `naprawy.stan_prawny_uchylony_20260917`.

| stan prawny | po obu biegach |
|---|---:|
| nieustalony | 693 219 |
| nie-podlega | 516 504 |
| uchylony | 253 252 |
| wchłonięty | 165 589 |
| zmieniony | 33 104 |
