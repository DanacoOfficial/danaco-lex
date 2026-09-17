# PDF-y urwane w pobraniu — 175 plików

Pliki przeniesione tu 17 września 2026 r. z `zrodla/01-akty-prawne/lokalne/<woj>/<rok>/`.
Nazwa niesie województwo i rocznik, żeby dało się je odtworzyć: `<woj>-<rok>-<pozycja>.pdf`.

**Co im jest.** Pobranie urwało się w połowie: plik zaczyna się prawidłowo
(`%PDF-1.7`), ale kończy w środku strumienia, bez tablicy odsyłaczy i bez
słownika końcowego. `pdftotext` kończy się kodem 1, `qpdf --check` mówi
„file is damaged". Przykład: `mazowieckie-2021-01694.pdf` — 10 141 696 bajtów
i ani jednej strony do odczytania.

**Dlaczego tu leżą, a nie zostały skasowane.** Pobieraczka pomija pozycje,
których plik już jest na dysku — uszkodzony plik blokował więc ponowne pobranie
w nieskończoność. Przeniesienie zwalnia miejsce, a materiał zostaje, dopóki
wydawca nie odda całego pliku.

**Co ma się z nimi stać.** Kolejny przebieg pobrania mazowieckiego weźmie te
pozycje od nowa. Po pobraniu i wyciągu tekstu ten katalog można usunąć —
ale dopiero wtedy, nie wcześniej.
