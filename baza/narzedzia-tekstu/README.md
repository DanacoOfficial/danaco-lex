# Narzędzia oceny i naprawy tekstu z rejestru ELI

`naprawa_kodowania.py` — część PDF-ów Dziennika Ustaw niesie czcionkę o własnym
układzie glifów, więc `pdftotext` oddaje polskie litery jako znaki obce
(`podró˝nych` zamiast `podróżnych`). Dokumenty prawa międzynarodowego są
dwujęzyczne, dlatego glify wspólne z francuskim podmienia się wyłącznie wtedy,
gdy po podmianie cały wyraz jest polskim słowem — francuski zostaje nietknięty.

`slownik.py` — buduje `slownik.pkl`, zbiór słów polskich wyprowadzony z próby
3000 plików składu tekstowego. Słownik służy dwóm rzeczom: rozstrzyganiu
niepewnych podmian w naprawie kodowania oraz ocenie czytelności tekstu
pochodzącego z rozpoznania skanu.

Miara czytelności to udział tokenów rozpoznanych jako polskie słowa. Dla tekstu
z HTML-a wynosi około 0,9, dla czytelnego skanu 0,6–0,8, dla umowy dwujęzycznej
około 0,5 (połowa tokenów jest obcojęzyczna), a dla nieczytelnego rozpoznania
spada poniżej 0,25.
