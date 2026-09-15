---
name: PILOTAZ-OCENA-AUTOTEZ
description: Ocena pilotażu autotez modelu Pan Paragraf na 30 000 wygenerowanych tez
product: Danaco LEX
version: 1.0.0
date: 14.09.2026
mark: pilotaż
---

# Ocena pilotażu autotez — model Pan Paragraf (Bielik v3 11B po dostrojeniu)

Podstawa: 30 000 tez wygenerowanych na podzie RunPod (L40S/A40) do 22:32 UTC, według
promptu systemowego Operatora. Paczki 0001–0002 kompletne, 0023–0113 (nieparzyste) i 9001–9003
częściowe. Liczby ze skryptu `podsumuj_wyniki.py`.

## 1. Liczby zbiorcze

| Miara | Wartość | Udział |
|---|---:|---:|
| Tezy wygenerowane | 30 000 | 100 % |
| Status „gotowa” | 29 336 | 97,8 % |
| Błąd formatu JSON (mimo odzysku pól) | 664 | 2,2 % |
| Wygenerowane za drugą próbą | 5 053 | 16,8 % |
| Organy | SN 16 414, SO 8 742, SA 4 844 | |

## 2. Długość tezy (limit 500–1100)

| | Liczba | Udział |
|---|---:|---:|
| W limicie 500–1100 | 20 213 | 67,4 % |
| Poniżej 500 | 8 466 | 28,2 % |
| Powyżej 1100 | 657 | 2,2 % |
| Mediana | 642 znaki | |

**Wniosek:** mniej więcej co trzecia teza wypada poza limit nawet po ponownej próbie.
Model skłania się ku tezom krótszym niż 500 znaków. Zgodnie z decyzją Operatora nr 30 tezy
poza limitem są zapisywane z flagą `poza-limitem`, nie odrzucane.

## 3. Flagi jakości (informacyjne, nie odrzucają)

| Flaga | Liczba | Udział | Ocena |
|---|---:|---:|---|
| `cytat-8-wyrazow` | 15 783 | 52,6 % | częściowo prawdziwy problem, częściowo termin prawniczy i powielony wzorzec z promptu |
| `liczba-znakow-nadpisana` | 22 052 | 73,5 % | model źle liczy znaki — pole nadpisywane wartością obliczoną, bez skutku dla tezy |
| `jednostka-niezakotwiczona` | 7 909 | 26,4 % | **zawyżone**: sprawdzenie łapie też przypadki, gdy model wpisał pełną nazwę aktu do pola jednostki (art. + „ustawy z dnia…”) |
| `depersonalizacja:oznaczenie-strony` | 4 377 | 14,6 % | prawdziwy: model zostawia „obwiniony”, „skarżący” itp. |
| `depersonalizacja:data` | 1 062 | 3,5 % | prawdziwy: daty w tezie |
| `json-odzyskany` | 527 | 1,8 % | opakowanie JSON uszkodzone, pola odzyskane wyrażeniem |
| `brak-pola` (teza/jednostka/akt) | 11 | <0,1 % | znikome |

## 4. Ustalenia z ręcznego przeglądu próby

- **Treść tez jest merytorycznie sensowna.** Przykłady dobre: SN `V KK 251/26` (art. 532 § 1 k.p.k.,
  wstrzymanie wykonania orzeczenia), SN `II KS 27/26` (art. 539e § 2 k.p.k., zakres skargi na wyrok
  kasatoryjny) — poprawny łańcuch normy i przesłanki.
- **Model powiela wzorce z promptu.** Dla art. 233 § 1 (swobodna ocena dowodów) model niemal
  dosłownie odtwarza WZORZEC 1 z promptu. To zawyża `cytat-8-wyrazow` i sprawia, że tezy dla
  częstego przepisu są niemal identyczne.
- **Niespójny zapis aktu.** Raz pełny „ustawa z dnia 17 listopada 1964 r. – Kodeks postępowania
  cywilnego” (13 491), raz skrót „Kodeks postępowania cywilnego” (1 640) — mimo zakazu skracania.
- **Zakotwiczenie przepisu do policzenia rzetelnie:** obecna flaga jest za surowa. Trzeba porównywać
  sam rdzeń jednostki (np. `art. 233 § 1`), a nie całe pole z doklejoną nazwą aktu.

## 5. Rekomendacja

1. **Bramka zakotwiczenia do przeprojektowania** — porównywać rdzeń `art. N § M`, nie całe pole;
   dopiero wtedy odsetek halucynacji przepisu będzie wiarygodny.
2. **Prompt:** rozważyć usunięcie pełnych tez wzorcowych albo zastąpienie ich krótszym opisem
   struktury — model je kopiuje. To obniży odsetek za krótkich tez (model kończy na wzorcu) i cytatów.
3. **Depersonalizacja** (ok. 15–18 % tez z markerami strony/daty) — czyszczenie po stronie potoku,
   niezależnie od modelu.
4. **Ocena merytoryczna przez prawnika** na próbie ≥ 200 tez zakotwiczonych i w limicie — do
   rozstrzygnięcia, czy jakość wystarcza do produkcji, czy potrzebne jest dostrojenie na tezach Portalu.

Wszystkie tezy zapisane, żadna nie odrzucona (decyzja 30). Wyniki: `katalogowanie/autotezy/wyniki/`.
