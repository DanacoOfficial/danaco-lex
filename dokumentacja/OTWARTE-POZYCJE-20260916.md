# Otwarte pozycje — zlecenie "domknij wszystko" 16.09.2026 20:40

## Biegi w toku (pilnować do końca)
1. OCR NIL dokończenie — dzienniki/ocr-nil-dokonczenie.log (677 pozycji)
2. OCR 478 aktów miejscowych "treść jest obrazem" — dzienniki/ocr-224-obrazy.log
3. Orkiestracja: 11 agentów, 3 raporty (audyt / podział / wersjonowanie)
4. Pętle prawa miejscowego: ładowanie, numerowanie, cięcie (bez limitu przebiegów)

## Do zrobienia po zakończeniu biegów
5. Wczytać odzyskane teksty NIL/NIA do samorzady_budowa (po OCR)
6. Wczytać odzyskane akty miejscowe do bazy + numery + cięcie
7. 1 060 PDF-ów bez tekstu (eli-T 281, eli-T-stara 93, skany lokalne 352, DzU 30,
   lokalne 70, pozostałe) — OCR i domknięcie
8. Poprawić KWARANTANNA.tsv — zduplikowany wiersz nagłówka
9. Odświeżyć metrykę i zatwierdzić dokumentację w gicie
10. Sprawdzić mazowieckie — paczki z sąsiedniej sesji, pętla ma dobierać
11. 214 aktów centralnych bez tekstu — sprawdzić, czy wydawca naprawdę nie ma
12. Kontrola składu na całości — zero naruszeń
13. Sprzątanie: artefakty, pliki tymczasowe, katalogi robocze

## Błąd biegu do cofnięcia (20:42)
Bieg `dzienniki-resortowe-domkniecie-20260916` wczytuje CAŁY skład ponownie, nie
różnicę — ładowarka nie pomija aktów już wczytanych pod innym znacznikiem biegu.
Baza urosła 27 790 → 41 158 przy składzie 28 409, czyli same duplikaty.
Cofnięcie: `dzienniki_resortowe_wczytaj.py --cofnij dzienniki-resortowe-domkniecie-20260916`.
Potem wczytać wyłącznie różnicę 619 aktów (GDDKiA po OCR).
