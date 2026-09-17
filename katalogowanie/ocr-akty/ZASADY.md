# OCR obowiązujących aktów Dz.U. sprzed 2002 r. — 10 agentów, każdy swoja paczka

Cel: czytelny tekst dla 2 245 obowiązujących ustaw, rozporządzeń i dekretów Dz.U. sprzed 2002 r.,
dla których nie mamy żadnego tekstu (tylko skan w rejestrze ELI). Operator zlecił pilnie.

## Twoja paczka
`/danaco/projekty/danaco-lex/katalogowanie/ocr-akty/paczki/paczka-NN.jsonl` (pola: eli, rok, pozycja, typ, tytul).

## Krok 1 — pobranie skanów (postać O)
- Nazwy plików O weź z lokalnego rejestru `/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/eli-rejestr-2026/rejestr-164434-aktow.json` (pole `texts[]`, typ `O`) — bez odpytywania metryki.
- Adres: `https://api.sejm.gov.pl/eli/acts/DU/{rok}/{pozycja}/text/O/{nazwa}`; zapasowo `https://eli.gov.pl/api/acts/DU/{rok}/{pozycja}/text/O/{nazwa}` (zapora oddaje HTTP 200 z wyzwaniem JS < 10 kB — to nie jest wynik; zrywa połączenia — ponawiaj).
- Równoległość najwyżej 4. Zapis atomowy (`.part` → zmiana nazwy), sprawdzenie `%PDF`.
- Wynik: `/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/eli-O-przed2002/DU/{rok}/{nazwa}.pdf`.
- Akty wieloczęściowe: serwer pod każdą nazwą części oddaje ten sam plik — pobierz raz.

## Krok 2 — OCR
- Tesseract z modelem polskim instaluje koordynator w `/danaco/projekty/danaco-lex/.narzedzia/ocr/env/`; gotowość sygnalizuje plik `/danaco/projekty/danaco-lex/.narzedzia/ocr/GOTOWE`. Jeśli go jeszcze nie ma — pobieraj dalej i sprawdzaj co minutę. Nie instaluj niczego sam.
- Najpierw sprawdź, czy PDF ma użyteczną warstwę tekstową (`pdftotext`): jeśli ≥ 80 % wyrazów jest poprawnych — bierz ją i nie rób OCR.
- OCR: `env/bin/pdftoppm -r 300 -gray` do PNG w katalogu tymczasowym w Twoim katalogu roboczym, potem `env/bin/tesseract <png> - -l pol --psm 1`. Najwyżej 2 procesy OCR naraz (na serwerze pracuje 10 agentów). Strony PNG kasuj po przetworzeniu.
- Skład dwułamowy Dziennika Ustaw: jeśli `--psm 1` przeplata łamy, porównaj na 3 stronach z `--psm 3` i wybierz lepszy; zapisz wybór.
- Wynik: `/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/eli-O-ocr/DU/{rok}/{nazwa}.txt` (strony rozdzielone `\f`), zapis atomowy.
- Kontrola jakości każdego pliku: udział wyrazów w słowniku polszczyzny (`/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/00639d1a-413e-45e3-834a-886731930aa3/scratchpad/slownik/pl_PL.dic`, tylko odczyt), liczba znaków, strony bez tekstu.

## Zasady
- Pracujesz wyłącznie w katalogu projektu `/danaco/projekty/danaco-lex/` (wyniki jak wyżej, kod i dziennik w `katalogowanie/ocr-akty/agent-NN/`). Nic na dysk systemowy. Nie dotykasz cudzych paczek ani katalogów.
- Każdy akt w wykazie `katalogowanie/ocr-akty/agent-NN/wykaz.tsv`: eli, plik_pdf, stron, metoda (warstwa-tekstowa / ocr / blad), udzial_slownika, znakow, powod — nigdy cicha pustka.

## Raport (po polsku, liczby)
Ile pobrano, ile przez warstwę tekstową, ile OCR, rozkład jakości (mediana i percentyle udziału słownika), ile poniżej 70 %, przykłady ELI z dobrym i złym wynikiem, błędy z powodami, czas, ścieżki.
