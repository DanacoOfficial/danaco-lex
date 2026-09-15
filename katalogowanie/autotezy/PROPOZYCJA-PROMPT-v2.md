# Propozycja zmian promptu autotez v2 — do decyzji Operatora

Podstawa: `OCENA-PILOTAZU.md` (dobra 1 %, do-poprawy 66 %, zła 33 %, ~37 % biegu do odrzutu).
**Promptu produkcyjnego (`prompt_systemowy.txt`) NIE zmieniam sam** — Operator podał go dosłownie.
Poniżej propozycje; wdrożę je do `prompt_systemowy_v2.txt` na wyraźne polecenie.

## Główne wady pilotażu
1. **Szablon art. 233 § 1 k.p.c.** — 7 383 tezy (26,9 % biegu), 7 367 identycznych; bywa
   przypisany sprawom karnym i orzeczeniom, w których przepis nie pada. 448/609 niezakotwiczone.
2. **Model ani razu nie zwrócił `BRAK_PODSTAWY`** — bramka promptu jest martwa.
3. 52,9 % tez ma ≥8-wyrazowy ciąg przepisany dosłownie z orzeczenia.
4. 10,7 % tez zaczyna się od „Sąd” — rozstrzygnięcia i streszczenia stanu faktycznego.
5. 23,2 % jednostek redakcyjnych zawiera skrót aktu; 30,7 % poza limitem długości.

## Propozycje do promptu
- **Zamknięta lista wyzwalaczy `BRAK_PODSTAWY`:** postanowienia o przyjęciu/odmowie
  przyjęcia skargi kasacyjnej (art. 398⁹), teza sprowadzająca się do art. 233 § 1 k.p.c.
  lub art. 7 k.p.k. bez własnego kryterium oceny, orzeczenia czysto procesowe bez tezy prawnej.
- **Krok kontrolny:** „czy wskazana jednostka redakcyjna pada w treści orzeczenia?” — jeśli nie,
  zmień jednostkę albo zwróć `BRAK_PODSTAWY`.
- **Reguła gałęzi:** sprawa karna → akt karny; sprawa cywilna → akt cywilny (dobór po sygnaturze/izbie).
- **Próg cytatu 6 wyrazów** (zamiast 8) — teza ma być syntezą, nie cytatem.
- **Osobne pole JSON `skutek_prawny`** — jedno zdanie o skutku, wymusza syntezę zamiast streszczenia.
- Jednostka redakcyjna **bez skrótu aktu** (skrót idzie do `akt_prawny`).

## Wdrożone już bez zmiany promptu (bezpieczne, tylko flagi)
`popraw_tezy.py`: flagi `teza-szablonowa` (identyczna treść ≥20×), `skrot-aktu-w-jednostce`,
obok istniejących (indeks górny, nazwa aktu). Żadna teza nie jest odrzucana.

## Rekomendacja
Powtórzyć pilotaż na 1 paczce 1 000 orzeczeń z prompt v2 i progami odbioru z `OCENA-PILOTAZU.md`
przed biegiem masowym. Decyzja o wstrzymaniu/kontynuacji biegu 60 podów należy do Operatora.
