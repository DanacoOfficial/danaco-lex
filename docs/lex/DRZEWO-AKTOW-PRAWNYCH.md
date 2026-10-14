---
name: DRZEWO-AKTOW-PRAWNYCH
opis: Model hierarchii aktów — dziedzina prawa → ustawa macierzysta → satelity; powiązania, wektory, ranking
data: 2026-09-15
stan: specyfikacja do budowy (agent AGENT-drzewo-aktow)
---

# Drzewo aktów prawnych

## Zlecenie Operatora (15.09.2026)

Akty normatywne mają być zorganizowane w drzewo, nie w płaską listę:

```
dziedzina prawa (dział)
  └─ ustawa macierzysta (np. Prawo przewozowe)
       ├─ nowelizacje / akty zmieniające
       ├─ rozporządzenia wykonawcze
       └─ obwieszczenia (teksty jednolite, sprostowania)
```

Zasada nadrzędna: **satelita nie stoi w śmietniku — wisi pod ustawą, której dotyczy.**
W repozytorium wchodzisz w dziedzinę, widzisz ustawy macierzyste, pod każdą zwinięte jej
akty zależne. W wyszukiwarce zapytanie „Prawo przewozowe" daje na pozycji 1 samą ustawę,
a niżej (pozycja 6, 7…) jej nowelizacje i rozporządzenia — obecne, ale nie na czele.

## Po co to rozwiązuje cztery problemy naraz

1. **Śmietnik wektorowy** — akty proceduralne (nowelizacje, „wchodzi w życie") nie
   dostają własnego wektora opisowego konkurującego z treścią; są osiągalne przez
   powiązanie z macierzystym.
2. **Dokumenty bez własnego tytułu** — mają miejsce w strukturze (pod macierzystym),
   zamiast wypadać z wyszukiwania.
3. **Repozytorium** — drzewo dziedzina → ustawa → satelity zamiast płaskiej listy 155 tys.
4. **Ranking** — macierzysty wysoko, satelity pod nim.

## Stan wyjścia (zmierzony 15.09)

| Element | Stan |
|---|---|
| `wspolne.dziedzina` — 60 dziedzin | jest |
| Ustawy w mocy (macierzyste) | 6 067 |
| Rozporządzenia w mocy (satelity) | 21 170 |
| Obwieszczenia / Uchwały / Zarządzenia / Komunikaty | ~28 tys. |
| Relacja akt→akt | **nie istnieje** |
| Przypisanie akt→dziedzina | tylko sygnałowo (~995 ze skrótem) |
| `akty.akt.pozycje_lancucha` | tylko teksty jednolite tego samego aktu |

## Odnośnik jest w treści — regularny

Każdy satelita niesie w treści odnośnik do macierzystego:

- akt zmieniający: `W ustawie z dnia D … (Dz. U. Nr N, poz. P) wprowadza się zmiany`
- rozporządzenie: `Na podstawie art. X ustawy z dnia D … (Dz. U. …) zarządza się`
- obwieszczenie: `ogłasza się jednolity tekst ustawy … (Dz. U. …)`

Adres `Dz. U. Nr N, poz. P` (albo `Dz.U. z ROK poz. P`) mapuje się na ELI `DU/ROK/POZ`
— mamy akty po ELI, więc mapowanie jest wykonalne z metadanych.

## Warstwy do zbudowania (agent)

1. **Klasyfikacja** macierzysty / satelita (typ + tytuł + treść).
2. **Powiązanie** satelita → macierzysty z wydobycia odnośnika; nowa tabela
   `akty.powiazanie_aktu` (satelita, macierzysty, rola, pewność, źródło odnośnika).
3. **Przypisanie do dziedziny**; satelita dziedziczy po macierzystym.
4. **Ranking i repozytorium** — widok drzewa (osobny etap, po zbudowaniu krawędzi).

Reguła jakości (jak dla całej bazy 15.09): parser odnośników mierzony na próbce
z ręcznie ustaloną prawdą, ≥95 % przed masowym zapisem; adres wieloczłonowy — pierwszy
człon to akt pierwotny; odsiać cytat w środku zdania od odnośnika strukturalnego.
