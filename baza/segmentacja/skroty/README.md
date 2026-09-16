# Warstwa poprawki skrótów (v3)

`poprawka-skrotow.jsonl` — 55 skrótów, które w `akty_zrodlo` rozwiązują się na **akt-imiennik
z innego rocznika**, często uchylony. Reguła i uzasadnienia: `katalogowanie/rozwiazywanie_skrotow_v3.py`,
decyzje z przesłankami: `baza/dane-posrednie/skroty-v3/decyzje-skrotow.jsonl`.

**Dlaczego leży w repozytorium, a nie w `baza/dane-posrednie/`:** od tego pliku zależy w czasie pracy
rozwiązywanie skrótów w usłudze zapytań. Gdy go zabraknie, usługa **działa dalej**, ale `KKW`, `PrTel`
i `RegSN` po cichu wracają do aktu-imiennika — `KKW` do kodeksu z 1969 r., uchylonego w 1998 r.
Taka usterka nie daje po sobie znać w wynikach, dlatego warstwa musi być wersjonowana.

Kontrola: `/stan` usługi pokazuje `poprawka_dostepna`. Czytają ją: `uslugi/zapytania/skroty.py`,
`baza/ladowanie/akty_wspolne.py`, `katalogowanie/buduj_etykiety_v2.py`,
`katalogowanie/napraw_imienniki_skrotow.py`.
